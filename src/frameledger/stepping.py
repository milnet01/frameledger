"""`--varies NAME --step VALUE …`: how each measure's cost grows as one
setting changes (FLED-0158).

The rules are docs/specs/FLED-0001-run-file-format.md § 4.25. The steps
are put in number order, and each is one compare.compare(), unchanged,
with the step before as its old set. This module checks the values
against the runs' headers, works out the cost per 1 more, and says which
steps could not be judged. A setting that costs more is an answer, not a
failure, so no verdict here is `fail`.
"""

from __future__ import annotations

from collections import Counter
from decimal import Decimal
from fractions import Fraction
from typing import NamedTuple

import compare
import ledger
import quoting
import run_report
import trust
import variants
import warmup

FEWEST_STEPS = 3  # two are one compare
DEFAULT_MEASURE = ("frame", "wall", "median")  # the one judged without --measure
STEP_PLACES = 9  # the most decimal places a value has: it goes into a run file's name
SENTENCES = 5  # the measures the opening sentences name; the tables show every one
VARIED_REASON = "it is what --varies steps"


class _Step(NamedTuple):
    """One step judged against the step before; the first has no compare."""
    name: str
    value: Decimal
    built: dict | None  # compare.compare()'s, or None
    reason: str | None  # why it could not be judged
    passed_over: list[str | None]  # the short segment kinds left out of `reason`

    @property
    def refused(self) -> bool:
        return self.built is not None and self.built["verdict"] == "error"


def step_name(varies: str, value: Decimal) -> str:
    """`render_scale_0.5`: what a step's runs, and under `alternate` their
    files, are named by. 0.50 and 0.5 are one value and give one name."""
    return f"{varies}_{run_report.num(value)}"


def check_setup(varies: str, values: list[Decimal]) -> None:
    """Refuse a NAME or a set of values § 4.25 does not allow."""
    if not variants.NAME.fullmatch(varies):
        raise ledger.LedgerError(f"--varies {varies!r} is not a setting's name: lowercase ASCII letters, "
                                 "digits and _, starting with a letter, at most 32 characters")
    twice = [value for value, count in Counter(values).items() if count > 1]
    if twice:
        raise ledger.LedgerError(f"--step {run_report.num(twice[0])} is given twice; give all its runs in one --step")
    if len(values) < FEWEST_STEPS:
        raise ledger.LedgerError(f"--varies has {len(values)} --step values; it needs at least {FEWEST_STEPS}, "
                                 "since two are one compare: --old and --new")


def against_previous(varies: str, steps: dict[Decimal, list[str]], overrides: dict[str, str],
                     floors: compare.Floors, limits: compare.LoadLimits, named_measures: tuple[str, ...],
                     all_frames: bool, warmup_us: int) -> dict:
    """{"verdict", "summary", "warnings", "overrides", "result"} for each
    value's files, the values in number order. Only two steps' runs are
    held at once. A file that cannot be read, breaks the format, or whose
    header does not hold its step's value raises LedgerError."""
    done: list[_Step] = []
    in_header: bool | None = None
    said: dict[str, None] = {}  # sentences on generated frames, then on load, each once
    loaded: list[str] = []
    synced: list[str] = []
    allowed = overrides
    previous: list[ledger.Run] = []
    keys = compare.named_keys([path for paths in steps.values() for path in paths])
    for value, paths in steps.items():
        name = step_name(varies, value)
        runs = [warmup.read(path, all_frames, warmup_us) for path in paths]
        named = compare.named_set("new", name, runs)
        for r in named:
            run_report.refuse_breaches(r.run)
            in_header = _check_header(varies, value, r, in_header)
        if in_header and varies in compare.BLOCKING:
            allowed = {varies: VARIED_REASON, **overrides}
        loaded += compare.load_sentences(named, limits)
        synced += [r.name for r in named if compare.known(r.run, "vsync")]
        built, reason, passed_over = None, None, []
        if done:
            built = compare.compare(previous, runs, allowed, floors, limits, named_measures,
                                    sides=(done[-1].name, name), all_frames=all_frames, keys=keys)
            said.update(dict.fromkeys(built["generated"]))
            reason, passed_over = _reason(built, compare.named_set("old", done[-1].name, previous) + named,
                                          bool(named_measures))
        done.append(_Step(name, value, built, reason, passed_over))
        previous = runs

    built_all = [step.built for step in done if step.built]
    override_list = built_all[0]["overrides"]
    opening = compare.overrides_sentences(override_list)
    refused = any(step.refused for step in done)
    if not refused:  # a refused compare looked for no measure
        absent = [n for n in named_measures if all(n in b["absent"] for b in built_all)]
        no_wall = not named_measures and not any(_shown(b["result"][key], False) for b in built_all
                                                 for key in ("measures", "unmatched"))
        if absent or no_wall:
            said_why = (compare.absent_sentence(absent) if absent else
                        "No run has a frame/wall, which is judged without --measure, so there is nothing to judge.")
            return {"verdict": "error", "summary": [*opening, said_why], "warnings": [],
                    "overrides": override_list, "result": {"named_measures": list(named_measures)}}

    measures = _measures(done, bool(named_measures))
    notices = _notices(done)
    unused = [field for field in overrides if all(field in b["unused"] for b in built_all)]
    notices += compare.unused_override_notices(unused)
    if synced and any((m["category"], m["name"]) == ("frame", "wall") for m in measures):
        notices.append(ledger.Notice("vsync_on", f"vsync is on in {quoting.listed(synced)}, so the display may hold "
                                     "frame/wall still and a step's cost read as nothing; turn it off, or judge a "
                                     "pass with --measure"))
    summary = [*opening, _steps_sentence(varies, done, bool(in_header))]
    summary.append(f"Judging only {compare.joined(named_measures)}." if named_measures else
                   "Judging the frame/wall median; --measure judges others.")
    summary += [*said, *loaded, *run_report.warning_sentences(notices)]
    summary += _verdict_sentences(varies, done)
    grew = [_grew_sentence(varies, m) for m in measures if m["steps"][-1]["from_first"] is not None]
    summary += grew[:SENTENCES]
    if len(grew) > SENTENCES:
        summary.append(f"The tables show {run_report.counted(len(grew) - SENTENCES, 'more measure')}.")
    unjudged = any(step.reason for step in done)
    return {
        "verdict": "error" if refused else "inconclusive" if unjudged else "pass",
        "summary": summary,
        "warnings": run_report.warning_entries(notices),
        "overrides": override_list,
        "result": {
            "varies": varies,
            "in_header": bool(in_header),
            "steps": [{"name": s.name, "value": float(s.value), "reason": s.reason,
                       "compare": s.built["result"] if s.built else None} for s in done],
            "stepped_measures": measures,
            # Not named_measures: the 0.8.0 and 0.9.0 schemas read that key, with none
            # of the older shapes' own, as a refusal (FLED-0041 § 4.4).
            "measures_asked": list(named_measures),
            "min_ms": float(floors.min_ms),
            "min_mb": float(floors.min_mb),
            "min_pct": float(floors.min_pct),
            "max_load": float(limits.max_load),
            "max_gpu_busy": float(limits.max_gpu_busy),
            "all_frames": all_frames,
        }}


def _check_header(varies: str, value: Decimal, r: compare.Named, in_header: bool | None) -> bool:
    """Whether `varies` is a header field, once this run's header agrees:
    every run holds the field as its step's number, or none holds it.
    `in_header` is what the runs before said, None for the first."""
    held = varies in r.run.header
    if in_header is not None and held != in_header:
        raise ledger.LedgerError(f"{r.name}'s header {'holds' if held else 'does not hold'} {varies}, unlike the "
                                 "runs' before it, so the steps cannot be checked", r.path)
    if not held:
        return False
    found = compare.known(r.run, varies)
    if found is None:
        raise ledger.LedgerError(f"{r.name}'s header says {varies} is unknown, so it cannot be checked against "
                                 f"--step {run_report.num(value)}", r.path)
    if isinstance(found, bool) or not isinstance(found, (int, float)):
        raise ledger.LedgerError(f"--varies {varies} is a header field that is not a number; give the setting a name "
                                 f"of your own, and let the field differ with --override {varies}=REASON", r.path)
    # To the places --step takes, so a header's 0.6666666666666666 can be named.
    if round(Fraction(str(found)), STEP_PLACES) != Fraction(value):
        raise ledger.LedgerError(f"{r.name}'s header says {varies} is {found}, not the {run_report.num(value)} its "
                                 "--step gives", r.path)
    return True


def _shown(entries: list[dict], named: bool) -> list[dict]:
    """The entries of a compare's `measures` or `unmatched` the steps are
    judged on: every one it holds under --measure, else the default's."""
    return [m for m in entries if named or (m["category"], m["name"], m["statistic"]) == DEFAULT_MEASURE]


def _reason(built: dict, runs: list[compare.Named], named: bool) -> tuple[str | None, list[str | None]]:
    """Why this step's cost is not known, or None; and the segment kinds
    passed over. Stricter than a compare, which passes over a noisy pass:
    here the figure is the whole answer. A measure compare would not judge
    in a short kind is passed over only where a longer kind has it too."""
    if built["verdict"] in ("error", "inconclusive"):
        return built["reason"], []
    short, _ = compare.short_kinds(runs)
    judged, unmatched = (_shown(built["result"][key], named) for key in ("measures", "unmatched"))
    longer = {(m["category"], m["name"], m["statistic"]) for m in judged if m["segment_kind"] not in short}
    unknown = [(verb, m) for verb, found in (
        ("too noisy to judge", [m for m in judged if m["verdict"] == "noisy"]),
        ("in too few frames to judge", [m for m in judged if m["verdict"] == "too_few"]),
        ("not in every run of this step and the one before", unmatched)) for m in found]
    kinds, parts = set(), {}
    for verb, m in unknown:
        if m["segment_kind"] in short and (m["category"], m["name"], m["statistic"]) in longer:
            kinds.add(m["segment_kind"])
        else:
            advice = f" ({compare.noisy_advice(m, built['apart'])})" if "second_look" in m else ""
            parts.setdefault(verb, []).append(_phrase(m) + advice)
    reason = "; ".join(f"{quoting.listed(names)} {'is' if len(names) == 1 else 'are'} {verb}"
                       for verb, names in parts.items())
    return reason or None, sorted(kinds, key=run_report.kind_order)


def _phrase(measure: dict) -> str:
    """compare.measure_phrase, with the depth of a nested one: a name may be at two."""
    return compare.measure_phrase(measure) + (f" at depth {measure['depth']}" if measure["depth"] else "")


def _notices(done: list[_Step]) -> list[ledger.Notice]:
    """Every compare's warnings, each once: neighbouring ones repeat what is
    about the step they share, word for word. not_interleaved alone names
    no run or step, so it gets both its steps' names."""
    found: dict[ledger.Notice, None] = {}
    for before, step in zip(done, done[1:], strict=False):
        for w in step.built["warnings"]:
            if w["code"] != "override_unused":  # about every step: the caller's to give
                prefix = f"{before.name} and {step.name}: " if w["code"] == "not_interleaved" else ""
                found[ledger.Notice.from_entry(w, prefix)] = None
    return list(found)


def _measures(done: list[_Step], named: bool) -> list[dict]:
    """Each measure some pair of neighbouring steps shares, with a cell a
    step. A step whose figure no compare gives has a null centre, and one
    past a refused step has no change from the first."""
    fields = ("segment_kind", "category", "name", "depth", "statistic", "unit")
    found: dict[tuple, list[dict]] = {}
    for place, step in enumerate(done):
        for m in _shown(step.built["result"].get("measures", []), named) if step.built else []:
            cells = found.setdefault(tuple(m[f] for f in fields), [
                {"value": float(s.value), "centre": None, "spread": None, "from_previous": None, "from_first": None}
                for s in done])
            for cell, side in ((cells[place - 1], "old"), (cells[place], "new")):
                cell["centre"] = m[f"{side}_centre"]
                cell["spread"] = round(max(m[side]) - min(m[side]), 3)
            cells[place]["from_previous"] = {
                "change": m["change"], "change_pct": m["change_pct"],
                "cost_per_1": _significant(Fraction(str(m["change"])) / Fraction(step.value - done[place - 1].value)),
                "smallest_change": m["smallest_change"], "verdict": m["verdict"]}
    comparable = next((place for place, step in enumerate(done) if step.refused), len(done))
    for cells in found.values():
        first = cells[0]["centre"]
        for cell in cells[1:comparable]:
            if first is not None and cell["centre"] is not None:
                cell["from_first"] = round(cell["centre"] - first, 4) + 0.0  # never -0.0
    return [{**dict(zip(fields, key, strict=True)), "steps": cells} for key, cells in found.items()]


def _significant(value: Fraction) -> float:
    """Six significant figures, not a number of decimals: a cost per pixel
    is far under a millionth of a millisecond."""
    return float(f"{float(value):.6g}") + 0.0


def _steps_sentence(varies: str, done: list[_Step], in_header: bool) -> str:
    listed = compare.joined(run_report.num(s.value) for s in done)
    if in_header:
        return f"{varies} is stepped through {listed}, as every run's header says."
    return f"{varies} is stepped through {listed}. No run's header holds it, so the values are as typed, not checked."


def _verdict_sentences(varies: str, done: list[_Step]) -> list[str]:
    kinds = sorted({kind for s in done for kind in s.passed_over}, key=run_report.kind_order)
    passed_over = []
    if kinds:
        passed_over = [f"Some figures in {run_report.kinds_phrase(kinds)} are not known, and are passed over: some run "
                       f"has fewer than {trust.FEWEST_FRAMES} frames there, and longer segments have the measure."]
    unjudged = [s for s in done if s.reason]
    if not unjudged:
        return ["Every step was judged against the step before it.", *passed_over]
    opening = "The steps cannot be compared" if any(s.refused for s in done) else "The result is inconclusive"
    return [f"{opening}: {len(unjudged)} of the {len(done) - 1} steps after the first "
            f"{'was' if len(unjudged) == 1 else 'were'} not judged.",
            *(f"At {varies} {run_report.num(s.value)}: {s.reason}." for s in unjudged), *passed_over]


def _plain(value: float) -> str:
    return run_report.num(Decimal(repr(value)))


def _grew_sentence(varies: str, measure: dict) -> str:
    """"From render_scale 0.5 to 1 the gpu/opaque median in view went from
    3.100 to 9.400 ms (+6.300)."."""
    first, last = measure["steps"][0], measure["steps"][-1]
    return (f"From {varies} {_plain(first['value'])} to {_plain(last['value'])} the {_phrase(measure)} "
            f"went from {first['centre']:.3f} to {last['centre']:.3f} {measure['unit']} ({last['from_first']:+.3f}).")
