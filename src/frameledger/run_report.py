"""One run: cost ranking, bound-by share, worst frames and pacing (S2,
S3, S13, S14), and the floor check (S8).

Builds the `report` and `floor` commands' opening sentences, warnings and
results, in the shape of docs/specs/FLED-0001-run-file-format.md § 4.7
and § 4.8. Nothing here names the file or a line number: INV-3 and INV-4
need the same rows to give byte-identical JSON whatever the path, line
endings or row order. So warnings name the frame instead.
"""

from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from collections import defaultdict
from decimal import ROUND_CEILING, Decimal
from typing import NamedTuple

import ledger
import stats
import trust

WORST_FRAMES = 10
SPAN = {"cpu": "cpu_span", "gpu": "gpu_span"}  # the span each category's passes are shares of
REMAINDER = {"cpu": "cpu_remainder", "gpu": "gpu_remainder"}
FRAME_ORDER = ["cpu_span", "gpu_span", "wall", "fence_wait", "present_wait"]
# § 4.8: dropped rows and an unfinished run open the sentences, before other warnings.
FIRST_WARNINGS = ("rows_dropped", "unfinished")
# Warnings that tell the reader to act on the run each names, so every one
# has its sentence and none is counted as "more like it" (DOOM Ants).
EACH_SAID = ("outlier_run", "noisy_run")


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
        "bound_by": _bound_by(run),
        "worst_frames": _worst_frames(run),
        "missing_gpu_frames": costs.missing_gpu,
        "static": run.static,
    }
    notices = run.notices + trust.warnings(run, walled_frames(run))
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


SECOND = 1_000_000  # microseconds; a ms row's thousandths are microseconds
HOUR = 3600 * SECOND
# Only the window check steps through every second after the warm-up, so
# past this a broken file's huge walls would keep it busy for hours. No real
# capture is that long (FLED-0088, INV-134).
LONGEST_WINDOWED_HOURS = 24


def seconds(microseconds: int) -> str:
    """Microseconds as seconds, in full: 2500000 is "2.5". Never rounded
    or in exponent form, however long a warm-up is (FLED-0024)."""
    whole, part = divmod(microseconds, SECOND)
    return f"{whole}.{part:06d}".rstrip("0").rstrip(".")


# The warnings incomplete() says itself, as a reason, so a caller that
# gives its reasons leaves these out: the first two always, and the
# stop's two when it passes a stop. floor's timeline always has its stop.
INCOMPLETE_CODES = ("rows_dropped", "unfinished")
STOP_CODES = ("wall_missing", "frame_missing")
FLOOR_REASONS = INCOMPLETE_CODES + STOP_CODES


def floor(run: ledger.Run, fps: Decimal, warmup_us: int, budget: int, windows: bool = True,
          frames: bool = True, allowed: int = 0) -> dict:
    """{"verdict", "summary", "warnings", "result"} for S8's two checks,
    each judged apart; `budget` is in microseconds. With the window check
    off, `fps` only names the floor, so it need not give a frame time in
    range (cli.py checks that).

    Dropped rows, an unfinished run or a hole in the timeline make the
    window check inconclusive (INV-7): a missing frame moves every later
    frame into the wrong window. So does a run longer than LONGEST_WINDOWED_HOURS
    after the warm-up (INV-134). A frame over the budget still fails,
    since its own wall row is real and missing rows only shorten the
    timeline, so a frame placed after the warm-up truly ended after it
    (the three engines' review)."""
    check = frame_check(run, warmup_us, budget, allowed)  # refuses a file that breaks the format
    timed, cuts, _stop, end = timeline(run)
    judged, reasons = check.judged, check.reasons
    too_long = windows and end - warmup_us > LONGEST_WINDOWED_HOURS * HOUR  # never with --no-windows
    stepped = windows and not too_long
    full, skipped = (_windows([t.end for t in timed], [t.wall for t in timed], cuts, warmup_us, end)
                     if stepped else ([], 0))
    limit = frame_time_us(fps) if stepped else None
    slow = check.slow if frames else []
    dropped = run.close["rows_dropped"] if run.close else None
    failed = [w for w in full if not _window_passes(w, limit)]

    window_state = (None if not windows else "inconclusive" if reasons or not full
                    else "fail" if failed else "pass")
    frame_state = check.state if frames else None
    states = {window_state, frame_state}
    warmup = f"{seconds(warmup_us)} s warm-up"
    no_window = f"no full one-second window follows the {warmup}"
    if too_long:  # said in the verdict's reasons, or as a sentence of its own, as no full window is
        no_window = (f"the run goes on for {seconds(end - warmup_us)} s (about "
                     f"{round((end - warmup_us) / HOUR)} h) after the {warmup}, more than the "
                     f"{LONGEST_WINDOWED_HOURS} h the window check judges at most")
    no_frame = f"no frame ends after the {warmup}"
    # The checks whose inconclusive reason the opening sentence gives, so
    # the summary below does not say it again: "windows", "frames".
    said = set()
    if "fail" in states:
        verdict = "fail"
        failures = []
        if window_state == "fail":
            failures.append(f"{counted(len(failed), 'one-second window')} fell below {_num(fps)} FPS")
        if frame_state == "fail":
            failures.append(f"{counted(len(slow), 'frame')} took longer than {_ms(budget):.3f} ms "
                            f"({allowed} allowed)")
        opening = f"The run fails the {_num(fps)} FPS floor: {' and '.join(failures)}."
    elif "inconclusive" in states:
        verdict = "inconclusive"
        whys = []
        if reasons:
            whys.append("the run is incomplete, so it cannot pass")
        else:
            if window_state == "inconclusive":
                whys.append(f"{no_window}, so the window check could not run")
                said.add("windows")
            if frame_state == "inconclusive":
                whys.append(f"{no_frame}, so the single-frame check could not run")
                said.add("frames")
        opening = f"The floor check is inconclusive: {' and '.join(whys)}."
    else:
        verdict = "pass"
        opening = f"The run passes the {_num(fps)} FPS floor."

    notices = judged_notices(run, judged)
    shown = [n for n in notices if n.code not in FLOOR_REASONS]
    summary = reasons + warning_sentences(shown) + [opening]
    if not windows:
        summary.append("The window check is off (--no-windows).")
    elif full:
        slowest = min(full, key=lambda w: (-_window_mean(w), w.start))
        held = (f"had {slowest.frames} frames averaging {_window_mean(slowest):.3f} ms" if slowest.frames
                else "had no frame end in it")
        summary.append(f"Windows: {len(full) - len(failed)} of {len(full)} one-second windows after "
                       f"the {warmup} held {_num(fps)} FPS; the slowest, at {slowest.start / SECOND:.3f} s, "
                       f"{held}.")
        if reasons and failed:
            summary.append(f"With frames missing, the {counted(len(failed), 'window')} below "
                           f"{_num(fps)} FPS may be an artefact, so the window check is inconclusive.")
    elif "windows" not in said:
        summary.append(f"{no_window[0].upper()}{no_window[1:]}.")
    if skipped:
        summary.append(f"{counted(skipped, 'window')} shorter than one second, cut short by an "
                       f"event/cut or the end of the run, {'was' if skipped == 1 else 'were'} skipped.")
    if not frames:
        summary.append("The single-frame check is off (--no-frames).")
    elif slow:
        longest = min(slow, key=lambda t: (-t.wall, t.frame))
        summary.append(f"Frames: {len(slow)} of {len(judged)} after the warm-up took longer than "
                       f"the {_ms(budget):.3f} ms budget; the longest was frame {longest.frame}, "
                       f"{_ms(longest.wall):.3f} ms.")
    elif judged:
        summary.append(f"Frames: none of the {len(judged)} after the warm-up took longer than the "
                       f"{_ms(budget):.3f} ms budget.")
    elif "frames" not in said:
        summary.append(f"{no_frame[0].upper()}{no_frame[1:]}.")

    result = {
        # `fps` is the older name of `frames`, kept for whoever reads it (FLED-0041 § 4.5).
        "windows": [{"start_s": w.start / SECOND, "frames": w.frames, "fps": w.frames,
                     "mean_ms": round(_window_mean(w), 3) if w.frames else None,
                     "pass": _window_passes(w, limit)} for w in full],
        "windows_skipped": skipped,
        "slow_frames": [slow_frame(t) for t in slow],
        "frames_over_budget": len(slow),
        "allowed": allowed,
        "rows_dropped": dropped,
        "finished": run.close is not None,
    }
    return {"verdict": verdict, "summary": summary,
            "warnings": warning_entries(notices), "result": result}


class FrameCheck(NamedTuple):
    """§ 4.7's single-frame check on one run, which `floor` and `survey`
    both give, so the two cannot disagree on one file (INV-69)."""
    state: str  # "pass", "fail" or "inconclusive"
    judged: list[Timed]  # timeline() entries ending at or after the warm-up
    slow: list[Timed]  # the judged entries over the budget
    reasons: list[str]  # why the run is incomplete, as sentences


def frame_check(run: ledger.Run, warmup_us: int, budget: int, allowed: int) -> FrameCheck:
    """More judged frames over `budget` microseconds than `allowed` fail
    the run, whatever else is wrong with it: each such frame's own wall is
    real. Otherwise dropped rows, no close line, a stop in the timeline or
    no frame after the warm-up make it inconclusive."""
    refuse_breaches(run)
    timed, _cuts, stop, _end = timeline(run)
    judged = [t for t in timed if t.end >= warmup_us]
    slow = [t for t in judged if t.wall > budget]
    reasons = [f"{reason[0].upper()}{reason[1:]}." for reason in incomplete(run, stop)]
    state = "fail" if len(slow) > allowed else "inconclusive" if reasons or not judged else "pass"
    return FrameCheck(state, judged, slow, reasons)


def incomplete(run: ledger.Run, stop: ledger.Stop | None = None) -> list[str]:
    """Why a run's frames cannot all be trusted, as clauses for a sentence
    to join: no close line, dropped rows, and a stop in its timeline.
    floor, budget and bisect all say it in these words; compare names
    the run in its own sentences. INCOMPLETE_CODES and STOP_CODES are
    the warnings these clauses repeat."""
    reasons = []
    if run.close is None:
        reasons.append("the file has no close line, so the run did not finish")
    elif run.close["rows_dropped"]:
        reasons.append(f"the writer dropped {counted(run.close['rows_dropped'], 'row')}, so the file does not "
                       "hold the whole run")
    if stop:
        reasons.append(f"{stop}, so the frames after it cannot be placed in time")
    return reasons


def judged_notices(run: ledger.Run, judged: list[Timed]) -> list[ledger.Notice]:
    """The file's notices and § 4.9's warnings over the judged frames."""
    return run.notices + trust.warnings(run, len(judged), {t.frame for t in judged})


def slow_frame(entry: Timed) -> dict:
    """One timeline() entry as § 4.8's worst_frames shape."""
    frame, rows, _end, wall = entry
    return {"frame": frame, "segment": ledger.frame_segment(rows), "wall_ms": _ms(wall),
            "top_pass": _top_pass(rows)}


def frame_time_us(fps: Decimal) -> int:
    """1000/N ms in whole microseconds, rounded up: 16_667 at 60, 6_945 at
    144, 16_684 at 59.94. The window check's limit and the default budget
    (§ 4.7). Up, because a display locked to N records walls either side
    of 1000/N; rounded to the nearest, 144 Hz's 6.944 would fail them."""
    return int((SECOND / fps).to_integral_value(ROUND_CEILING))


class Timed(NamedTuple):
    """One frame on the timeline, as `timeline` builds it."""
    frame: int  # its number
    rows: dict  # its rows, as in ledger.Run.frames
    end: int  # microseconds from the run's start to the frame's end
    wall: int  # its frame/wall, in microseconds


class Window(NamedTuple):
    """One full one-second window, as `_windows` builds it."""
    start: int  # microseconds into the run
    frames: int  # frames ending in it
    wall_us: int  # their frame/walls' sum


def _window_passes(window: Window, limit_us: int) -> bool:
    """A window holds the rate when the mean frame/wall of the frames
    ending in it is at most `limit_us`, from frame_time_us (§ 4.7). Not a
    count of them: a steady 16.667 ms run holds 60 FPS, though some
    windows end only 59 frames. A window no frame ends in fails."""
    return window.frames > 0 and window.wall_us <= window.frames * limit_us


def _window_mean(window: Window) -> float:
    """The mean frame/wall of the frames ending in a window, in ms;
    infinite when none does, so it sorts as the slowest."""
    return _ms(window.wall_us) / window.frames if window.frames else math.inf


def timeline(run: ledger.Run) -> tuple[list[Timed], list[tuple[int, int]], ledger.Stop | None, int]:
    """Each frame with a wall, as a Timed in frame order,
    its end summed from the first frame in integer microseconds; the
    (start, end) of every frame carrying event/cut; what stops the timeline early, a
    missing frame number or a frame other than the last with no wall, or
    None; and the time it stops. Past a stop the ends are too early by the
    missing time: they still place a frame after the warm-up, never
    before. Generated frames left out are no hole, and those before the
    first frame kept start the timeline late (§ 4.20)."""
    order = sorted(run.frames)
    timed, cuts, now = [], [], run.start_us
    stop, stopped_at = run.start_unknown, run.start_us if run.start_unknown else None
    for previous, frame in zip([None, *order], order, strict=False):  # (None, first), (first, second), ...
        rows = run.frames[frame]
        if stop is None and previous is not None and frame != run.after(previous):
            stop, stopped_at = ledger.Stop(run.after(previous), ledger.MISSING), now
        wall = rows.get(("frame", "wall"))
        if wall is None:
            if stop is None and frame != order[-1]:
                stop, stopped_at = ledger.Stop(frame, ledger.NO_WALL), now
            continue
        if ("event", "cut") in rows:
            cuts.append((now, now + wall.thousandths))
        now += wall.thousandths
        timed.append(Timed(frame, rows, now, wall.thousandths))
    return timed, cuts, stop, now if stopped_at is None else stopped_at



def _windows(ends: list[int], walls: list[int], cuts: list[tuple[int, int]], warmup_us: int,
             end: int) -> tuple[list[Window], int]:
    """The full one-second windows, and how many shorter ones were
    skipped. Windows are half-open, so a frame ending on a window's end
    belongs to the next (INV-8). The first starts when the warm-up ends,
    a new one after each full second and at the end of every cut frame
    (INV-18). A cut frame, often a level load, closes the window open when
    it starts, so no window overlaps it, and it is judged by the budget
    alone."""
    cuts = sorted(c for c in cuts if c[1] >= warmup_us)
    cut_ends = {cut_end for _, cut_end in cuts}
    full, skipped, start, i = [], 0, warmup_us, 0
    while start <= end:  # the frame ending at `end` opens a last, short window
        while i < len(cuts) and cuts[i][1] <= start:
            i += 1
        window_end = start + SECOND
        if i < len(cuts) and cuts[i][0] < window_end:
            if cuts[i][0] > start:  # some of the window comes before the cut frame
                skipped += 1
            start = cuts[i][1]
        elif window_end > end:
            skipped += 1
            break
        else:
            # A frame ending exactly at a window opened by a cut is the cut
            # frame itself, so that window takes the frames after it.
            first = (bisect_right if start in cut_ends else bisect_left)(ends, start)
            last = bisect_left(ends, window_end)
            full.append(Window(start, last - first, sum(walls[first:last])))
            start = window_end
    return full, skipped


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
            share = round(total / span_total, 4) if span_total > 0 else None
            entries.append({
                "category": category, "name": name, "segment_kind": kind, "depth": depth,
                "median_ms": _ms(median), "p99_ms": _ms(p99), "share": share,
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
            entries.append({"name": name, "segment_kind": kind, "median_ms": _ms(median),
                            "p99_ms": _ms(p99), "frames": len(values)})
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
    entries = []
    for kind in sorted(changes, key=kind_order):
        median, p99 = stats.percentiles(changes[kind], 50, 99)
        entries.append({"segment_kind": kind, "median_ms": _ms(median), "p99_ms": _ms(p99),
                        "pairs": len(changes[kind])})
    return entries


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
    no_passes = imported(run)  # its remainder would be the whole span, which names no pass
    return [{"frame": frame, "segment": ledger.frame_segment(rows), "wall_ms": _ms(wall),
             "top_pass": None if no_passes else _top_pass(rows)}
            for wall, frame, rows in timed[:WORST_FRAMES]]


def _top_pass(rows: dict) -> str | None:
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
    """One sentence per kind of warning, as `check` gives, without the path
    or line; dropped rows and an unfinished run first. A kind in EACH_SAID
    gets one per warning."""
    by_code: dict[str, list[ledger.Notice]] = {}
    for notice in sorted(notices, key=lambda n: n.code not in FIRST_WARNINGS):
        by_code.setdefault(notice.code, []).append(notice)
    sentences = []
    for code, group in by_code.items():
        if code in EACH_SAID:
            sentences += [f"Warning: {notice.message}." for notice in group]
            continue
        more = f" ({len(group) - 1} more like it)" if len(group) > 1 else ""
        sentences.append(f"Warning: {group[0].message}{more}.")
    return sentences


def _headline(run: ledger.Run, result: dict, costs: Costs) -> list[str]:
    kinds = sorted({segment_kind(ledger.frame_segment(rows)) for rows in run.frames.values()}, key=kind_order)
    named = [k for k in kinds if k is not None]
    where = ("in no segments" if not kinds else
             "none of them in a segment" if not named else
             f"in {kinds_phrase(named)}" if len(named) == len(kinds) else
             f"some in no segment and the rest in {kinds_phrase(named)}")
    sentences = [f"The run has {counted(len(run.frames), 'frame')}, {where}."]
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


def _ms(thousandths: int) -> float:
    return thousandths / 1000


def counted(n: int, noun: str) -> str:
    return f"{n} {noun}" if n == 1 else f"{n} {noun}s"


def _num(value: Decimal) -> str:
    return format(value.normalize(), "f")


def _frames_have(n: int) -> str:
    return "1 frame has" if n == 1 else f"{n} frames have"
