"""`compare --pair-by`: one old run against one new run, over many pairs,
and one answer for them all (FLED-0161).

The rules are docs/specs/FLED-0001-run-file-format.md § 4.27. A build
measured once on each of many scenes gives no scene the three runs a
compare needs, but each scene's own difference says which way that scene
went. This judges the middle difference by counting signs: scenes that
cost 2 ms and 20 ms do not scatter alike, and a count does not ask that
they do. It says nothing of any one scene.

Values are thousandths, as stats.py's.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass, field
from decimal import Decimal
from fractions import Fraction
from typing import NamedTuple

import compare
import ledger
import quoting
import run_report
import scenes
import settling

PAIR_BY = ("scene", "order")
DEFAULT_ASKED = {("frame", "wall", "median")}
WORSE = ("slower", "larger")


@dataclass
class _Pair:
    """One old run and one new run, and why they are not judged, if so."""
    name: str  # the scene, or "pair 3" under order
    old: str | None  # paths; None for a side with no run
    new: str | None
    reason: str | None = None
    first: str | None = None  # "old" or "new", whichever started first; None when unread or together
    values: dict[str, dict[compare.Measure, int]] = field(default_factory=dict)  # by side


class _Read(NamedTuple):
    """What is kept of the runs once each pair is read and let go."""
    notices: list[ledger.Notice]
    said: list[str]  # § 4.20's sentences on generated frames
    unused: list[str]  # the overridden fields that differed in no pair
    names: set[tuple[str, str]]  # every (category, name) some run read holds
    tick: Fraction  # the longest GPU clock tick of a pair judged, in thousandths of a ms
    starts: dict[str, list]  # each side's start times, of the pairs judged
    all_read: bool  # whether every file was read


def fewest_pairs(looks: int) -> int:
    """The fewest pairs that give a range: where every pair going one way
    is rare enough not to be chance."""
    pairs = 1
    while not _rank_kept(pairs, looks):
        pairs += 1
    return pairs


def _rank_kept(pairs: int, looks: int) -> int:
    """k, where the range runs from the k-th lowest difference to the k-th
    highest; 0 when there are too few pairs for one. When nothing changed
    each pair is as likely to go either way, so this is the exact binomial
    count, in integers. `looks` is how many measures share the 99%."""
    kept, count = 0, 0
    while True:
        count += math.comb(pairs, kept)  # ways for at most `kept` pairs to go the other way
        if count * settling.ONE_IN * looks > 2**pairs:
            return kept
        kept += 1


def compare_pairs(old: list[str], new: list[str], pair_by: str, overrides: dict[str, str], floors: compare.Floors,
                  limits: compare.LoadLimits = compare.DEFAULT_LIMITS, named_measures: tuple[str, ...] = (),
                  all_frames: bool = False, warmup_us: int = 0) -> dict:
    """{"verdict", "summary", "warnings", "overrides", "result"} for the
    files at `old` and `new`, paired by `pair_by`, one of PAIR_BY.
    LedgerError when they cannot be paired. A pair that cannot be judged
    is left out with its reason, and the answer is then inconclusive: a
    broken scene must not vanish into a pass."""
    noun = "scene" if pair_by == "scene" else "pair"
    pairs, unread = (_by_scene if pair_by == "scene" else _by_order)(old, new, all_frames, warmup_us)
    asked = compare.asked_statistics(named_measures) or DEFAULT_ASKED
    read = _read_pairs(pairs, pair_by, overrides, limits, named_measures, asked, all_frames, warmup_us)

    override_list = [{"field": f, "reason": r} for f, r in overrides.items()]
    opening = compare.overrides_sentences(override_list)
    judged = [p for p in pairs if p.reason is None]
    left_out = [f"{_shown(p)} ({p.reason})" for p in pairs if p.reason]
    unread_said = [f"{u['path']} ({u['reason']})" for u in unread]
    absent = [n for n in named_measures if compare.split_named(n)[:2] not in read.names]
    if absent and read.names:  # a misspelt name must not pass by judging nothing
        return {"verdict": "error", "warnings": [], "overrides": override_list,
                "summary": [*opening, compare.absent_sentence(absent, all_read=read.all_read and not unread)],
                "result": {"named_measures": list(named_measures)}}

    notices = [*read.notices, *_order_notices(judged, read.starts),
               *compare.unused_override_notices(read.unused, "it differs in no pair")]
    measures, one_run_only, looks = _measures(judged, floors, read.tick)
    summary = [*opening]
    if named_measures:
        summary.append(f"Judging only {compare.joined(named_measures)}.")
    summary += read.said
    if not judged:
        verdict = "error"
        summary.append(f"No {noun} could be compared: {', '.join(left_out + unread_said)}.")
        summary += run_report.warning_sentences(notices)
    else:
        verdict, sentences = _verdict(measures, one_run_only, asked, noun, len(judged), left_out, unread_said)
        summary += sentences + run_report.warning_sentences(notices)
        summary += [_measure_sentence(m, noun, floors.min_pct) for m in measures]
        summary += [f"The {_phrase(m)} is not judged: no {noun} holds it in both runs; {m['old']} "
                    f"held it in the old run only and {m['new']} in the new." for m in one_run_only]
        if looks > 1:
            summary.append(f"{looks} measures share the 99%, so each range is wider than one alone.")
        summary.append(f"This judges the build over the {noun}s together, not any one {noun}.")
    return {"verdict": verdict, "summary": summary, "warnings": run_report.warning_entries(notices),
            "overrides": override_list,
            "result": {
                "pair_by": pair_by,
                "pairs": [{"name": p.name, "old": p.old, "new": p.new, "first": p.first, "reason": p.reason}
                          for p in pairs],
                "unread": unread,
                "pair_measures": measures,
                "one_run_only": one_run_only,
                # Not named_measures, which older schemas read as a refusal (FLED-0041 § 4.4).
                "measures_asked": list(named_measures),
                "min_ms": float(floors.min_ms),
                "min_mb": float(floors.min_mb),
                "min_pct": float(floors.min_pct),
                "max_load": float(limits.max_load),
                "max_gpu_busy": float(limits.max_gpu_busy),
                "all_frames": all_frames,
            }}


# ---------------------------------------------------------------- the pairs

def _by_scene(old: list[str], new: list[str], all_frames: bool, warmup_us: int) -> tuple[list[_Pair], list[dict]]:
    """A pair for each scene, by name, and the files whose scene cannot be told."""
    paths: dict[str, dict[str, str]] = {}
    unread = []
    for label, path in [("old", p) for p in old] + [("new", p) for p in new]:
        scene, reason = scenes.scene_of(path, all_frames, warmup_us)
        if reason is not None:
            unread.append({"path": path, "set": label, "reason": reason})
            continue
        sides = paths.setdefault(scene, {})
        if label in sides:
            raise ledger.LedgerError(f"scene {quoting.clip(scene, quoting.LONG_QUOTE)!r} has two {label} runs, "
                                     f"{sides[label]} and {path}; --pair-by scene takes one a side. --by-scene judges "
                                     "scenes run three times or more, and --pair-by order pairs repeats")
        sides[label] = path
    _refuse_twice([*old, *new])  # a build compared with itself; twice on one side is said above
    return [_Pair(scene, sides.get("old"), sides.get("new")) for scene, sides in sorted(paths.items())], unread


def _refuse_twice(paths: list[str]) -> None:
    seen: dict[str, str] = {}  # the file itself, whatever the spelling of its path -> the path given
    for path in paths:
        real = os.path.realpath(path)
        if real in seen:
            again = "given twice" if path == seen[real] else f"{seen[real]} again"
            raise ledger.LedgerError(f"--pair-by takes each file once: {path} is {again}")
        seen[real] = path


def _by_order(old: list[str], new: list[str], _all_frames: bool, _warmup_us: int) -> tuple[list[_Pair], list[dict]]:
    """The first old run with the first new one, and so on. A file given
    twice would count one measurement as several pairs."""
    _refuse_twice([*old, *new])
    if len(old) != len(new):
        raise ledger.LedgerError(f"--pair-by order needs as many --new runs as --old: there are {len(old)} old and "
                                 f"{len(new)} new")
    return [_Pair(f"pair {i}", *paths) for i, paths in enumerate(zip(old, new, strict=True), 1)], []


def _shown(pair: _Pair) -> str:
    """A pair's name as a sentence gives it: cut like any header string (§ 4.8)."""
    return quoting.clip(pair.name, quoting.LONG_QUOTE)


def _read_pairs(pairs: list[_Pair], pair_by: str, overrides: dict[str, str], limits: compare.LoadLimits,
                named_measures: tuple[str, ...], asked: set[tuple[str, str, str]], all_frames: bool,
                warmup_us: int) -> _Read:
    """Read each pair, give it its values or its reason, and let its runs
    go before the next, so memory grows with one pair."""
    keys = compare.named_keys([path for p in pairs for path in (p.old, p.new) if path is not None])
    extra = compare.extra_to_compute(asked)
    notices, said, names, tick = [], [], set(), Fraction(0)
    starts: dict[str, list] = {"old": [], "new": []}
    builds: dict[str, list[compare.Named]] = {"old": [], "new": []}
    all_read = True
    unused: set[str] | None = None  # None until some pair's headers were compared
    for pair in pairs:
        runs = r = None  # lets the last pair go before the next is read
        runs, pair.reason = _runs_of(pair, pair_by, all_frames, warmup_us)
        all_read &= len(runs) == sum(path is not None for path in (pair.old, pair.new))
        values = {r.set: compare.run_values(r.run, extra=extra) for r in runs}
        names |= {(m.category, m.name) for held in values.values() for m in held}
        if pair.reason:
            continue
        try:
            refused, pair_unused = compare.refusals(runs, overrides, named_measures, keys)
        except ledger.LedgerError as error:  # a must_match value that cannot be compared
            pair.reason = str(error)
            continue
        unused = set(pair_unused) if unused is None else unused & set(pair_unused)
        pair.first = _first(runs)
        loaded = [sentence.removesuffix(".") for sentence in compare.load_sentences(runs, limits)]
        pair.reason = (compare.refusal_reason(refused) if refused else
                       compare.incomplete_reason(runs) or "; ".join(loaded) or None)
        if pair.reason:
            continue
        opening = f"{_shown(pair)}: "
        said += [opening + sentence for sentence in compare.generated_sentences(runs, all_frames)]
        own = compare.pair_notices(runs) + compare.min_notices(values, asked)
        notices += [ledger.Notice.from_entry(n.entry(), opening) for n in own]
        tick = max(tick, compare.largest_tick(runs))
        for r in runs:
            starts[r.set].append(ledger.start_time(r.run.header["started_utc"]))
            builds[r.set].append(r._replace(run=ledger.Run(r.path, header=r.run.header)))  # the header alone
            pair.values[r.set] = {m: taken.value for m, taken in values[r.set].items()
                                  if (m.category, m.name, m.statistic) in asked}
    for label, header_only in builds.items():
        notices += compare.mixed_build_notices(header_only, label)
    return _Read(notices, said, [f for f in overrides if f in (unused or ())], names, tick, starts, all_read)


def _runs_of(pair: _Pair, pair_by: str, all_frames: bool,
             warmup_us: int) -> tuple[list[compare.Named], str | None]:
    """The pair's runs that can be read, named old and new, and why the
    pair cannot be judged, or None."""
    runs, reason = [], None
    for label, path in (("old", pair.old), ("new", pair.new)):
        if path is None:
            reason = reason or f"no {label} run"
            continue
        run, why = scenes.read_whole(path, all_frames, warmup_us)
        if run is None:
            reason = reason or f"the {label} run is unread: {why}"
        elif not run_report.walled_frames(run):  # it crashed at once, say: no row of it can be missed
            reason = reason or f"the {label} run has no frame/wall to judge"
        elif pair_by == "scene" and run.header["scene"] != pair.name:  # its header named this scene a moment ago
            reason = reason or f"the {label} run changed since it was first read"
        else:
            runs.append(compare.Named(label, label, path, run))
    return runs, reason


def _first(runs: list[compare.Named]) -> str | None:
    old, new = (ledger.start_time(r.run.header["started_utc"]) for r in runs)
    return None if old == new else "old" if old < new else "new"


def _order_notices(judged: list[_Pair], starts: dict[str, list]) -> list[ledger.Notice]:
    """Two ways the order of the runs can read as a change: signs see
    neither (DOOM Ants)."""
    if len(judged) < 2:
        return []
    if max(starts["old"]) < min(starts["new"]) or max(starts["new"]) < min(starts["old"]):
        return [compare.NOT_INTERLEAVED]
    [first, *others] = {p.first for p in judged}
    if first is None or others:
        return []
    return [ledger.Notice("same_side_first", f"the {first} run started first in every pair, so anything that running "
                          "second does, such as meeting a warmer GPU, reads as a change; swap which build goes first "
                          "from pair to pair")]


# -------------------------------------------------------------- the judging

def _measures(judged: list[_Pair], floors: compare.Floors, tick: Fraction) -> tuple[list[dict], list[dict], int]:
    """Each measure asked for that both runs of some pair hold, judged; those
    only one run of a pair ever holds, with how many old and new runs do;
    and how many measures share the 99%."""
    held: dict[compare.Measure, list[_Pair]] = {}
    one_sided: dict[compare.Measure, dict[str, int]] = {}
    for pair in judged:
        old, new = pair.values["old"], pair.values["new"]
        for measure in old.keys() & new.keys():
            held.setdefault(measure, []).append(pair)
        for measure in old.keys() ^ new.keys():
            one_sided.setdefault(measure, {"old": 0, "new": 0})["old" if measure in old else "new"] += 1
    # Counted by how many pairs hold each measure, never by how they came
    # out, so the count cannot lean towards a verdict.
    looks = max(1, sum(len(holding) >= fewest_pairs(1) for holding in held.values()))
    order = {category: i for i, category in enumerate(compare.CATEGORY_ORDER)}

    def place(m: compare.Measure) -> tuple:
        return run_report.kind_order(m.kind), order[m.category], m.name, m.depth, m.statistic

    measures = [_judge(measure, held[measure], sum(one_sided.get(measure, {}).values()), floors, tick, looks)
                for measure in sorted(held, key=place)]
    one_run_only = [{**compare.measure_fields(measure), **one_sided[measure]}
                    for measure in sorted(one_sided.keys() - held.keys(), key=place)]
    return measures, one_run_only, looks


def _percent(old: int, new: int) -> Fraction | float:
    """A pair's own change in percent of its old run. From nothing to
    something is more than any percent."""
    if old:
        return Fraction(new - old, abs(old)) * 100
    return Fraction(0) if new == old else math.copysign(math.inf, new - old)


def _judge(measure: compare.Measure, holding: list[_Pair], one_sided: int, floors: compare.Floors, tick: Fraction,
           looks: int) -> dict:
    """§ 4.27's table for one measure. A change counts when it reaches both
    floors, the absolute one and the percent."""
    rows = [(p.name, p.values["old"][measure], p.values["new"][measure]) for p in holding]
    changes = sorted(new - old for _, old, new in rows)
    percents = sorted(_percent(old, new) for _, old, new in rows)
    # change_floor's absolute half: the percent half is each pair's own here.
    least = compare.change_floor(measure.category, measure.name, Fraction(0), floors.minimum(measure.category),
                                 Decimal(0), tick)
    least_pct = Fraction(floors.min_pct)
    k = _rank_kept(len(rows), looks)
    middle, middle_pct = compare.centre(changes), _middle(percents)
    low, high, low_pct, high_pct = (changes[k - 1], changes[-k], percents[k - 1], percents[-k]) if k else (None,) * 4
    counts = abs(middle) >= least and middle_pct is not None and abs(middle_pct) >= least_pct
    if not k:
        verdict = "too_few"
    elif low > 0 and counts:
        verdict = "slower"
    elif high < 0 and counts:
        verdict = "faster"
    elif (low == high == 0 or -least < low and high < least or -least_pct < low_pct and high_pct < least_pct):
        verdict = "unchanged"
    else:
        verdict = "noisy"
    if measure.category == "mem":
        verdict = compare.MEM_VERDICTS.get(verdict, verdict)
    return {
        **compare.measure_fields(measure),
        "verdict": verdict,
        "pairs": len(rows),
        "fewest_pairs": fewest_pairs(looks),
        "one_sided": one_sided,
        "rose": sum(change > 0 for change in changes),
        "fell": sum(change < 0 for change in changes),
        "equal": changes.count(0),
        "change": compare.four_places(middle),
        "low": None if low is None else low / 1000,
        "high": None if high is None else high / 1000,
        "change_pct": _two_places(middle_pct, least_pct),
        "low_pct": _two_places(low_pct, least_pct),
        "high_pct": _two_places(high_pct, least_pct),
        "floor": compare.four_places(least),
        "differences": [{"pair": name, "old": old / 1000, "new": new / 1000, "change": (new - old) / 1000,
                         "change_pct": _two_places(_percent(old, new), least_pct)} for name, old, new in rows],
    }


def _middle(ordered: list[Fraction | float]) -> Fraction | float | None:
    """compare.centre, for values of which some may be endless. None when
    the two middle ones are endless in opposite ways."""
    half = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[half]
    below, above = ordered[half - 1], ordered[half]
    if below == above:
        return below
    return None if math.isinf(below) and math.isinf(above) else (below + above) / 2


def _two_places(percent: Fraction | float | None, least: Fraction) -> float | None:
    """A percent for the result; None for none, or for one with no end. One
    under `least`, --min-pct, is never rounded up to it, or the figure
    would contradict the verdict."""
    if percent is None or math.isinf(percent):
        return None
    if abs(percent) < least <= abs(Fraction(str(compare.rounded(percent, 2)))):
        return math.trunc(percent * 100) / 100
    return compare.rounded(percent, 2)


# ----------------------------------------------------------------- the text

def _verdict(measures: list[dict], one_run_only: list[dict], asked: set[tuple[str, str, str]], noun: str,
             judged: int, left_out: list[str], unread: list[str]) -> tuple[str, list[str]]:
    """§ 4.27's verdict once some pair was judged, first match wins, and the
    sentences before the figures."""
    if left_out or unread:
        missing = [f"{len(left_out)} of {run_report.counted(judged + len(left_out), noun)}"] if left_out else []
        missing += [run_report.counted(len(unread), "file")] if unread else []
        return "inconclusive", [
            f"The compare is inconclusive: {compare.joined(missing)} could not be judged, and a change there would go "
            f"unseen. The figures below are over the {run_report.counted(judged, noun)} that could, and are not the "
            "verdict.", *(f"Left out: {one}." for one in left_out + unread)]
    if any(m["verdict"] in WORSE for m in measures):
        return "fail", []
    # A kind few scenes have is passed over, but only beside one that was judged.
    answered = {(m["category"], m["name"], m["statistic"]) for m in measures if m["verdict"] != "too_few"}
    unanswered = [f"{category}/{name} {statistic}" for category, name, statistic in sorted(asked - answered)]
    if unanswered:
        return "inconclusive", [f"The compare is inconclusive: too few {noun}s hold {compare.joined(unanswered)} in "
                                "both runs to judge."]
    # Enough runs to be judged on, had both runs of each pair held it: a pass or kind one build renamed, say.
    enough = fewest_pairs(1)
    parted = [m for m in measures if m["verdict"] == "too_few" and m["pairs"] + m["one_sided"] >= enough]
    parted += [m for m in one_run_only if m["old"] + m["new"] >= enough]
    if parted:
        return "inconclusive", [f"The compare is inconclusive: {compare.joined([_phrase(m) for m in parted])} is in "
                                f"one run only of too many {noun}s, so a change there would go unseen."]
    noisy = [m for m in measures if m["verdict"] == "noisy"]
    unclear = [_phrase(m) for m in noisy if not _one_way(m)]
    small = [_phrase(m) for m in noisy if _one_way(m)]
    whys = [f"the {noun}s disagree too much on {compare.joined(unclear)}"] if unclear else []
    whys += [f"{compare.joined(small)} changed, but not clearly by enough to count"] if small else []
    if whys:
        return "inconclusive", [f"The compare is inconclusive: {'; '.join(whys)}."]
    return "pass", []


def _one_way(m: dict) -> bool:
    """Whether the whole range is on one side of 0: the build did change."""
    return m["low"] > 0 or m["high"] < 0


def _answer(m: dict) -> str:
    if m["verdict"] != "noisy" or not _one_way(m):
        return ANSWERS[m["verdict"]]
    way = "slower" if m["low"] > 0 else "faster"
    if m["category"] == "mem":
        way = "using more memory" if m["low"] > 0 else "using less memory"
    return f"the new build is {way}, but not clearly by enough to count"


def _phrase(measure: dict) -> str:
    return compare.measure_phrase(measure) + (f" at depth {measure['depth']}" if measure["depth"] else "")


ANSWERS = {"slower": "the new build is slower", "faster": "the new build is faster",
           "larger": "the new build uses more memory", "smaller": "the new build uses less memory",
           "unchanged": "the new build shows no change that counts",
           "noisy": "it is not clear whether the new build changed"}


def _measure_sentence(m: dict, noun: str, min_pct: Decimal) -> str:
    """A measure's answer with everything it rests on: the middle change,
    its range in both units, the pairs each way, and the floors."""
    held = run_report.counted(m["pairs"], noun)
    beside = f"; {run_report.counted(m['one_sided'], noun)} had it in one run only" if m["one_sided"] else ""
    if m["verdict"] == "too_few":
        return (f"The {_phrase(m)} is not judged: {held} {'holds' if m['pairs'] == 1 else 'hold'} it in both runs, and "
                f"it needs at least {m['fewest_pairs']}{beside}.")
    unit = m["unit"]
    percent = f"with no percent, since the old value is 0 in too many of the {noun}s" if m["change_pct"] is None else (
        f"{m['change_pct']:+.2f}% ({_end(m['low_pct'])} to {_end(m['high_pct'])})")
    up, down = ("larger", "smaller") if m["category"] == "mem" else ("slower", "faster")
    equal = f", {m['equal']} equal" if m["equal"] else ""
    return (f"Over {held} {_answer(m)}: the middle change in {_phrase(m)} is {_exact(m['change'], '+')} {unit} (99% "
            f"range {m['low']:+.3f} to {m['high']:+.3f}), {percent}; {m['rose']} {up}, {m['fell']} {down}{equal}"
            f"{beside}. A change counts from {_exact(m['floor'])} {unit} and "
            f"{run_report.num(min_pct)}%.")


def _exact(value: float, sign: str = "") -> str:
    """Three places, or the four the result holds where three would round
    a change up to the floor it does not reach."""
    return f"{value:{sign}.{3 if round(value, 3) == value else 4}f}"


def _end(percent: float | None) -> str:
    return "no limit" if percent is None else f"{percent:+.2f}%"
