"""One run: cost ranking, bound-by share, worst frames and pacing (S2,
S3, S13, S14).

Builds the `report` command's opening sentences, warnings and result, in
the shape of docs/specs/FLED-0001-run-file-format.md § 4.7 and § 4.8,
and the helpers that word them, which floor_check.py and the commands
over many runs share. Nothing here names the file or a line number:
INV-3 and INV-4 need the same rows to give byte-identical JSON whatever
the path, line endings or row order. So warnings name the frame instead.
"""

from __future__ import annotations

from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

import ledger
import stats
import trust

WORST_FRAMES = 10
SPAN = {"cpu": "cpu_span", "gpu": "gpu_span"}  # the span each category's passes are shares of
REMAINDER = {"cpu": "cpu_remainder", "gpu": "gpu_remainder"}
FRAME_ORDER = ["cpu_span", "gpu_span", "wall", "fence_wait", "present_wait", "shown_interval"]
# § 4.8: dropped rows and an unfinished run open the sentences, before other warnings.
FIRST_WARNINGS = ("rows_dropped", "unfinished")
# Warnings that tell the reader to act on the run each names, so every one
# has its sentence and none is counted as "more like it" (DOOM Ants); and
# too_few_for_low, whose sentence is the only place its kind is named (ExperiRays).
EACH_SAID = ("outlier_run", "noisy_run", "too_few_for_low", "min_far_below_median")
# § 4.9: below this many frames in a kind, both 0.1% lows are its slowest frame's time.
LOW_FRAMES = 1000
THOUSANDTH = Decimal("0.001")
SHOWN_LOWS = "shown_lows: "  # opens too_few_for_low's message on the shown lows


def report(run: ledger.Run) -> dict:
    """{"summary", "warnings", "result"} for one Run. A Run that breaks the
    format raises LedgerError naming its first breach: § 6, never skip a row."""
    refuse_breaches(run)
    costs = Costs(run)
    passes = costs.passes()
    if imported(run):  # with no passes, a remainder is the whole span (§ 4.18)
        passes = [entry for entry in passes if entry["name"] not in REMAINDER.values()]
    result = {
        "passes": passes,
        "frame_times": costs.frame_times(),
        "pacing": _pacing(run),
        "shown_pacing": _shown_pacing(run),
        "lows": _lows(costs, "wall"),
        "shown_lows": _lows(costs, "shown_interval"),
        "bound_by": _bound_by(run),
        "worst_frames": _worst_frames(run),
        "missing_gpu_frames": costs.missing_gpu,
        "static": run.static,
        "shown_clock": ledger.shown_clock(run.header),
    }
    # too_few_for_low and shown_wall_mismatch are last in § 4.9's table, so they follow trust's.
    notices = (run.notices + trust.warnings(run, walled_frames(run)) + _too_few_for_low(result["lows"])
               + _too_few_for_low(result["shown_lows"], SHOWN_LOWS) + trust.shown_wall_mismatch(run))
    warnings = warning_entries(notices)
    summary = warning_sentences(notices)
    if costs.missing_gpu:
        message = missing_gpu_message(costs.missing_gpu)
        warnings.append({"code": "gpu_missing", "message": message})
        summary.append(f"{message[0].upper()}{message[1:]}.")
    summary += _headline(run, result, costs)
    return {"summary": summary, "warnings": warnings, "result": result}


def imported(run: ledger.Run) -> bool:
    """Whether `import presentmon` wrote the run: its tool is PresentMon."""
    return run.header["tool"]["name"] == "PresentMon"


def missing_gpu_message(count: int) -> str:
    """The gpu_missing warning, for `count` frames with no GPU result (INV-5)."""
    return (f"{_frames_have(count)} no GPU result; they are left out of the GPU figures, not "
            "counted as zero")


def walled_frames(run: ledger.Run) -> int:
    """How many frames have a frame/wall row: the frames `report` measures."""
    return sum(("frame", "wall") in rows for rows in run.frames.values())


def warning_entries(notices: list[ledger.Notice]) -> list[dict]:
    """Notices as the result's `warnings` list (§ 4.8)."""
    return [n.entry() for n in notices]


def refuse_breaches(run: ledger.Run) -> None:
    if run.breaches:
        first = run.breaches[0]
        raise ledger.LedgerError(f"{first.message}; the file breaks the run-file format, so it "
                                 "cannot be judged (`check` lists every breach)", run.path, first.line)


def costs(run: ledger.Run, by_segment: bool = False) -> Costs:
    """The run's Costs, built on the first call and kept on the run:
    compare and each variant ask for the same run's several times. Use
    this wherever a run's Costs may be asked for again; build Costs
    directly only for `only`, which is never kept."""
    kept = run.derived.setdefault("costs", {})
    if by_segment not in kept:
        kept[by_segment] = Costs(run, by_segment)
    return kept[by_segment]


class Costs:
    """Every frame's rows sorted into per-pass and per-frame-measure lists,
    keyed by segment kind. A cpu or gpu row counts only in a frame that has
    that category's span (INV-5): a frame whose GPU result never arrived is
    left out, never counted as 0 ms.

    With by_segment, the lists are keyed by the whole segment (`view:2`)
    rather than its kind, for `bisect --segment`. `mem_values` holds the mem
    rows, which `report` does not show. With `only`, just those frame
    numbers count, for `budget --warmup-s`."""

    def __init__(self, run: ledger.Run, by_segment: bool = False, only: set[int] | None = None):
        self.pass_values: dict[tuple, list[int]] = defaultdict(list)  # (kind, category, name, depth)
        self.span_totals: dict[tuple, int] = defaultdict(int)  # (kind, category)
        self.frame_values: dict[tuple, list[int]] = defaultdict(list)  # (kind, name)
        self.mem_values: dict[tuple, list[int]] = defaultdict(list)  # (kind, "mem", name, depth)
        self.missing_gpu = 0
        for number, rows in run.frames.items():
            if only is not None and number not in only:
                continue
            segment = ledger.frame_segment(rows)
            kind = (segment or None) if by_segment else segment_kind(segment)
            self.missing_gpu += ("frame", "gpu_span") not in rows
            for (category, name), row in rows.items():
                if (category, name) == ledger.SHOWN and row.thousandths <= 0:
                    continue  # no time a screen took (§ 4.8)
                if category == "frame":
                    self.frame_values[(kind, name)].append(row.thousandths)
                elif category == "mem":
                    self.mem_values[(kind, category, name, row.depth)].append(row.thousandths)
                elif category in SPAN and ("frame", SPAN[category]) in rows:
                    self.pass_values[(kind, category, name, row.depth)].append(row.thousandths)
            for category, span_name in SPAN.items():
                span = rows.get(("frame", span_name))
                if span is None:
                    continue
                self.span_totals[(kind, category)] += span.thousandths
                self.pass_values[(kind, category, REMAINDER[category], 0)].append(
                    span.thousandths - _top_level_sum(rows, category))
        # Each pass's total time over the run, in thousandths: the ranking's key.
        self.pass_totals = {key: sum(values) for key, values in self.pass_values.items()}
        # Plain dicts from here: costs() shares one Costs among its callers,
        # and a defaultdict would gain an empty list on a missing key.
        self.pass_values, self.span_totals = dict(self.pass_values), dict(self.span_totals)
        self.frame_values, self.mem_values = dict(self.frame_values), dict(self.mem_values)

    def passes(self) -> list[dict]:
        """Ranked by the time the run spent on each pass, so a pass in every
        frame outranks a dearer one that ran once (Vestige's review)."""
        entries = []
        for (kind, category, name, depth), values in self.pass_values.items():
            span_total = self.span_totals[(kind, category)]
            median, p99 = stats.percentiles(values, 50, 99)
            total = self.pass_totals[(kind, category, name, depth)]
            # + 0.0: a remainder just under zero rounds to -0.0, which is 0.0 here.
            share = round(total / span_total, 4) + 0.0 if span_total > 0 else None
            entries.append({
                "category": category, "name": name, "segment_kind": kind, "depth": depth,
                "median_ms": ms(median), "p99_ms": ms(p99), "share": share,
                "frames": len(values),
            })
        entries.sort(key=lambda e: (kind_order(e["segment_kind"]), e["category"], -self.total(e),
                                    -e["median_ms"], e["name"], e["depth"]))
        return entries

    def total(self, entry: dict) -> int:
        """A pass entry's total time over the run, in thousandths."""
        return self.pass_totals[(entry["segment_kind"], entry["category"], entry["name"], entry["depth"])]

    def frame_times(self) -> list[dict]:
        entries = []
        for (kind, name), values in self.frame_values.items():
            median, p99 = stats.percentiles(values, 50, 99)
            entries.append({"name": name, "segment_kind": kind, "median_ms": ms(median),
                            "p99_ms": ms(p99), "frames": len(values)})
        order = {name: i for i, name in enumerate(FRAME_ORDER)}
        entries.sort(key=lambda e: (kind_order(e["segment_kind"]),
                                    order.get(e["name"], len(order)), e["name"]))
        return entries


def _pacing(run: ledger.Run) -> list[dict]:
    """The frame-to-frame change in frame/wall per segment kind (S14)."""
    changes: dict[str | None, list[int]] = defaultdict(list)
    for number, rows in run.frames.items():
        before = run.frames.get(run.before(number))
        if _is_pacing_pair(before, rows):
            change = abs(rows[("frame", "wall")].thousandths - before[("frame", "wall")].thousandths)
            changes[segment_kind(ledger.frame_segment(rows))].append(change)
    return _pacing_entries(changes)


def _pacing_entries(changes: dict[str | None, list[int]]) -> list[dict]:
    """`pacing` or `shown_pacing`: each kind's changes as a median and a 99th percentile."""
    entries = []
    for kind in sorted(changes, key=kind_order):
        median, p99 = stats.percentiles(changes[kind], 50, 99)
        entries.append({"segment_kind": kind, "median_ms": ms(median), "p99_ms": ms(p99),
                        "pairs": len(changes[kind])})
    return entries


def _shown_pacing(run: ledger.Run) -> list[dict]:
    """§ 4.8's shown_pacing: the change in frame/shown_interval from the
    nearest earlier frame with one, across frames carrying
    event/not_displayed alone, in one segment, neither frame carrying
    event/cut. A frame with neither row, or a missing frame number,
    breaks the pair: nothing says how long the screen held it."""
    changes: dict[str | None, list[int]] = defaultdict(list)
    for number, rows in run.frames.items():
        interval = ledger.positive_interval(rows)
        if interval is None:
            continue
        before = run.before(number)
        while before in run.frames and ledger.SHOWN not in run.frames[before] \
                and ledger.NOT_DISPLAYED in run.frames[before]:
            before = run.before(before)
        earlier = run.frames.get(before)
        earlier_interval = None if earlier is None else ledger.positive_interval(earlier)
        if (earlier_interval is not None and ledger.frame_segment(earlier) == ledger.frame_segment(rows)
                and all(("event", "cut") not in r for r in (earlier, rows))):
            changes[segment_kind(ledger.frame_segment(rows))].append(abs(interval - earlier_interval))
    return _pacing_entries(changes)


def _lows(costs: Costs, name: str) -> list[dict]:
    """§ 4.8's lows over frame/wall, or its shown_lows over
    frame/shown_interval: frame rates of each kind's slowest times, over
    the times its frame_times entry counts, which holds no interval of
    zero or less. A mean is of the times, made a rate after it is taken."""
    entries = []
    for (kind, frame_name), times in costs.frame_values.items():
        if frame_name != name:
            continue
        ordered = sorted(times)
        p99, p999 = stats.nearest_rank(ordered, 99, 100), stats.nearest_rank(ordered, 999, 1000)
        # The slowest ceil(n / 100) and ceil(n / 1000) times, in integers; each at least 1.
        count_1pct, count_0_1pct = -(-len(ordered) // 100), -(-len(ordered) // 1000)
        total_1pct, total_0_1pct = sum(ordered[-count_1pct:]), sum(ordered[-count_0_1pct:])
        entries.append({
            "segment_kind": kind, "frames": len(ordered),
            "p99_fps": _rate(p99, 1), "p99_ms": ms(p99),
            "p999_fps": _rate(p999, 1), "p999_ms": ms(p999),
            "slowest_1pct_mean_fps": _rate(total_1pct, count_1pct),
            "slowest_1pct_mean_ms": _mean_ms(total_1pct, count_1pct), "slowest_1pct_frames": count_1pct,
            "slowest_0_1pct_mean_fps": _rate(total_0_1pct, count_0_1pct),
            "slowest_0_1pct_mean_ms": _mean_ms(total_0_1pct, count_0_1pct),
            "slowest_0_1pct_frames": count_0_1pct,
        })
    entries.sort(key=lambda e: kind_order(e["segment_kind"]))
    return entries


def _rate(total_thousandths: int, frames: int) -> float:
    """Frames a second at the mean wall of `frames` walls totalling
    `total_thousandths`, to three places; a percentile's wall is a mean of
    one. A wall is above zero (§ 4.4)."""
    return float((Decimal(1_000_000 * frames) / total_thousandths).quantize(THOUSANDTH, ROUND_HALF_UP))


def _mean_ms(total: int, count: int) -> float:
    """The mean of `count` walls totalling `total` thousandths, in ms to three places."""
    return float((Decimal(total) / (1000 * count)).quantize(THOUSANDTH, ROUND_HALF_UP))


def _too_few_for_low(lows: list[dict], which: str = "") -> list[ledger.Notice]:
    """§ 4.9's too_few_for_low, once per kind with fewer than LOW_FRAMES
    frames in `lows`; `which` opens the message, naming shown lows, so
    the lows' own message stays as it was before FLED-0132."""
    return [ledger.Notice("too_few_for_low",
                          f"{which}{_kind_frames(e['segment_kind'], e['frames'])}, fewer than {LOW_FRAMES}, "
                          "so both 0.1% lows are the slowest frame's time; the 1% mean rests on "
                          f"{counted(e['slowest_1pct_frames'], 'frame')} and the 0.1% mean on "
                          f"{counted(e['slowest_0_1pct_frames'], 'frame')}")
            for e in lows if e["frames"] < LOW_FRAMES]


def _kind_frames(kind: str | None, n: int) -> str:
    """`999 frames in view segments`, or `50 frames have no segment`."""
    return f"{_frames_have(n)} no segment" if kind is None else f"{counted(n, 'frame')} in {kind} segments"


def _is_pacing_pair(before: dict | None, rows: dict) -> bool:
    """Whether a frame and the one before it, past any generated frame left
    out, are a pacing pair:
    both have a wall, share one segment, and neither carries event/cut.
    A change across a hole, a segment change or a load is not judder."""
    return (before is not None and ledger.frame_segment(before) == ledger.frame_segment(rows)
            and all(("frame", "wall") in r and ("event", "cut") not in r for r in (before, rows)))


def _bound_by(run: ledger.Run) -> dict:
    """Over frames with both spans: GPU-bound when gpu_span > cpu_span,
    otherwise CPU-bound. Without pipelining the two never overlap, so a
    share would mislead (INV-10), and so would one under an unknown
    pipelined (§ 4.18.1)."""
    if "pipelined" in run.unknown or not run.header.get("pipelined"):
        return {"cpu": None, "gpu": None, "applies": False}
    both = [(rows[("frame", "cpu_span")].thousandths, rows[("frame", "gpu_span")].thousandths)
            for rows in run.frames.values()
            if ("frame", "cpu_span") in rows and ("frame", "gpu_span") in rows]
    if not both:
        return {"cpu": None, "gpu": None, "applies": True}
    gpu = sum(g > c for c, g in both)
    return {"cpu": round((len(both) - gpu) / len(both), 4), "gpu": round(gpu / len(both), 4),
            "applies": True}


def _worst_frames(run: ledger.Run) -> list[dict]:
    timed = [(rows[("frame", "wall")].thousandths, frame, rows)
             for frame, rows in run.frames.items() if ("frame", "wall") in rows]
    timed.sort(key=lambda t: (-t[0], t[1]))
    return [{"frame": frame, "segment": ledger.frame_segment(rows), "wall_ms": ms(wall),
             "top_pass": run_top_pass(run, rows)}
            for wall, frame, rows in timed[:WORST_FRAMES]]


def run_top_pass(run: ledger.Run, rows: dict) -> str | None:
    """top_pass of one of the run's frames; None for an imported run, whose
    remainder would be the whole span, which names no pass (§ 4.18)."""
    return None if imported(run) else top_pass(rows)


def top_pass(rows: dict) -> str | None:
    """The frame's largest depth-0 cpu or gpu cost, remainders included, so
    a frame lost to unattributed time does not blame a named pass."""
    costs = [(row.thousandths, f"{category}/{name}") for (category, name), row in rows.items()
             if category in SPAN and row.depth == 0]
    for category, span_name in SPAN.items():
        if ("frame", span_name) in rows:
            remainder = rows[("frame", span_name)].thousandths - _top_level_sum(rows, category)
            costs.append((remainder, f"{category}/{REMAINDER[category]}"))
    if not costs:
        return None
    return min(costs, key=lambda c: (-c[0], c[1]))[1]


def warning_sentences(notices: list[ledger.Notice]) -> list[str]:
    """One sentence per kind of warning, a code and its rule, as `check`
    gives, without the path or line; dropped rows and an unfinished run
    first. The sentence is the kind's first warning's, and its count is
    every warning of the kind, so across compare's runs it may name one
    run and count them all. A code in EACH_SAID gets one per warning."""
    by_kind: dict[tuple[str, str | None], list[ledger.Notice]] = {}
    for notice in sorted(notices, key=lambda n: n.code not in FIRST_WARNINGS):
        by_kind.setdefault((notice.code, notice.rule), []).append(notice)
    sentences = []
    for (code, _), group in by_kind.items():
        if code in EACH_SAID:
            sentences += [f"Warning: {notice.message}." for notice in group]
            continue
        sentences.append(f"Warning: {group[0].message}{ledger.more_like_it(sum(n.count for n in group))}.")
    return sentences


def _headline(run: ledger.Run, result: dict, costs: Costs) -> list[str]:
    kinds = sorted({segment_kind(ledger.frame_segment(rows)) for rows in run.frames.values()}, key=kind_order)
    named = [k for k in kinds if k is not None]
    where = ("in no segments" if not kinds else
             "none of them in a segment" if not named else
             f"in {kinds_phrase(named)}" if len(named) == len(kinds) else
             f"some in no segment and the rest in {kinds_phrase(named)}")
    held = counted(len(run.frames), "frame")
    opening = "The figures below are over the other" if run.warmup else "The run has"
    sentences = [f"{opening} {held}, {where}."]
    if imported(run):
        sentences.append("The run was imported from PresentMon, so it has no passes; its CPU and GPU spans "
                         "are PresentMon's MsCPUBusy and MsGPUBusy, not the engine's own timings.")
    for kind in kinds:
        top = [e for e in result["passes"] if e["segment_kind"] == kind and e["depth"] == 0]
        if not top:
            continue
        # The ranking is per category; across CPU and GPU, total time decides.
        best = min(top, key=lambda e: (-costs.total(e), -e["median_ms"], e["category"], e["name"]))
        share = "" if best["share"] is None else \
            f", {best['share'] * 100:.1f}% of {best['category'].upper()} time"
        sentences.append(f"In {kinds_phrase([kind])} the costliest pass is "
                         f"{best['category']}/{best['name']}: median {best['median_ms']:.3f} ms{share}.")
    bound = result["bound_by"]
    if "pipelined" in run.unknown:
        sentences.append("The header does not know whether the run overlaps CPU and GPU work "
                         "(pipelined is unknown), so the CPU-bound and GPU-bound share does not apply.")
    elif not bound["applies"]:
        sentences.append("The run does not overlap CPU and GPU work (pipelined is false), so the "
                         "CPU-bound and GPU-bound share does not apply.")
    elif bound["gpu"] is None:
        sentences.append("No frame has both a CPU and a GPU span, so no CPU-bound or GPU-bound "
                         "share can be given.")
    else:
        sentences.append(f"{bound['gpu'] * 100:.1f}% of frames were GPU-bound and "
                         f"{bound['cpu'] * 100:.1f}% CPU-bound.")
    return sentences


def _top_level_sum(rows: dict, category: str) -> int:
    return sum(row.thousandths for (cat, _), row in rows.items() if cat == category and row.depth == 0)


def segment_kind(segment: str) -> str | None:
    """`view` for `view:3`; None for a frame with no segment."""
    return segment.partition(":")[0] or None


def kind_order(kind: str | None) -> tuple:
    """A sort key putting frames with no segment first, then kinds by name."""
    return (kind is not None, kind or "")


def kind_name(kind: str | None) -> str:
    """A kind as a label or in a list of kinds; for prose saying where
    frames are, use kinds_phrase."""
    return kind or "unsegmented"


def kinds_phrase(kinds: list[str | None]) -> str:
    """Where frames of `kinds` are, to follow "in": `view, menu segments`,
    `frames with no segment`, or both, as `frames with no segment and in
    view segments`: no segment first, named kinds in the order given. `kinds` is
    never empty; JSON keeps None (FLED-0083). render._frames_in says the
    same for one kind, and a test holds the two alike."""
    named = [k for k in kinds if k is not None]
    parts = ["frames with no segment"] if None in kinds else []
    if named:
        parts.append(f"{', '.join(named)} segments")
    return " and in ".join(parts)


def ms(thousandths: int) -> float:
    return thousandths / 1000


def counted(n: int, noun: str) -> str:
    return f"{n} {noun}" if n == 1 else f"{n} {noun}s"


def num(value: Decimal) -> str:
    """In plain digits, but for a size no reader counts: 1E-999999."""
    if value and abs(value.adjusted()) > 20:  # normalize() overflows on some of these
        return str(value)
    return format(value.normalize(), "f")


def _frames_have(n: int) -> str:
    return "1 frame has" if n == 1 else f"{n} frames have"
