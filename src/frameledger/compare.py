"""Compare labelled sets of runs (S4, S5's refusal half, S16). The bisect
verdict (S17, § 4.11) is bisecting.py's, built on this module's values.

The rules are docs/specs/FLED-0001-run-file-format.md § 4.10. Each
run gives one value per measure; a measure is judged by its own spread
and a floor, so a pass that moved is found even when the frame total
is too noisy to judge. Runs are named by set and order (old-1, new-2,
tested-1), never by path, in every sentence and warning.
"""

from __future__ import annotations

import dataclasses
import json
import statistics
from collections import Counter
from datetime import datetime
from decimal import ROUND_CEILING, Decimal
from fractions import Fraction
from typing import NamedTuple

import floor_check
import generated
import ledger
import quoting
import run_report
import settling
import stats
import trust
import warmup

# § 4.2: two runs differing in any of these are not comparable without an override.
BLOCKING = ("resolution", "render_scale", "tier", "ray_tracing", "build_type", "inputs", "display",
            "api", "device", "vsync", "scene")
FEWEST_RUNS = 3  # a set of two gives too many false changes (§ 4.10's table)
# The frame measures judged, in § 4.8's frame_times order; the waits are not
# judged, since a wait moves when the work around it moves.
FRAME_MEASURES = (("cpu_span", "median"), ("gpu_span", "median"), ("wall", "median"), ("wall", "p99"))
# FRAME_MEASURES' names in its order, each once; a test holds them. Not
# ledger.FRAME_NAMES, which is every frame row a file may hold.
JUDGED_FRAME_NAMES = ("cpu_span", "gpu_span", "wall")
# Frame measures judged only when --measure names them, each with its
# median and 99th percentile, as frame/wall (§ 4.10, FLED-0132).
NAMED_FRAME_MEASURES = (("shown_interval", "median"), ("shown_interval", "p99"))
NAMED_FRAME_NAMES = ("shown_interval",)
# Statistics a run's values hold only when a --measure suffix asks for them:
# a pass's or shown_interval's 99th percentile (FLED-0076), and any
# measure's minimum, the best of N repeats (FLED-0137).
EXTRA_STATISTICS = ("p99", "min")
# § 4.10's min_far_below_median: a min under 1/MIN_FAR_BELOW of its run's
# own median warns, as when a repeat skipped its work (FLED-0137).
MIN_FAR_BELOW = 2
# _rank's order of a frame measure's statistics (§ 4.10).
FRAME_STATISTIC_ORDER = {"median": 0, "p99": 1, "min": 2}
# Compare-blocking only when frame/shown_interval is named: two sources
# time two different moments (§ 4.10).
SHOWN_BLOCKING = "shown_clock"
OVERRIDABLE = (*BLOCKING, SHOWN_BLOCKING)
# A 99th percentile asked for with :p99 needs this many frames holding the
# measure in every run; below it, it is one of a run's ten slowest frames,
# so it is not judged (FLED-0076). Not trust.FEWEST_FRAMES, the 100 below
# which a kind's frame time is too short to make a compare inconclusive.
P99_NEEDS_FRAMES = 1000
# § 4.10's noisy_run: a kind with at least NOISY_FRAMES frame/wall values
# warns when more than NOISY_SHARE_PCT percent of them are over twice their
# median (FLED-0072). Under NOISY_FRAMES values, 2 percent is fewer than 20
# frames, too few to judge on.
NOISY_FRAMES = 1000
NOISY_SHARE_PCT = 2
CATEGORY_ORDER = {"frame": 0, "cpu": 1, "gpu": 2, "mem": 3}
MEM_VERDICTS = {"slower": "larger", "faster": "smaller"}  # memory has no speed
ABSENT = object()  # a run's header field that is absent: it matches only another absent one
# Why a scene or variant with none of --measure's names is unjudged. One
# sentence, two tests: a scene lacks them when no run of either side has one
# (§ 4.14); a variant when none of its own runs has, whatever the base runs
# have (§ 4.16).
LACKS_NAMED = "none of its runs has a named measure"
NOT_INTERLEAVED = ledger.Notice("not_interleaved", "every run of one set started before every run of the other, so a "
                                "drift over time reads as a change")


class Floors(NamedTuple):
    """What counts as a change: the smallest one, --min-ms, --min-mb and
    --min-pct, and whether a noisy measure gets --settle's second look."""
    min_ms: Decimal
    min_mb: Decimal
    min_pct: Decimal
    settle: bool = False

    def minimum(self, category: str) -> Decimal:
        """The absolute floor, in the unit of a measure of `category`."""
        return self.min_mb if category == "mem" else self.min_ms


class LoadLimits(NamedTuple):
    """--max-load and --max-gpu-busy: above either, a run was taken under
    load (§ 4.10, S22)."""
    max_load: Decimal = Decimal("0.25")
    max_gpu_busy: Decimal = Decimal(20)

    def under_load(self, header: dict) -> list[tuple[str, object, Decimal]]:
        """Each peak above its limit, above and not at: (name, value, limit)."""
        found = []
        for field, limit in (("load", self.max_load), ("gpu_busy_pct", self.max_gpu_busy)):
            peak = header.get(field, {}).get("peak")
            if peak is not None and Decimal(repr(peak)) > limit:
                found.append((f"{field}.peak", peak, limit))
        return found


DEFAULT_LIMITS = LoadLimits()
# --min-ms, --min-mb and --min-pct when not given (§ 4.10).
DEFAULT_FLOORS = Floors(min_ms=Decimal("0.050"), min_mb=Decimal("1.000"), min_pct=Decimal(3))

# § 4.10's difference warnings on a number: (code, field, keys, the largest
# difference allowed, whether that is a share of the old median). The key
# judged is the first of `keys` that every run has. Each is its own limit:
# gpu_busy_differs' 10 is not trust.GPU_BUSY_LIMIT.
DIFFERS = (("load_differs", "load", ("start",), Decimal("0.1"), False),
           ("gpu_busy_differs", "gpu_busy_pct", ("start",), Decimal(10), False),
           ("gpu_clock_differs", "gpu_clock_mhz", ("end",), Decimal("0.05"), True),
           ("cpu_clock_differs", "cpu_clock_mhz", ("end",), Decimal("0.05"), True),
           # A short run ends cooler than it ran, so a peak says more (the engines).
           ("cpu_temp_differs", "cpu_temp_c", ("peak", "end"), Decimal(10), False),
           ("gpu_temp_differs", "gpu_temp_c", ("peak", "end"), Decimal(10), False))
# § 4.10's difference warnings on a setting: (code, field).
SETTINGS_DIFFER = (("governor_differs", "cpu_governor"), ("turbo_differs", "turbo"),
                   ("power_differs", "power"), ("sanitizers_differs", "sanitizers"))


def unit_of(category: str) -> str:
    return "MB" if category == "mem" else "ms"


class Named(NamedTuple):
    name: str  # old-1, new-2, ...
    set: str  # "old" or "new"; bisecting.py adds "tested", "good" and "bad"
    path: str
    run: ledger.Run


class Measure(NamedTuple):
    kind: str | None
    category: str
    name: str
    depth: int
    statistic: str  # "median", "p99" or "min"


class Taken(NamedTuple):
    """One run's value of a measure, and the frames it is over."""
    value: int  # thousandths
    frames: int


def split_named(text: str) -> tuple[str, str, str | None]:
    """A --measure's category, name and the statistic after its `:`, or
    None for a bare name; an empty suffix is "", which cli.py refuses."""
    measure, colon, statistic = text.partition(":")
    category, _, name = measure.partition("/")
    return category, name, statistic if colon else None


def statistics_of(category: str, name: str, statistic: str | None) -> tuple[str, ...]:
    """The statistics a --measure judges: its suffix's, or a bare name's
    own, which is FRAME_MEASURES' for a frame measure and the median for
    any other."""
    if statistic is not None:
        return (statistic,)
    if category == "frame":
        return tuple(judged for frame_name, judged in (*FRAME_MEASURES, *NAMED_FRAME_MEASURES)
                     if frame_name == name)
    return ("median",)


def asked_statistics(named_measures: tuple[str, ...]) -> set[tuple[str, str, str]]:
    """Each (category, name, statistic) the named measures judge."""
    return {(category, name, judged) for category, name, statistic in map(split_named, named_measures)
            for judged in statistics_of(category, name, statistic)}


def wall_statistic(asked: set[tuple[str, str, str]]) -> str:
    """The frame/wall statistic step 3 and outlier_run judge (§ 4.10): its
    min when --measure keeps frame/wall:min and not its median, so a phase
    judged on its best repeat can be noisy (FLED-0137); else its median."""
    kept = {statistic for category, name, statistic in asked if (category, name) == ("frame", "wall")}
    return "min" if "min" in kept and "median" not in kept else "median"


def suffix_named(named_measures: tuple[str, ...]) -> set[tuple[str, str, str]]:
    """Each (category, name, statistic) a --measure named with a suffix,
    whose entry's `suffixed` is true (§ 4.10)."""
    return {(category, name, statistic) for category, name, statistic in map(split_named, named_measures)
            if statistic is not None}


def is_judged_wall(category: str, name: str, statistic: str, step3_statistic: str) -> bool:
    """Whether a measure is the frame/wall statistic step 3 and outlier_run
    judge: `step3_statistic` is wall_statistic's."""
    return (category, name, statistic) == ("frame", "wall", step3_statistic)


def p99_by_suffix(named_measures: tuple[str, ...]) -> set[tuple[str, str]]:
    """Each (category, name) named with :p99. Only such a 99th percentile
    needs P99_NEEDS_FRAMES: a bare frame/wall's has no minimum (§ 4.10)."""
    return {(category, name) for category, name, statistic in map(split_named, named_measures)
            if statistic == "p99"}


def extra_to_compute(measures) -> frozenset[tuple[str, str, str]]:
    """run_values' `extra` for (category, name, statistic) `measures`:
    each one judged by a statistic run_values gives only when asked, a
    99th percentile or a minimum."""
    return frozenset(measure for measure in measures if measure[2] in EXTRA_STATISTICS)


def compare(old: list[ledger.Run], new: list[ledger.Run], overrides: dict[str, str], floors: Floors,
            limits: LoadLimits = DEFAULT_LIMITS, named_measures: tuple[str, ...] = (),
            sides: tuple[str, str] = ("old", "new"), baseline: bool = False, all_frames: bool = False,
            keys: tuple[str, ...] = ()) -> dict:
    """{"verdict", "reason", "summary", "warnings", "overrides", "unused",
    "absent", "generated", "apart", "result"} for two sets of runs that meet the
    format; a refusal has no `apart`, which is noisy_advice's. `reason`
    says, in a clause, why the compare is refused or inconclusive, and is
    None otherwise. `unused` lists the overridden fields that differ in no
    run. `named_measures` is --measure's CATEGORY/NAME list: when given,
    only those measures are judged, and `absent` lists the ones no run
    has, which the caller refuses. cli.py checks the run counts, the
    override fields and the names' form; a Run with a breach raises
    LedgerError, as under `report`.

    `sides` names the two sets where a run or a warning names them: under
    § 4.16 the old set is `base` and the new set the variant, so the runs
    are base-1, no_bloom-1. Each run's `set` stays "old" or "new".
    `baseline` says the old set came from a baseline file, which has
    warnings of its own (§ 4.17). `all_frames` says the runs were read with
    their generated frames (§ 4.20); `generated` holds the sentences saying so.
    `keys` are extra keys to hold these runs to besides their own
    must_match, from named_keys: a step or a variant is one compare of several.

    The opening sentences follow § 4.10's order: the overrides; the named
    measures; the generated frames; a refusal, which ends the compare; each incomplete run; one
    per kind of warning; the verdict; the short kinds; the frame time per
    segment kind."""
    called = dict(zip(("old", "new"), sides, strict=True))
    runs = named_set("old", called["old"], old) + named_set("new", called["new"], new)
    for r in runs:
        run_report.refuse_breaches(r.run)
    if floors.settle:
        refuse_too_many_to_settle(max(len(old), len(new)))
    override_list = [{"field": f, "reason": r} for f, r in overrides.items()]
    summary = overrides_sentences(override_list)
    if named_measures:
        summary.append(f"Judging only {joined(named_measures)}.")
    said = generated_sentences(runs, all_frames)
    summary += said
    refused, unused = refusals(runs, overrides, named_measures, keys)
    notices = unused_override_notices(unused)
    noise = [(r, noise_of(r.run)) for r in runs]
    run_list = [{**run_entry(r, limits), "noise": kinds} for r, kinds in noise]
    if refused:
        summary += [refusal_sentence(refused), *run_report.warning_sentences(notices)]
        return {"verdict": "error", "reason": refusal_reason(refused), "summary": summary,
                "warnings": run_report.warning_entries(notices), "overrides": override_list,
                "unused": unused, "absent": [], "generated": said,
                "result": {"runs": run_list, "refused": refused, "all_frames": all_frames}}

    incomplete = incomplete_sentences(runs)
    loaded = load_sentences(runs, limits)
    asked, suffixed = asked_statistics(named_measures), p99_by_suffix(named_measures)
    step3_statistic = wall_statistic(asked)
    measures, unmatched, absent, run_warnings, apart = _judge_all(
        runs, floors, called, named_measures, asked, suffixed, step3_statistic, suffix_named(named_measures))
    notices += run_notices(runs) + noisy_notices(noise) + _set_notices(runs, called, baseline) + run_warnings
    shown = [n for n in notices if n.code not in floor_check.INCOMPLETE_CODES]  # incomplete_sentences says them
    summary += incomplete + loaded + run_report.warning_sentences(shown)

    short, every_kind_short = short_kinds(runs)
    # Step 3 skips a short kind only beside a kind with enough frames (FLED-0137).
    skipped = [] if every_kind_short else short
    verdict, sentences, reason = _verdict(incomplete_reason(runs), loaded, measures, skipped, apart,
                                          bool(named_measures), unmatched, _starved(suffixed, measures),
                                          step3_statistic)
    summary += sentences + _too_few_sentences(measures)
    if short and (not named_measures or ("frame", "wall", step3_statistic) in asked):
        # Straight after the verdict, which it explains (Vestige): which
        # short kinds step 3 skipped, or that it skipped none. Without
        # frame/wall judged, step 3 judges nothing, so there is nothing to say.
        counted = f"some run has fewer than {trust.FEWEST_FRAMES} frame/wall values in {run_report.kinds_phrase(short)}"
        if every_kind_short:
            summary.append(f"Every segment kind is short: {counted}, so none is skipped, and a noisy frame time "
                           "there makes the compare inconclusive.")
        else:
            summary.append(f"{counted[0].upper()}{counted[1:]}, so a noisy frame time there cannot make the "
                           "compare inconclusive.")
    summary += _wall_sentences(measures)
    result = {
        "runs": run_list,
        "min_ms": float(floors.min_ms),
        "min_mb": float(floors.min_mb),
        "min_pct": float(floors.min_pct),
        "max_load": float(limits.max_load),
        "max_gpu_busy": float(limits.max_gpu_busy),
        "named_measures": list(named_measures),
        "measures": measures,
        "unmatched": unmatched,
        "static_diff": _static_diff(runs),
        "refused": [],
        "all_frames": all_frames,
    }
    return {"verdict": verdict, "reason": reason, "summary": summary,
            "warnings": run_report.warning_entries(notices), "overrides": override_list, "unused": unused,
            "absent": absent, "generated": said, "apart": apart, "result": result}


def generated_sentences(runs: list[Named], all_frames: bool) -> list[str]:
    """§ 4.20's sentence for each run holding generated frames."""
    return [said for r in runs if (said := generated.sentence(r.run, all_frames, r.name))]


def named_set(label: str, called: str, runs: list[ledger.Run]) -> list[Named]:
    """One set's runs under the names every sentence and result uses:
    `called`-1, `called`-2, …, in the order given. `label` is "old" or
    "new"."""
    return [Named(f"{called}-{i}", label, run.path, run) for i, run in enumerate(runs, 1)]


def run_entry(named: Named, limits: LoadLimits = DEFAULT_LIMITS) -> dict:
    header, close = named.run.header, named.run.close
    return {"name": named.name, "set": named.set, "path": named.path, "run_id": header["run_id"],
            "commit": known(named.run, "commit"), "dirty": known(named.run, "dirty"),
            "started_utc": header["started_utc"],
            "rows_dropped": close["rows_dropped"] if close else None, "finished": close is not None,
            "under_load": [peak for peak, _, _ in limits.under_load(header)],
            "generated_frames": generated.count(named.run)}


# run_entry's keys after name, set and path; tests/test_bisect.py checks the two agree.
_RUN_FACTS = ("run_id", "commit", "dirty", "started_utc", "rows_dropped", "finished", "under_load",
              "generated_frames")


def short_run_entry(name: str, label: str, path: str) -> dict:
    """run_entry's keys for a run with no header to give them: its name,
    set and path, the rest null (FLED-0041 § 4.5)."""
    return {"name": name, "set": label, "path": path, **dict.fromkeys(_RUN_FACTS)}


def known(run: ledger.Run, field: str):
    """The header's `field`, or None when the header lists it in `unknown`:
    a stand-in is never shown as a value (§ 4.18.1)."""
    return None if field in run.unknown else run.header.get(field)


def build_of(run: ledger.Run) -> tuple:
    """What two runs share when they are one build: commit and dirty. A
    listed one is a fresh object, so it matches no other run's and each
    such run is a build of its own (§ 4.18.1). The object's identity is
    the point: a shared marker such as None would make two listed runs
    one build."""
    return tuple(object() if field in run.unknown else run.header[field] for field in ("commit", "dirty"))


def build_name(run: ledger.Run) -> str:
    """A run's build as a sentence names it: the commit, then "(dirty)",
    or "unknown" and "(dirty unknown)" for what the header does not know."""
    commit = "unknown" if "commit" in run.unknown else quoting.quoted(run.header["commit"], quoting.LONG_QUOTE)
    if "dirty" in run.unknown:
        return f"{commit} (dirty unknown)"
    return commit + (" (dirty)" if run.header["dirty"] else "")


def overrides_sentences(overrides: list[dict]) -> list[str]:
    """S5: every override and its reason, in the first sentence, whatever
    else the compare says (DOOM Ants); none when there are none."""
    if not overrides:
        return []
    listed = "; ".join(f"{o['field']} may differ (\"{o['reason']}\")" for o in overrides)
    return [f"Overrides given: {listed}."]


def refusals(runs: list[Named], overrides: dict[str, str],
             named_measures: tuple[str, ...] = (), keys: tuple[str, ...] = ()) -> tuple[list[dict], list[str]]:
    """The compare-blocking fields that refuse the compare, each with every
    run's value; and the overridden fields that did not differ.
    shown_clock blocks only where `named_measures` names
    frame/shown_interval; one that is not a string reads as absent. An
    extra key blocks where `keys` or any run's must_match names it (FLED-0131)."""
    refused, unused = [], []
    shown_named = any(split_named(n)[:2] == ("frame", "shown_interval") for n in named_measures)
    extra_keys = dict.fromkeys([*keys, *(name for r in runs for name in ledger.must_match(r.run.header))])
    fields = (*BLOCKING, *([SHOWN_BLOCKING] if shown_named else []), *extra_keys)
    for field in fields:
        keys = {match_key(field, _header_value(r.run, field)) for r in runs}
        # Two empty input lists are unknown, not equal (§ 4.2), and so is a
        # field any run lists in `unknown` (§ 4.18.1).
        blocked = (len(keys) > 1 or (field == "inputs" and None in keys)
                   or any(field in r.run.unknown for r in runs))
        if field in overrides:
            if not blocked:
                unused.append(field)
        elif blocked:
            refused.append({"field": field, "values": {r.name: _refused_value(r.run, field) for r in runs}})
    unused += [field for field in overrides if field not in fields]
    return refused, unused


def named_keys(paths: list[str]) -> tuple[str, ...]:
    """The extra keys any of these files' must_match names, read from the
    header lines alone: for a command that judges its files a pair of sets
    at a time. A file that cannot be read names none; judging it says why."""
    found: dict[str, None] = {}
    for path in paths:
        try:
            found.update(dict.fromkeys(ledger.must_match(ledger.read_header(path).header)))
        except ledger.LedgerError:
            continue
    return tuple(found)


def _header_value(run: ledger.Run, field: str):
    """A run's header `field`, or ABSENT; a shown_clock that is not a
    string reads as absent (§ 4.4), and so does an extra key that is null."""
    if ledger.is_extra_name(field):
        return ledger.extra_value(run, field)
    if field == SHOWN_BLOCKING:
        clock = ledger.shown_clock(run.header)
        return ABSENT if clock is None else clock
    return run.header.get(field, ABSENT)


def _refused_value(run: ledger.Run, field: str):
    """A run's `field` as a refusal shows it: known()'s reading, or for
    shown_clock and an extra key _header_value's, null when absent."""
    if field in BLOCKING:
        return known(run, field)
    value = _header_value(run, field)
    return None if value is ABSENT else value


def match_key(field: str, value) -> str | None:
    """What two runs must share in `field`, as a string. `inputs` match on
    their name and hash pairs in any order, and numbers by value, so
    render_scale 1 matches 1.0 (Vestige).

    Two stand-ins for "missing": ABSENT is a field the header leaves out,
    and its key "absent" matches only another absent field; None is an
    empty inputs list, which refusals treats as matching nothing."""
    if value is ABSENT:
        return "absent"
    if field == "inputs":
        if not value:
            return None
        value = sorted([i["name"], i["hash"]] for i in value)
    return json.dumps(_by_value(value), sort_keys=True)


def _by_value(value):
    """`value` with every number as the exact text of its value, so JSON's
    1 and 1.0 give one key. Booleans stay booleans. The letter before a
    string or a number keeps "1" apart from 1, which extra can hold."""
    if isinstance(value, str):
        return f"s{value}"
    if isinstance(value, bool) or not isinstance(value, (int, float, list, dict)):
        return value
    if isinstance(value, list):
        return [_by_value(v) for v in value]
    if isinstance(value, dict):
        return {k: _by_value(v) for k, v in value.items()}
    return f"n{Fraction(str(value))}"


def refusal_sentence(refused: list[dict]) -> str:
    return f"The runs cannot be compared: {refusal_reason(refused)}."


def refusal_reason(refused: list[dict]) -> str:
    """Each refusing field with the runs' values, and the override that
    would allow it.

    A None among the values is never a null in the file, since a null
    blocking field is a breach. For a field `unknown` may list it is a
    listed one, and for any other a field left out. The two never meet:
    every field `unknown` may list is required, so it is never left out."""
    parts = []
    for entry in refused:
        by_value: dict[str, list[str]] = {}  # the whole value as JSON -> the runs holding it
        cut = {}  # the same key -> the value as the sentence shows it
        for name, value in entry["values"].items():
            key = ("unknown" if entry["field"] in ledger.UNKNOWABLE else "absent") if value is None \
                else json.dumps(value)
            by_value.setdefault(key, []).append(name)
            cut[key] = key if value is None else shown(value, quoting.LONG_QUOTE)
        if entry["field"] == "inputs" and list(by_value) == ["[]"]:
            what = "inputs is empty in every run, so the inputs are unknown"
        elif list(by_value) == ["unknown"]:
            what = f"{entry['field']} is unknown in every run"
        else:
            # Two empty input lists are unknown, not equal (§ 4.2), so say so.
            what = f"{entry['field']} differs: " + "; ".join(
                f"{'[] (unknown)' if value == '[]' else cut[value]} in {', '.join(names)}"
                for value, names in by_value.items())
        parts.append(f"{what} (--override {entry['field']}=REASON compares anyway)")
    return "; ".join(parts)


def unused_override_notices(unused: list[str], why: str = "every run has the same value") -> list[ledger.Notice]:
    """An override_unused warning for each overridden field that did not differ."""
    return [ledger.Notice("override_unused", f"--override {field} was given, but {why}"
                          + (" or no run's must_match names it" if ledger.is_extra_name(field) else ""))
            for field in unused]


def incomplete_sentences(runs: list[Named]) -> list[str]:
    """A run with dropped rows or no close line cannot pass or fail a compare
    (docs/design.md, the writer), nor one whose warm-up has no sure end
    (§ 4.24)."""
    sentences = []
    for r in runs:
        if r.run.close is None:
            sentences.append(f"{r.name} has no close line, so the run did not finish and the "
                             "compare cannot pass or fail.")
        elif r.run.close["rows_dropped"]:
            sentences.append(f"In {r.name} the writer dropped "
                             f"{run_report.counted(r.run.close['rows_dropped'], 'row')}, so the compare "
                             "cannot pass or fail.")
        stop = warmup.unplaced(r.run)
        if stop:
            sentences.append(f"In {r.name} {stop}, so the frames after it cannot be placed in time, the warm-up "
                             "may have left out too many, and the compare cannot pass or fail.")
    return sentences


def incomplete_reason(runs: list[Named]) -> str | None:
    """Why incomplete_sentences' runs make the compare inconclusive, in one
    clause, or None. Scenes and variants show only this. A run cut short
    comes first: it lost frames, where an unsure warm-up only misplaced some."""
    if any(r.run.close is None or r.run.close["rows_dropped"] for r in runs):
        return "a run is incomplete, so a change could be a missing frame"
    unsure = [f"{r.name}'s {stop}" for r in runs if (stop := warmup.unplaced(r.run))]
    if unsure:
        return f"{joined(unsure)} inside the warm-up, so which frames to leave out is not known"
    return None


def load_sentences(runs: list[Named], limits: LoadLimits) -> list[str]:
    """A run taken under load cannot pass or fail a compare (S22): other
    programs shared the machine while it ran."""
    sentences = []
    for r in runs:
        listed = _peaks_listed(r.run, limits)
        if listed:
            sentences.append(f"{r.name} was taken under load: {listed}.")
    return sentences


def _peaks_listed(run: ledger.Run, limits: LoadLimits) -> str:
    """Each peak above its limit in words, or empty when none is."""
    peaks = limits.under_load(run.header)
    listed = "; ".join(f"{name} {value}, above {limit}" for name, value, limit in peaks)
    busiest = ledger.gpu_busiest_other(run.header)
    if busiest is not None and any(name == "gpu_busy_pct.peak" for name, _, _ in peaks):
        listed += (f"; the busiest other program was {quoting.quoted(busiest['name'])}, "
                   f"{busiest['gpu_ms']} ms of GPU time")
    return listed


def load_notices(run: ledger.Run, opening: str = "") -> list[ledger.Notice]:
    """`under_load`, for bisect and budget: they judge a run taken under
    load all the same, so they say so. The limits are compare's defaults."""
    listed = _peaks_listed(run, DEFAULT_LIMITS)
    if not listed:
        return []
    return [ledger.Notice("under_load", f"{opening}the run was taken under load, so other work may have slowed it: "
                          f"{listed}")]


def run_notices(runs: list[Named]) -> list[ledger.Notice]:
    """Each run's own notices and § 4.9 warnings, opening with its name."""
    found = []
    for r in runs:
        for notice in r.run.notices + trust.warnings(r.run, run_report.walled_frames(r.run)):
            found.append(dataclasses.replace(notice, message=f"{r.name}: {notice.message}", line=None))
    return found


def pair_notices(runs: list[Named]) -> list[ledger.Notice]:
    """The warnings about one old run and one new run: each run's own, and
    what differs between them. pairing.py gives those on the whole set."""
    called = {"old": "old", "new": "new"}
    return run_notices(runs) + _differ_notices(runs, called) + _setting_differ_notices(runs, called)


def min_notices(values: dict[str, dict[Measure, Taken]], asked: set[tuple[str, str, str]]) -> list[ledger.Notice]:
    """`min_far_below_median` for one old and one new run's `run_values`,
    by set, over the minimums in `asked`."""
    return [_min_notice(measure, f"the {label} run", taken.value, median)
            for label, held in values.items() for measure, taken in held.items()
            if measure.statistic == "min" and (measure.category, measure.name, "min") in asked
            and MIN_FAR_BELOW * taken.value < (median := held[measure._replace(statistic="median")].value)
            and median > 0]


def noise_of(run: ledger.Run) -> list[dict]:
    """§ 4.10's `noise` entries for one run: per segment kind, in kind
    order, how its frame/wall values scatter about their median. The
    values are those the kind's frame/wall median is taken over, in
    thousandths of a ms; each is above zero (§ 4.4), so the median is
    too."""
    costs = run_report.costs(run)
    entries = []
    for kind in sorted((k for k, name in costs.frame_values if name == "wall"), key=run_report.kind_order):
        walls = costs.frame_values[(kind, "wall")]
        p25, median, p75 = stats.percentiles(walls, 25, 50, 75)
        over = sum(value > 2 * median for value in walls)
        judged = len(walls) >= NOISY_FRAMES
        # Decided on the counts in whole numbers, never on share_pct: it is
        # rounded, so a run just over the limit shows 2.0, and a share in
        # floating point can land a hair either side of the limit.
        entries.append({"segment_kind": kind, "frames": len(walls), "median": median / 1000,
                        "over_twice": over, "share_pct": round(over * 100 / len(walls), 2),
                        "quartile_spread": round((p75 - p25) / median, 3), "judged": judged,
                        "warns": judged and over * 100 > NOISY_SHARE_PCT * len(walls)})
    return entries


def noisy_notices(noise: list[tuple[Named, list[dict]]]) -> list[ledger.Notice]:
    """A `noisy_run` warning for each kind of each run whose noise_of()
    entry warns. `noise` pairs each run with its noise_of()."""
    found = []
    for r, kinds in noise:
        for entry in kinds:
            # The message gives the counts beside the rounded share, so a run
            # just over the limit, at 2.00%, is seen to be over it.
            if entry["warns"]:
                found.append(ledger.Notice(
                    "noisy_run",
                    f"{r.name}: {entry['over_twice']} of its {entry['frames']} frame/wall values in "
                    f"{run_report.kinds_phrase([entry['segment_kind']])}, {entry['share_pct']:.2f}%, are "
                    f"over twice their median of {entry['median']:.3f} ms, where more than "
                    f"{NOISY_SHARE_PCT}% warns; something else may have slowed the run, so re-run it"))
    return found


def _set_notices(runs: list[Named], called: dict[str, str], baseline: bool = False) -> list[ledger.Notice]:
    """The warnings about a whole set. `called` is each set's name in
    them; `baseline` says the old set is a baseline's runs (§ 4.17)."""
    found = []
    starts = {label: [ledger.start_time(r.run.header["started_utc"]) for r in runs if r.set == label]
              for label in ("old", "new")}
    if baseline and max(starts["old"]) < min(starts["new"]):
        found.append(_baseline_first_notice(runs, called, min(starts["old"]), min(starts["new"])))
    elif max(starts["old"]) < min(starts["new"]) or max(starts["new"]) < min(starts["old"]):
        found.append(NOT_INTERLEAVED)
    for label in ("old", "new"):
        found += mixed_build_notices([r for r in runs if r.set == label], called[label])
    found += _differ_notices(runs, called) + _setting_differ_notices(runs, called)
    return found + (_baseline_differ_notices(runs, called) if baseline else [])


def _baseline_first_notice(runs: list[Named], called: dict[str, str], oldest: tuple[datetime, Fraction],
                           first_new: tuple[datetime, Fraction]) -> ledger.Notice:
    """§ 4.17's stand-in for not_interleaved: what the baseline is, and how
    long before the first new run its oldest run started."""
    commits = list(dict.fromkeys(build_name(r.run) for r in runs if r.set == "old"))
    seconds = int((first_new[0] - oldest[0]).total_seconds()) + first_new[1] - oldest[1]
    return ledger.Notice(
        "baseline_not_interleaved",
        f"the {called['old']} runs are a baseline of {'commit' if len(commits) == 1 else 'commits'} "
        f"{quoting.listed(commits)}, started {oldest[0].date().isoformat()} (UTC), {_age(seconds)} before the first "
        f"{called['new']} run; nothing ran in turn with them, so a drift on the machine since then reads "
        "as a change")


def _age(seconds: Fraction) -> str:
    """A length of time in whole days, or hours under a day, or minutes
    under an hour, rounded down."""
    for unit, length in (("day", 86400), ("hour", 3600), ("minute", 60)):
        if seconds >= length:
            return run_report.counted(int(seconds // length), unit)
    return "less than a minute"


def _baseline_differ_notices(runs: list[Named], called: dict[str, str]) -> list[ledger.Notice]:
    """§ 4.17: the driver, or the os when every run names one, is not the
    one the baseline was taken on."""
    found = []
    for field in ("driver", "os"):
        # A listed driver counts as differing (§ 4.18.1). `os` is never
        # listed, being optional, so for it this test is always false.
        if any(field in r.run.unknown for r in runs):
            found.append(ledger.Notice(f"baseline_{field}_differs", f"the {field} is unknown in some runs, "
                                       f"so the {called['new']} runs may not be on the baseline's {field}"))
            continue
        old, new = (sorted({r.run.header.get(field) for r in runs if r.set == label}, key=str)
                    for label in ("old", "new"))
        if old != new and None not in old + new:
            # Quoted, so an empty value still shows (UT Ants).
            shown_old, shown_new = (quoting.listed(f'"{quoting.quoted(value, quoting.LONG_QUOTE)}"' for value in values)
                                    for values in (old, new))
            found.append(ledger.Notice(f"baseline_{field}_differs",
                                       f"the {called['old']} runs' {field} is {shown_old} and the "
                                       f"{called['new']} runs' is {shown_new}"))
    return found


def mixed_build_notices(one_set: list[Named], called: str) -> list[ledger.Notice]:
    """The one warning that is about a single set: its runs are not all
    one build. § 4.16 gives the base's once, not once per variant."""
    if len({build_of(r.run) for r in one_set}) < 2:
        return []
    known_runs = [r for r in one_set if not r.run.unknown & {"commit", "dirty"}]
    if len({build_of(r.run) for r in known_runs}) > 1:
        said = "differ in commit or dirty"
    else:  # the known ones agree, so a listed commit or dirty is the cause
        said = "do not all say their commit and dirty"
    return [ledger.Notice("mixed_build", f"the {called} runs {said}, so they may not be one build")]


def _differ_notices(runs: list[Named], called: dict[str, str]) -> list[ledger.Notice]:
    """§ 4.10: the two sets' medians of a load, clock or temperature field
    differ by more than its limit. Each needs the field in every run."""
    found = []
    for code, field, keys, limit, relative in DIFFERS:
        spans = [r.run.header.get(field, {}) for r in runs]
        key = next((key for key in keys if all(key in span for span in spans)), None)
        if key is None:
            continue
        values = [span[key] for span in spans]
        old, new = (statistics.median(Decimal(repr(v)) for r, v in zip(runs, values, strict=True)
                                      if r.set == label)
                    for label in ("old", "new"))
        allowed = limit * abs(old) if relative else limit  # abs: a clock below zero is not unlike itself
        if abs(new - old) > allowed:
            limit_text = f"{(limit * 100).normalize()}% of the {called['old']}" if relative else str(limit)
            found.append(ledger.Notice(code, f"the {called['old']} runs' median {field}.{key} is {old} and "
                                       f"the {called['new']} runs' is {new}, which differ by more than {limit_text}"))
    return found


def _setting_differ_notices(runs: list[Named], called: dict[str, str]) -> list[ledger.Notice]:
    """§ 4.10: the two sets were not run under the same setting. Each
    needs the field in every run; the same mix on both sides is no
    difference."""
    found = []
    for code, field in SETTINGS_DIFFER:
        if any(field not in r.run.header for r in runs):
            continue
        # Compared whole and as JSON text, so a list can sit in a set and true
        # is not 1; only the sentence cuts a long string short (Vestige).
        old, new = (sorted({_whole(r.run.header[field]) for r in runs if r.set == label})
                    for label in ("old", "new"))
        if old != new:
            shown_old, shown_new = (quoting.listed(shown(json.loads(value)) for value in values)
                                    for values in (old, new))
            found.append(ledger.Notice(code, f"the {called['old']} runs' {field} is {shown_old} and the "
                                       f"{called['new']} runs' is {shown_new}"))
    return found


def _whole(value: object) -> str:
    """A header value as JSON text; a list sorted, since its order says
    nothing (Vestige)."""
    return json.dumps(sorted(value) if isinstance(value, list) else value)


def shown(value: object, most: int = 20) -> str:
    """A header value as it is quoted in a sentence: JSON, each string cut
    to `most` characters and each list after its first quoting.LISTED."""
    if isinstance(value, (list, dict)):
        items = ([shown(item, most) for item in value] if isinstance(value, list)
                 else [f"{shown(key, most)}: {shown(item, most)}" for key, item in value.items()])
        more = f" and {len(items) - quoting.LISTED} more" if len(items) > quoting.LISTED else ""
        inside = ", ".join(items[:quoting.LISTED]) + more
        return f"[{inside}]" if isinstance(value, list) else f"{{{inside}}}"
    return json.dumps(quoting.clip(value, most) if isinstance(value, str) else value)


def run_values(run: ledger.Run, by_segment: bool = False,
               extra: frozenset[tuple[str, str, str]] = frozenset()) -> dict[Measure, Taken]:
    """One value per measure for one run, in thousandths, with the frames
    it is over: the medians and the wall's 99th percentile, as `report`
    gives them, and each (category, name, statistic) in `extra`, a 99th
    percentile (FLED-0076) or a minimum (FLED-0137). A mem measure's
    value is in MB, the others' in ms. With by_segment, a Measure's kind is the whole segment (`view:3`),
    and its value is over that segment's frames alone."""
    costs = run_report.costs(run, by_segment)
    extra_of: dict[tuple[str, str], list[str]] = {}  # (category, name) -> its extra statistics
    for category, name, statistic in sorted(extra):
        extra_of.setdefault((category, name), []).append(statistic)
    values = {}
    for (kind, name), times in costs.frame_values.items():
        # dict.fromkeys: frame/wall has its p99 already, so asking again adds nothing.
        wanted_statistics = list(dict.fromkeys([*(judged for wanted, judged in (*FRAME_MEASURES,
                                                                                *NAMED_FRAME_MEASURES)
                                                  if wanted == name),
                                                *extra_of.get(("frame", name), [])]))
        if not wanted_statistics:  # a frame row neither FRAME_MEASURES nor NAMED_FRAME_MEASURES judges
            continue
        ranks = [stats.RANKS[statistic] for statistic in wanted_statistics]
        for statistic, value in zip(wanted_statistics, stats.percentiles(times, *ranks), strict=True):
            values[Measure(kind, "frame", name, 0, statistic)] = Taken(value, len(times))
    for (kind, category, name, depth), times in (*costs.pass_values.items(), *costs.mem_values.items()):
        values[Measure(kind, category, name, depth, "median")] = Taken(stats.median(times), len(times))
        for statistic in extra_of.get((category, name), []):
            value = stats.percentile(times, stats.RANKS[statistic])
            values[Measure(kind, category, name, depth, statistic)] = Taken(value, len(times))
    return values


def _judge_all(runs: list[Named], floors: Floors, called: dict[str, str], named_measures: tuple[str, ...] = (),
               asked: set[tuple[str, str, str]] = frozenset(), suffixed: set[tuple[str, str]] = frozenset(),
               step3_statistic: str = "median", named_with_suffix: set[tuple[str, str, str]] = frozenset()
               ) -> tuple[list[dict], list[dict], list[str], list[ledger.Notice], dict[Measure, list[str]]]:
    """Every measure all runs share, judged; those only some runs have;
    the names in `named_measures` no run has; the warnings; and
    noisy_advice's `apart`. The warnings: an
    `outlier_run` for each run that stands apart where the frame/wall
    statistic step 3 judges, `step3_statistic`, is noisy, and a
    `min_far_below_median` for each run's min under half its median.
    With `named_measures`, only the statistics `asked` holds count, at
    every depth and kind, the names matched exactly. A p99 named with a
    suffix, in `suffixed`, that any run holds in fewer than
    P99_NEEDS_FRAMES frames is `too_few`. An entry in `named_with_suffix`
    has `suffixed` true. `called` is each set's name in a warning."""
    per_run = [run_values(r.run, extra=extra_to_compute(asked)) for r in runs]
    absent = _absent(per_run, named_measures)
    tick = largest_tick(runs)
    measures, unmatched, run_warnings = [], [], []
    apart: dict[Measure, list[str]] = {}
    noisy = []  # (entry, old, new, floor) of each measure the first look leaves noisy
    # In one order, which a set does not keep, so the run warnings come in it.
    for measure in sorted(set().union(*per_run), key=lambda m: (run_report.kind_order(m.kind), m[1:])):
        if not named_measures and (measure.category, measure.name) in {("frame", n) for n in NAMED_FRAME_NAMES}:
            continue  # judged only when named
        if named_measures and (measure.category, measure.name, measure.statistic) not in asked:
            continue
        present = [r.name for r, values in zip(runs, per_run, strict=True) if measure in values]
        if len(present) < len(runs):
            unmatched.append({**measure_fields(measure), "present_in": present})
            continue
        sets = {label: [(r.name, values[measure]) for r, values in zip(runs, per_run, strict=True)
                        if r.set == label] for label in ("old", "new")}
        old, new = ([taken.value for _, taken in sets[label]] for label in ("old", "new"))
        frames = {label: [taken.frames for _, taken in sets[label]] for label in ("old", "new")}
        floor = change_floor(measure.category, measure.name, centre(old), floors.minimum(measure.category),
                             floors.min_pct, tick)
        by_suffix = measure.statistic == "p99" and (measure.category, measure.name) in suffixed
        named = (measure.category, measure.name, measure.statistic) in named_with_suffix
        judged = _judge(measure, old, new, frames["old"], frames["new"], floor, named)
        if by_suffix and min(frames["old"] + frames["new"]) < P99_NEEDS_FRAMES:
            judged["verdict"], judged["smallest_change"] = "too_few", None
        if measure.statistic == "min":
            median = measure._replace(statistic="median")
            medians = [values[median].value for values in per_run]
            judged["old_medians"], judged["new_medians"] = ([v / 1000 for v, r in zip(medians, runs, strict=True)
                                                             if r.set == label] for label in ("old", "new"))
            run_warnings += [_min_notice(measure, r.name, values[measure].value, median)
                             for r, values, median in zip(runs, per_run, medians, strict=True)
                             if MIN_FAR_BELOW * values[measure].value < median and median > 0]
        measures.append(judged)
        if judged["verdict"] == "noisy":
            noisy.append((judged, old, new, floor))
        if (is_judged_wall(measure.category, measure.name, measure.statistic, step3_statistic)
                and judged["verdict"] == "noisy"):
            for label in ("old", "new"):
                outlier = _outlier([(name, taken.value) for name, taken in sets[label]], floor)
                if outlier:
                    run_warnings.append(_outlier_notice(judged, called[label], outlier, floors.settle))
                    apart.setdefault(measure, []).append(_stands_apart(outlier, called[label]))
    if floors.settle:
        for judged, old, new, floor in noisy:
            _look_again(judged, old, new, floor, len(noisy))
    return sorted(measures, key=_rank), sorted(unmatched, key=_rank), absent, run_warnings, apart


def refuse_too_many_to_settle(runs: int) -> None:
    """§ 4.26: the counting grows with the cube of a set's runs."""
    if runs > settling.MOST_RUNS:
        raise ledger.LedgerError(f"--settle takes at most {settling.MOST_RUNS} runs a set")


def _look_again(judged: dict, old: list[int], new: list[int], floor: Fraction, looks: int) -> None:
    """§ 4.26: give a noisy entry its `second_look`, and the verdict that
    look reaches."""
    look = settling.second_look(old, new, centre(new) - centre(old), floor, looks)
    judged["verdict"] = MEM_VERDICTS.get(look.verdict, look.verdict) if judged["category"] == "mem" else look.verdict
    judged["second_look"] = {
        "low": None if look.low is None else look.low / 1000,
        "high": None if look.high is None else look.high / 1000,
        "looks": looks, "fewest_runs": look.fewest_runs, "runs_needed": look.runs_needed}


def noisy_advice(measure: dict, apart: dict[Measure, list[str]]) -> str:
    """What would settle a noisy entry, as a clause. More runs widen the
    range the first look asks a change to pass, so they never help it
    (FLED-0054); they do sharpen the second look. `apart` holds, by
    measure, a clause for each run an `outlier_run` names. Under --settle
    they come first, since a number of runs reads as a plan (FLED-0162)."""
    look = measure.get("second_look")
    if look is None:
        return "more runs will not settle it, but steadier runs or --settle may"
    stray = apart.get(Measure(measure["segment_kind"], measure["category"], measure["name"], measure["depth"],
                              measure["statistic"]))
    said_first = f"{' and '.join(stray)}, so find out why; " if stray else ""
    return said_first + _second_look_advice(measure, look)


def _second_look_advice(measure: dict, look: dict) -> str:
    """What would settle an entry the second look left noisy."""
    if look["low"] is None:
        return (f"the second look needs at least {look['fewest_runs']} runs in each set to judge "
                f"{run_report.counted(look['looks'], 'noisy measure')}"
                + (", or name fewer with --measure" if look["looks"] > 1 else ""))
    if look["runs_needed"] is None:
        if not look["low"] <= measure["change"] <= look["high"]:
            return "the runs fall into groups, which more runs would not settle, so steady the runs instead"
        return "with no change seen and no smallest change set, no number of runs would settle it"
    if look["runs_needed"] > settling.MOST_RUNS:
        return f"it would take more than {settling.MOST_RUNS} runs a set to settle, so steady the runs instead"
    return f"fresh sets of about {look['runs_needed']} runs each may settle it"


def _min_notice(measure: Measure, run: str, least: int, median: int) -> ledger.Notice:
    """§ 4.10's `min_far_below_median`: a run's min under half its own
    median, as when one repeat skipped its work (Vestige, FLED-0137)."""
    unit = unit_of(measure.category)
    depth = f" at depth {measure.depth}" if measure.depth else ""
    return ledger.Notice("min_far_below_median",
                         f"{run} has a {measure.category}/{measure.name}{depth} min in "
                         f"{run_report.kinds_phrase([measure.kind])} of {least / 1000:.3f} {unit}, under half its "
                         f"own median of {median / 1000:.3f} {unit}, so a repeat may have skipped its work")


class _Outlier(NamedTuple):
    """The run of a set that stands apart, and the range of the others, in thousandths."""
    name: str
    value: int
    lowest: int
    highest: int


def _outlier(named_values: list[tuple[str, int]], floor: Fraction) -> _Outlier | None:
    """The run § 4.10's `outlier_run` names in one set, or None: the set's
    highest or lowest run, when the set's range is at least the floor and
    under half as wide without that run. `named_values` holds each run's
    name and value, in thousandths.

    In a set of three or more, no more than one run can be it. The range
    without the top run and the range without the bottom run together
    cover the whole range, so they cannot both be under half of it. Nor
    can it be an end two runs share, since dropping one leaves the other."""
    if len(named_values) < FEWEST_RUNS:
        # Two runs cannot say which of them stands apart (Vestige). No
        # command judges so small a set; this holds if one ever does.
        return None
    ordered = sorted(named_values, key=lambda named: named[1])
    width = ordered[-1][1] - ordered[0][1]
    if width < floor:
        return None
    for (name, value), others in ((ordered[0], ordered[1:]), (ordered[-1], ordered[:-1])):
        lowest, highest = others[0][1], others[-1][1]
        if 2 * (highest - lowest) < width:
            return _Outlier(name, value, lowest, highest)
    return None


def _stands_apart(outlier: _Outlier, called: str) -> str:
    """Who stands apart, as the warning and the reason both say it."""
    return f"{outlier.name} stands apart from the other {called} runs"


def _outlier_notice(wall: dict, called: str, outlier: _Outlier, settle: bool) -> ledger.Notice:
    """§ 4.10's `outlier_run`; `wall` is the judged measure, the frame/wall
    statistic step 3 judges. Under `settle` it does not say to re-run that
    one: § 4.26 holds for sets taken whole."""
    return ledger.Notice(
        "outlier_run",
        f"{_stands_apart(outlier, called)}: its {_label(wall)} is {outlier.value / 1000:.3f} ms "
        f"and theirs lie from {outlier.lowest / 1000:.3f} to {outlier.highest / 1000:.3f} ms; "
        + ("steady the runs before a fresh set" if settle else "re-run it"))


def absent_names(runs: list[ledger.Run], named_measures: tuple[str, ...]) -> list[str]:
    """The names in `named_measures` none of `runs` has: for runs that
    were read and never judged, such as a refused variant's."""
    return _absent([run_values(run) for run in runs], named_measures)


def _absent(per_run: list[dict[Measure, Taken]], named_measures: tuple[str, ...]) -> list[str]:
    found = {(m.category, m.name) for values in per_run for m in values}
    return [n for n in named_measures if split_named(n)[:2] not in found]


def _judge(measure: Measure, old: list[int], new: list[int], old_frames: list[int], new_frames: list[int],
           floor: Fraction, suffixed: bool = False) -> dict:
    """§ 4.10's table, in exact fractions of a thousandth. `floor` is
    change_floor's for the measure; the frames are each run's holding it;
    `suffixed` says --measure NAME:p99 asked for it."""
    old_centre, new_centre = centre(old), centre(new)
    spread = spread_of(old, new)
    change = new_centre - old_centre
    verdict = change_verdict(change, spread, floor)
    if measure.category == "mem":
        verdict = MEM_VERDICTS.get(verdict, verdict)
    return {
        **measure_fields(measure),
        "old": [v / 1000 for v in old],
        "new": [v / 1000 for v in new],
        "old_frames": old_frames,
        "new_frames": new_frames,
        "old_centre": four_places(old_centre),
        "new_centre": four_places(new_centre),
        "change": four_places(change),
        "change_pct": None if old_centre == 0 else rounded(change / abs(old_centre) * 100, 2),
        "spread": four_places(spread),
        "floor": four_places(floor),
        "smallest_change": four_places(max(spread, floor)),  # where change_verdict starts to call one
        "verdict": verdict,
        "suffixed": suffixed,
    }


def spread_of(old: list[int], new: list[int]) -> int:
    """The wider set's range, whichever set that is."""
    return max(max(old) - min(old), max(new) - min(new))


def change_floor(category: str, name: str, old_centre: Fraction, minimum: Decimal, min_pct: Decimal,
                 tick: Fraction) -> Fraction:
    """The smallest change that counts, in thousandths: `minimum`, in the
    measure's own unit (--min-ms, or --min-mb for a mem measure), or
    `min_pct` percent of the old centre's size, whichever is larger: a
    remainder can be below 0 (§ 4.4). A GPU timing is also no finer than
    the clock that took it."""
    floor = max(Fraction(minimum) * 1000, Fraction(min_pct) / 100 * abs(old_centre))
    if category == "gpu" or (category, name) == ("frame", "gpu_span"):
        floor = max(floor, tick)
    return floor


def change_verdict(change: Fraction, spread: int, floor: Fraction) -> str:
    """§ 4.10's table: "slower", "faster", "noisy" or "unchanged"."""
    if change > spread and change >= floor:
        return "slower"
    if -change > spread and -change >= floor:
        return "faster"
    if spread > 0 and spread >= floor:  # runs that do not vary are never noisy (Vestige)
        return "noisy"
    return "unchanged"


def centre(values: list[int]) -> Fraction:
    """A set of runs' centre: the middle value, or the mean of the two
    middle ones. Not stats.median, the nearest rank `report` gives a
    run's frames, which for two values is the lower."""
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return Fraction(ordered[middle])
    return Fraction(ordered[middle - 1] + ordered[middle], 2)


def largest_tick(runs: list[Named]) -> Fraction:
    """The largest gpu_tick_ns among the runs, in thousandths of a ms (ns
    / 1000); 0 when no run states one."""
    ticks = [Fraction(str(r.run.header["gpu_tick_ns"])) / 1000 for r in runs
             if "gpu_tick_ns" in r.run.header]
    return max(ticks, default=Fraction(0))


def measure_fields(measure: Measure) -> dict:
    return {"segment_kind": measure.kind, "category": measure.category, "name": measure.name,
            "depth": measure.depth, "statistic": measure.statistic, "unit": unit_of(measure.category)}


def _rank(entry: dict) -> tuple:
    """§ 4.10's order: segment kind, then frame measures in FRAME_MEASURES'
    order, then cpu, gpu and mem by old centre, largest first. An
    unmatched entry has no centre, so ranks by name."""
    # A frame measure ranks by JUDGED_FRAME_NAMES' order, its median, then its
    # 99th percentile, then its min, so a :p99 or :min FRAME_MEASURES does not
    # list ranks too.
    frame_names = (*JUDGED_FRAME_NAMES, *NAMED_FRAME_NAMES)
    frame_rank = ((frame_names.index(entry["name"]), FRAME_STATISTIC_ORDER[entry["statistic"]])
                  if entry["category"] == "frame" else (0, 0))
    return (run_report.kind_order(entry["segment_kind"]), CATEGORY_ORDER[entry["category"]], frame_rank,
            -entry.get("old_centre", 0), entry["name"], entry["depth"], entry["statistic"])


def short_kinds(runs: list[Named]) -> tuple[list[str | None], bool]:
    """Segment kinds where some run has fewer than trust.FEWEST_FRAMES frames
    with a wall: their frame time is noisy almost every time (Vestige). A
    run without the kind has 0 of them. And whether every kind is short,
    as in a phase workload, where step 3 then skips none (FLED-0137)."""
    per_run = [Counter(run_report.segment_kind(ledger.frame_segment(rows))
                       for rows in r.run.frames.values() if ("frame", "wall") in rows) for r in runs]
    kinds = set().union(*per_run)
    short = sorted((k for k in kinds if min(c[k] for c in per_run) < trust.FEWEST_FRAMES),
                   key=run_report.kind_order)
    return short, bool(short) and len(short) == len(kinds)


def _verdict(incomplete: str | None, loaded: list[str], measures: list[dict], skipped: list,
             apart: dict[Measure, list[str]], named: bool = False, unmatched: list[dict] | None = None,
             starved: list[str] | None = None, step3_statistic: str = "median"
             ) -> tuple[str, list[str], str | None]:
    """§ 4.10's verdict, first match wins, the sentences saying it, and why
    it is inconclusive, or None. ms and MB never rank against each other,
    so slower passes and larger memory each get a sentence. `named` says
    --measure was given: then a compare that judged nothing cannot pass.
    `incomplete` is incomplete_reason's.
    `starved` names each :p99 measure with no entry judged (FLED-0076),
    and whether some entry of it was too_few. `step3_statistic` is the
    frame/wall statistic step 3 judges; `skipped` the kinds it skips.
    `apart` is noisy_advice's."""
    moved = {word: [m for m in measures if m["verdict"] == word]
             for word in ("slower", "larger", "faster", "smaller")}
    noisy_walls = [m for m in measures
                   if is_judged_wall(m["category"], m["name"], m["statistic"], step3_statistic)
                   and m["verdict"] == "noisy" and m["segment_kind"] not in skipped]
    if incomplete or loaded:
        # One reason only; the sentences before this name every run of
        # both kinds. Incomplete comes first because a missing frame
        # explains a change more directly than load does (UT Ants).
        reason = incomplete or ("a run was taken under load, so its times cannot be trusted; re-run on a quieter "
                                "machine")
        return "inconclusive", [f"The compare is inconclusive: {reason}."], reason
    if moved["slower"] or moved["larger"]:
        sentences = []
        if moved["slower"]:
            sentences.append(_worse_sentence("The new runs are slower", "slower", moved["slower"]))
        if moved["larger"]:
            sentences.append(_worse_sentence("The new runs use more memory", "larger", moved["larger"]))
        return "fail", sentences, None
    if noisy_walls:
        noisy = noisy_walls[0]
        reason = (f"{_label(noisy)} moved {noisy['change']:+.3f} ms, within the runs' spread of "
                  f"{noisy['spread']:.3f} ms; {noisy_advice(noisy, apart)}")
        return "inconclusive", [f"The compare is inconclusive: {reason}."], reason
    if not measures:  # step 3's second half (UT Ants): never pass by judging nothing
        # Each name once, though unmatched lists it per kind, depth and statistic.
        missing = joined(dict.fromkeys(f"{m['category']}/{m['name']}" for m in unmatched or []))
        # No missing name means no run has any: a plain compare refuses
        # that first, so only a scene's, a variant's or a step's compare
        # reaches the last reason; scenes.py and variants.py relabel it
        # LACKS_NAMED, and stepping.py gives it as it is.
        if not named:
            reason = "no measure is in every run, so nothing was judged"
        elif missing:
            reason = f"no named measure is in every run ({missing}), so nothing was judged"
        else:
            reason = "no run of this compare has a named measure, so nothing was judged"
        return "inconclusive", [f"The compare is inconclusive: {reason}."], reason
    if starved:
        short_p99 = [name for name, too_few in starved if too_few]
        absent_p99 = [name for name, too_few in starved if not too_few]
        reasons = ([f"no entry of {joined(short_p99)} is in {P99_NEEDS_FRAMES} frames of every run, which a "
                    "longer run cures"] if short_p99 else []) + (
            [f"{joined(absent_p99)} is in no kind every run has"] if absent_p99 else [])
        reason = f"{'; '.join(reasons)}, so no 99th percentile asked for was judged"
        return "inconclusive", [f"The compare is inconclusive: {reason}."], reason
    sentence = "No measure got slower or larger between the old and new runs"
    for word in ("faster", "smaller"):
        if moved[word]:
            sentence += f"; {run_report.counted(len(moved[word]), 'measure')} got {word}"
    return "pass", [sentence + "."], None


def _starved(suffixed: set[tuple[str, str]], measures: list[dict]) -> list[tuple[str, bool]]:
    """Each --measure NAME:p99 with no entry judged, each being too_few or
    in `unmatched` (§ 4.10), and whether some entry was too_few: only that
    a longer run cures."""
    entries = [m for m in measures if m["suffixed"] and m["statistic"] == "p99"]
    starved = []
    for category, name in sorted(suffixed):
        own = [m for m in entries if (m["category"], m["name"]) == (category, name)]
        if all(m["verdict"] == "too_few" for m in own):
            starved.append((f"{category}/{name}:p99", bool(own)))
    return starved


def _too_few_sentences(measures: list[dict]) -> list[str]:
    """One sentence per too_few entry, with the fewest frames any run holds it in."""
    return [f"The {_label(m)} is not judged: a run holds it in {short_of_p99(min(m['old_frames'] + m['new_frames']))}"
            "; a longer run cures it." for m in measures if m["verdict"] == "too_few"]


def short_of_p99(held: int) -> str:
    """"only 999 frames, fewer than the 1000 a 99th percentile needs"."""
    return f"only {run_report.counted(held, 'frame')}, fewer than the {P99_NEEDS_FRAMES} a 99th percentile needs"


def worst_of(measures: list[dict]) -> dict:
    """The largest change among `measures`, all in one unit; ties by
    percent. The verdict sentence names it."""
    return max(measures, key=lambda m: (m["change"], m["change_pct"] or 0))


def worse_measure(measures: list[dict]) -> dict:
    """The measure a failing scene or variant is named for: its largest
    slowdown, or without one its largest growth in memory. Only for a
    compare whose verdict is `fail`, which has one or the other."""
    worse = ([m for m in measures if m["verdict"] == "slower"]
             or [m for m in measures if m["verdict"] == "larger"])
    return worst_of(worse)


def rose_sentence(subject: str, measure: dict, where: str = "") -> str:
    """"atrium is slower: the gpu/opaque median in view rose from 3.100
    to 3.512 ms.": how § 4.14 names a failing scene and § 4.16 a failing
    variant. `where` ends the sentence, for a scene's segment."""
    opening = "is slower" if measure["verdict"] == "slower" else "uses more memory"
    return (f"{subject} {opening}: the {measure_phrase(measure)} rose from {measure['old_centre']:.3f} to "
            f"{measure['new_centre']:.3f} {measure['unit']}{where}.")


def measure_phrase(measure: dict) -> str:
    """"gpu/opaque median in view"; an unsegmented measure names no kind."""
    kind = f" in {measure['segment_kind']}" if measure["segment_kind"] else ""
    return f"{measure['category']}/{measure['name']} {measure['statistic']}{kind}"


def _worse_sentence(opening: str, word: str, measures: list[dict]) -> str:
    """Names the largest change among `measures`, all in one unit."""
    worst = worst_of(measures)
    unit = worst["unit"]
    look = worst.get("second_look")
    why = (f"beyond the runs' spread of {worst['spread']:.3f} {unit}" if look is None else
           f"which the second look puts between {look['low']:.3f} and {look['high']:.3f} {unit}")
    return (f"{opening}: {run_report.counted(len(measures), 'measure')} got {word}; the largest is "
            f"{_label(worst)}, up {worst['change']:.3f} {unit}{_pct(worst)}, {why}.")


def _wall_sentences(measures: list[dict]) -> list[str]:
    """The frame/wall median per segment kind. Where no change was called,
    each says above what size one would have been, unless any would."""
    sentences = []
    for m in measures:
        if (m["category"], m["name"], m["statistic"]) != ("frame", "wall", "median"):
            continue
        # The first look's: --settle may call a smaller one.
        uncalled = m["verdict"] in ("unchanged", "noisy") and m["smallest_change"] and "second_look" not in m
        # Rounded up, as render.py's table rounds it: an uncalled change never prints as large.
        smallest = Decimal(str(m["smallest_change"] or 0)).quantize(Decimal("0.001"), ROUND_CEILING)
        limit = f"; a change above {smallest} ms would have been called" if uncalled else ""
        sentences.append(f"In {run_report.kinds_phrase([m['segment_kind']])} the median frame/wall went from "
                         f"{m['old_centre']:.3f} ms to {m['new_centre']:.3f} ms ({m['verdict']}){limit}.")
    return sentences


def absent_sentence(absent: list[str], all_read: bool = True) -> str:
    """§ 4.10: a named measure no run has refuses the compare. Under
    --by-scene a scene's runs may go unread, and then the sentence claims
    only the runs read (DOOM Ants)."""
    pronoun = "it" if len(absent) == 1 else "they"
    runs = "run" if all_read else "run read"
    return (f"No {runs} has {joined(absent, 'or')}, so {pronoun} cannot be judged; a name matches "
            "exactly, case included.")


def joined(names, word: str = "and") -> str:
    """`a`, `a and b`, `a, b and c`: names as a sentence lists them."""
    names = list(names)
    if len(names) < 2:
        return "".join(names)
    return f"{', '.join(names[:-1])} {word} {names[-1]}"


def _label(measure: dict) -> str:
    return (f"{measure['category']}/{measure['name']} {measure['statistic']} in "
            f"{run_report.kinds_phrase([measure['segment_kind']])}")


def _pct(measure: dict) -> str:
    return "" if measure["change_pct"] is None else f" ({measure['change_pct']:+.1f}%)"


def _static_diff(runs: list[Named]) -> list[dict]:
    """Each dotted key of the static lines whose value is not the same in
    every run, with every run's value as written; absent is None."""
    flat = [_flatten(r.run.static or {}) for r in runs]
    keys = list(dict.fromkeys(key for facts in flat for key in facts))
    diff = []
    for key in keys:
        values = {r.name: facts.get(key) for r, facts in zip(runs, flat, strict=True)}
        if len({json.dumps(v, sort_keys=True) for v in values.values()}) > 1:
            diff.append({"key": ".".join(key), "values": values})
    return diff


def _flatten(value: dict, prefix: tuple[str, ...] = ()) -> dict:
    """Objects become paths of keys; anything else, an array included, is
    one value. A path is kept in parts, so a key "a.b" and b inside a stay
    two facts."""
    facts = {}
    for key, item in value.items():
        path = (*prefix, key)
        if isinstance(item, dict):
            facts.update(_flatten(item, path))
        else:
            facts[path] = item
    return facts


def four_places(thousandths: Fraction | int) -> float:
    """A measure's value in its unit, to four places, half away from zero (§ 4.10)."""
    return rounded(Fraction(thousandths) / 1000, 4)


def rounded(value: Fraction, places: int) -> float:
    """`value` to `places` decimal places, half away from zero, in integers:
    a Decimal division would round once at its own precision first (DOOM
    Ants)."""
    scaled = abs(value) * 10**places
    whole = (2 * scaled.numerator + scaled.denominator) // (2 * scaled.denominator)
    return float(Fraction(whole if value >= 0 else -whole, 10**places))
