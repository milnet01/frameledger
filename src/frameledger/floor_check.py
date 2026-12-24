"""The floor check (S8) and the timeline it judges: each frame placed
in time from its wall, the one-second windows after the warm-up, and
the single-frame check `survey` shares, so the two cannot disagree on
one file (INV-69).

Builds the `floor` command's verdict, opening sentences, warnings and
result, in the shape of docs/specs/FLED-0001-run-file-format.md § 4.7
and § 4.8. `budget`, `bisect`, `survey` and the picture report take the
timeline and the incomplete-run reasons from here. Sentences and
warnings are worded by `run_report.py`'s helpers, so `report` and
`floor` say a thing alike. As there, nothing here names the file or a
line number (INV-3, INV-4).
"""

from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from collections.abc import Callable
from decimal import ROUND_CEILING, Decimal
from fractions import Fraction
from typing import NamedTuple

import ledger
import run_report
import trust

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


# The warnings incomplete() always says itself, as a reason, so a caller that
# gives its reasons leaves these out; said_by_reasons adds the stop's own.
INCOMPLETE_CODES = ("rows_dropped", "unfinished")
# --measure's two names (§ 4.7): the CPU loop, or what reached the screen.
WALL_MEASURE, SHOWN_MEASURE = "frame/wall", "frame/shown_interval"
MEASURES = (WALL_MEASURE, SHOWN_MEASURE)
# Why a shown timeline stops, after "frame N" (ledger.Stop); each but the
# last repeats a shown_rows warning, so the stop says it in its place.
NO_SHOWN_ROW = "has neither frame/shown_interval nor event/not_displayed"
NOT_ABOVE_ZERO = "has a frame/shown_interval of zero or less"
NO_FIRST_SHOWN = "has the lowest frame/shown_interval, and no frame below it is the first shown frame"
GENERATED_UNKNOWN = ("has no frame/shown_interval once the event/generated frames before it are added in: "
                     "one of them has no shown interval above zero and is not marked as never shown")
SHOWN_ROWS_STOPS = (NO_SHOWN_ROW, NOT_ABOVE_ZERO, NO_FIRST_SHOWN)


def floor(run: ledger.Run, fps: Decimal, warmup_us: int, budget: int, windows: bool = True,
          frames: bool = True, allowed: int = 0, measure: str = WALL_MEASURE) -> dict:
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
    (the three engines' review).

    `measure` SHOWN_MEASURE judges frame/shown_interval where
    WALL_MEASURE judges frame/wall, on shown_timeline's timeline (FLED-0132)."""
    shown = measure == SHOWN_MEASURE
    if shown:
        run_report.refuse_breaches(run)
        unjudged = _unshowable(run)
        if unjudged:
            return _unjudged(run, unjudged, allowed)
    built = shown_timeline(run, run.header["refresh_hz"]) if shown else timeline(run)
    check = frame_check(run, warmup_us, budget, allowed, built)  # refuses a file that breaks the format
    timed, cuts, stop, end = built
    judged, reasons = check.judged, check.reasons
    too_long = windows and end - warmup_us > LONGEST_WINDOWED_HOURS * HOUR  # never with --no-windows
    stepped = windows and not too_long
    full, skipped = _windows(timed, cuts, warmup_us, end) if stepped else ([], 0)
    limit = frame_time_us(fps) if stepped else None
    slow = check.slow if frames else []
    share = _share_of_time(slow, judged) if frames else None
    dropped = run.close["rows_dropped"] if run.close else None
    failed = [w for w in full if not _window_passes(w, limit)]

    window_state = (None if not windows else "inconclusive" if reasons or not full
                    else "fail" if failed else "pass")
    frame_state = check.state if frames else None
    warmup = f"{seconds(warmup_us)} s warm-up"
    no_window = f"no full one-second window follows the {warmup}"
    if too_long:  # said in the verdict's reasons, or as a sentence of its own, as no full window is
        no_window = (f"the run goes on for {seconds(end - warmup_us)} s (about "
                     f"{round((end - warmup_us) / HOUR)} h) after the {warmup}, more than the "
                     f"{LONGEST_WINDOWED_HOURS} h the window check judges at most")
    no_frame = f"no frame ends after the {warmup}"
    window_check = CheckState(
        window_state, f"{run_report.counted(len(failed), 'one-second window')} fell below {run_report.num(fps)} FPS",
        no_window)
    single_frame_check = CheckState(
        frame_state, f"{run_report.counted(len(slow), 'frame')} took longer than {run_report.ms(budget):.3f} ms "
        f"({allowed} allowed)", no_frame)
    verdict, opening, said = _verdict(fps, bool(reasons), window_check, single_frame_check)

    notices = judged_notices(run, judged) + (trust.shown_wall_mismatch(run) if shown else [])
    said_here = [n for n in notices if not check.said_by_reasons(n)]
    summary = reasons + run_report.warning_sentences(said_here) + [opening]
    if shown:
        summary.append(f"Judged on frame/shown_interval, each interval rounded to whole refreshes at "
                       f"{run.header['refresh_hz']} Hz.")
    if not windows:
        summary.append("The window check is off (--no-windows).")
    elif full:
        slowest = min(full, key=lambda w: (-_window_mean(w), w.start))
        held = (f"had {slowest.frames} frames averaging {_window_mean(slowest):.3f} ms" if slowest.frames
                else "had no frame end in it")
        summary.append(f"Windows: {len(full) - len(failed)} of {len(full)} one-second windows after "
                       f"the {warmup} held {run_report.num(fps)} FPS; the slowest, at {slowest.start / SECOND:.3f} s, "
                       f"{held}.")
        if reasons and failed:
            summary.append(f"With frames missing, the {run_report.counted(len(failed), 'window')} below "
                           f"{run_report.num(fps)} FPS may be an artefact, so the window check is inconclusive.")
    elif "windows" not in said:
        summary.append(f"{no_window[0].upper()}{no_window[1:]}.")
    if skipped:
        summary.append(f"{run_report.counted(skipped, 'window')} shorter than one second, cut short by an "
                       f"event/cut or the end of the run, {'was' if skipped == 1 else 'were'} skipped.")
    if not frames:
        summary.append("The single-frame check is off (--no-frames).")
    elif slow:
        longest = min(slow, key=lambda t: (-t.wall, t.frame))
        summary.append(f"Frames: {len(slow)} of {len(judged)} after the warm-up took longer than "
                       f"the {run_report.ms(budget):.3f} ms budget, filling {_percent(share)} of the judged "
                       f"frames' time; the longest was frame {longest.frame}, "
                       f"{run_report.ms(longest.wall):.3f} ms.")
    elif judged:
        summary.append(f"Frames: none of the {len(judged)} after the warm-up took longer than the "
                       f"{run_report.ms(budget):.3f} ms budget.")
    elif "frames" not in said:
        summary.append(f"{no_frame[0].upper()}{no_frame[1:]}.")

    result = {
        # `fps` is the older name of `frames`, kept for whoever reads it (FLED-0041 § 4.5).
        "windows": [{"start_s": w.start / SECOND, "frames": w.frames, "fps": w.frames,
                     "mean_ms": round(_window_mean(w), 3) if w.frames else None,
                     "pass": _window_passes(w, limit), "segments": w.segments} for w in full],
        "windows_skipped": skipped,
        "slow_frames": [slow_frame(run, t) for t in slow],
        "frames_over_budget": len(slow),
        "time_over_budget_pct": None if share is None else round(float(share), 2),
        "allowed": allowed,
        "rows_dropped": dropped,
        "finished": run.close is not None,
        "measure": measure,
    }
    return {"verdict": verdict, "summary": summary,
            "warnings": run_report.warning_entries(notices), "result": result}


def _share_of_time(slow: list[Timed], judged: list[Timed]) -> Fraction | None:
    """The percent of the judged frames' time that `slow`, some of them,
    took; None with none judged. It decides no verdict: a count of
    frames hides how long each one lasted (FLED-0057)."""
    # Every judged frame took some time: the reader and shown_timeline refuse one that took none.
    return Fraction(100 * sum(t.wall for t in slow), sum(t.wall for t in judged)) if judged else None


def _percent(share: Fraction) -> str:
    """To two places; a share too near 0 or 100 for them is not said to be either."""
    if share < Fraction(1, 200):
        return "under 0.01%"
    if 100 - Fraction(1, 200) <= share < 100:
        return "over 99.99%"
    return f"{float(share):.2f}%"


def _unshowable(run: ledger.Run) -> str | None:
    """Why `floor --measure frame/shown_interval` cannot judge `run` at
    all, as a clause, or None: no shown data, or no refresh rate to count
    intervals in (§ 4.7)."""
    written = run.frames if run.written_frames is None else run.written_frames
    if not any(ledger.SHOWN in rows for rows in written.values()):
        return "the run has no shown data: no frame has a frame/shown_interval"
    if "refresh_hz" not in run.header:
        return ("the header has no refresh_hz, which --measure frame/shown_interval needs to count "
                "intervals in refreshes")
    if Fraction(SECOND) / Fraction(repr(run.header["refresh_hz"])) >= ledger.VALUE_LIMIT:
        return "the header's refresh_hz is so low that one refresh is longer than any interval a run file can hold"
    return None


def said_by_reasons(stop: ledger.Stop | None):
    """Whether a run's reasons (`incomplete`) say a notice in place of its
    own sentence: an incomplete run's always; frame_missing or wall_missing
    when that is the stop; and on the shown timeline the stop frame's own
    shown_rows warning, not another frame's."""
    def said(notice: ledger.Notice) -> bool:
        if notice.code in INCOMPLETE_CODES:
            return True
        if stop is None:
            return False
        if stop.why == ledger.MISSING:
            return notice.code == "frame_missing"
        if stop.why == ledger.NO_WALL:
            return notice.code == "wall_missing"
        return (stop.why in SHOWN_ROWS_STOPS and notice.code == "shown_rows"
                and notice.message.startswith(f"frame {stop.frame} "))
    return said


def _unjudged(run: ledger.Run, why: str, allowed: int) -> dict:
    """floor's inconclusive result when neither check can run, for `why`:
    the file's warnings and § 4.9's, but too_few_frames, as no frame was
    measured for a reason the summary gives."""
    notices = ([*run.notices, *(n for n in trust.warnings(run, 0, set()) if n.code != "too_few_frames"),
                *trust.shown_wall_mismatch(run)])
    summary = run_report.warning_sentences(notices) + [f"The floor check is inconclusive: {why}."]
    result = {"windows": [], "windows_skipped": 0, "slow_frames": [], "frames_over_budget": 0,
              "time_over_budget_pct": None, "allowed": allowed,
              "rows_dropped": run.close["rows_dropped"] if run.close else None,
              "finished": run.close is not None, "measure": SHOWN_MEASURE}
    return {"verdict": "inconclusive", "summary": summary,
            "warnings": run_report.warning_entries(notices), "result": result}


def in_refreshes(interval_thousandths: int, refresh_hz: float) -> int:
    """An interval as the nearest whole number of refreshes, half up, at
    least one, then that many times 1000/refresh_hz ms in whole
    microseconds, rounded half up once (§ 4.7): so 17.2 ms of a source's
    wake jitter on a frame held one refresh at 60 Hz reads as 16.667, and
    31 refreshes as 516.667. Exact fractions, so no rate rounds a period
    to zero."""
    rate = Fraction(Decimal(repr(refresh_hz)))
    refreshes = max(_half_up(interval_thousandths * rate / SECOND), 1)
    return _half_up(refreshes * SECOND / rate)


def _half_up(value: Fraction) -> int:
    return math.floor(value + Fraction(1, 2))


class CheckState(NamedTuple):
    """One of floor's two checks, as its verdict step sees it."""
    state: str | None  # "pass", "fail", "inconclusive", or None for a check turned off
    failure: str  # the clause that says it failed
    unjudged: str  # the clause that says why it could not run


def _verdict(fps: Decimal, run_incomplete: bool, windows: CheckState,
             frames: CheckState) -> tuple[str, str, frozenset[str]]:
    """floor's verdict and its opening sentence, from its two checks.
    Also which checks' reasons the opening gives, "windows" and
    "frames", so the summary after it does not say them again. An
    incomplete run gives one reason for both, and the summary still says
    each check's own."""
    if "fail" in (windows.state, frames.state):
        failures = [check.failure for check in (windows, frames) if check.state == "fail"]
        return "fail", f"The run fails the {run_report.num(fps)} FPS floor: {' and '.join(failures)}.", frozenset()
    if "inconclusive" in (windows.state, frames.state):
        if run_incomplete:
            return ("inconclusive", "The floor check is inconclusive: the run is incomplete, so it cannot pass.",
                    frozenset())
        unrun = [(name, label, check) for name, label, check in
                 (("windows", "window check", windows), ("frames", "single-frame check", frames))
                 if check.state == "inconclusive"]
        whys = [f"{check.unjudged}, so the {label} could not run" for _name, label, check in unrun]
        return ("inconclusive", f"The floor check is inconclusive: {' and '.join(whys)}.",
                frozenset(name for name, _label, _check in unrun))
    return "pass", f"The run passes the {run_report.num(fps)} FPS floor.", frozenset()


class FrameCheck(NamedTuple):
    """§ 4.7's single-frame check on one run, which `floor` and `survey`
    both give, so the two cannot disagree on one file (INV-69)."""
    state: str  # "pass", "fail" or "inconclusive"
    judged: list[Timed]  # timeline() entries ending at or after the warm-up
    slow: list[Timed]  # the judged entries over the budget
    reasons: list[str]  # why the run is incomplete, as sentences
    said_by_reasons: Callable[[ledger.Notice], bool]  # whether `reasons` say a notice


def frame_check(run: ledger.Run, warmup_us: int, budget: int, allowed: int,
                built: tuple | None = None) -> FrameCheck:
    """More judged frames over `budget` microseconds than `allowed` fail
    the run, whatever else is wrong with it: each such frame's own wall is
    real. Otherwise dropped rows, no close line, a stop in the timeline or
    no frame after the warm-up make it inconclusive. `built` is the
    timeline to judge, timeline(run)'s when None."""
    run_report.refuse_breaches(run)
    timed, _cuts, stop, _end = timeline(run) if built is None else built
    judged = [t for t in timed if t.end >= warmup_us]
    slow = [t for t in judged if t.wall > budget]
    reasons = [f"{reason[0].upper()}{reason[1:]}." for reason in incomplete(run, stop)]
    state = "fail" if len(slow) > allowed else "inconclusive" if reasons or not judged else "pass"
    return FrameCheck(state, judged, slow, reasons, said_by_reasons(stop))


def incomplete(run: ledger.Run, stop: ledger.Stop | None = None) -> list[str]:
    """Why a run's frames cannot all be trusted, as clauses for a sentence
    to join: no close line, dropped rows, and a stop in its timeline.
    floor, budget and bisect all say it in these words; compare names
    the run in its own sentences. said_by_reasons tells which warnings
    these clauses repeat."""
    reasons = []
    if run.close is None:
        reasons.append("the file has no close line, so the run did not finish")
    elif run.close["rows_dropped"]:
        reasons.append(f"the writer dropped {run_report.counted(run.close['rows_dropped'], 'row')}, so the file "
                       "does not hold the whole run")
    if stop:
        reasons.append(f"{stop}, so the frames after it cannot be placed in time")
    return reasons


def judged_notices(run: ledger.Run, judged: list[Timed]) -> list[ledger.Notice]:
    """The file's notices and § 4.9's warnings over the judged frames."""
    return run.notices + trust.warnings(run, len(judged), {t.frame for t in judged})


def slow_frame(run: ledger.Run, entry: Timed) -> dict:
    """One of the run's timeline() entries as § 4.8's worst_frames shape."""
    frame, rows, _end, wall = entry
    return {"frame": frame, "segment": ledger.frame_segment(rows), "wall_ms": run_report.ms(wall),
            "top_pass": run_report.run_top_pass(run, rows)}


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
    end: int  # microseconds from the run's start to the frame's end; on the shown timeline, to reaching the screen
    wall: int  # its frame/wall in microseconds; on the shown timeline, its interval in whole refreshes


class Window(NamedTuple):
    """One full one-second window, as `_windows` builds it."""
    start: int  # microseconds into the run
    frames: int  # frames ending in it
    wall_us: int  # their frame/walls' sum
    segments: list[str]  # their segments, each once, in the order first met; "" for frames with none


def _window_passes(window: Window, limit_us: int) -> bool:
    """A window holds the rate when the mean frame/wall of the frames
    ending in it is at most `limit_us`, from frame_time_us (§ 4.7). Not a
    count of them: a steady 16.667 ms run holds 60 FPS, though some
    windows end only 59 frames. A window no frame ends in fails."""
    return window.frames > 0 and window.wall_us <= window.frames * limit_us


def _window_mean(window: Window) -> float:
    """The mean frame/wall of the frames ending in a window, in ms;
    infinite when none does, so it sorts as the slowest."""
    return run_report.ms(window.wall_us) / window.frames if window.frames else math.inf


def timeline(run: ledger.Run) -> tuple[list[Timed], list[tuple[int, int]], ledger.Stop | None, int]:
    """Each frame with a wall, as a Timed in frame order,
    its end summed from the first frame in integer microseconds; the
    (start, end) of every frame carrying event/cut; what stops the timeline early, a
    missing frame number or a frame other than the last with no wall, or
    None; and the time it stops. Past a stop the ends are too early by the
    missing time: they still place a frame after the warm-up, never
    before. Generated frames left out are no hole, though a number missing
    between the last frame kept and a later one left out is. Those before
    the first frame kept start the timeline late (§ 4.20)."""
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
    if stop is None and order:
        written = run.frames if run.written_frames is None else run.written_frames
        stop, stopped_at = _missing_after(run, order[-1], max(written)), now
    return timed, cuts, stop, now if stopped_at is None else stopped_at


def _missing_after(run: ledger.Run, last: int, end: int) -> ledger.Stop | None:
    """A stop at the first frame number missing between `last`, the last frame
    read, and `end`, a later one left out as generated: the missing frame
    may have been the application's (§ 4.20). Looked for among the frames
    as written, so one left out with the warm-up is no hole."""
    written = run.frames if run.written_frames is None else run.written_frames
    missing = next((frame for frame in range(last + 1, end) if frame not in written), None)
    return None if missing is None else ledger.Stop(missing, ledger.MISSING)


def shown_timeline(run: ledger.Run, refresh_hz: float) -> tuple[list[Timed], list[tuple[int, int]],
                                                                 ledger.Stop | None, int]:
    """timeline()'s four, from frame/shown_interval (§ 4.7, FLED-0132):
    each Timed's `wall` is its interval in whole refreshes (in_refreshes),
    and its end the sum of those from the first shown frame, which ends at
    0. The first shown frame is found among the frames as written, since
    it may be a generated one left out; the generated frames shown between
    it and the first application frame start the timeline late. A frame
    never shown ends nowhere; a cut on it moves to the next shown frame.
    The frames in flight, those after the last with a shown row as written, end
    the timeline, as a last frame does. It stops
    at no first shown frame, a missing frame number, a frame with neither
    row, or an interval of zero or less."""
    frames = run.frames
    written = frames if run.written_frames is None else run.written_frames
    first, last_held = ledger.first_shown(written), ledger.last_shown_row(written)
    if first is None:
        lowest = min(n for n, rows in written.items() if ledger.SHOWN in rows)
        return [], [], ledger.Stop(lowest, NO_FIRST_SHOWN), 0
    timed, cuts, now = [], [], 0
    stop, stopped_at, cut_waiting, previous = None, None, False, first
    for frame in range(first + 1, min(frames)):  # generated, shown before the first application frame
        rows = written.get(frame)
        interval = None if rows is None else rows.get(ledger.SHOWN)
        if rows is not None and ledger.NOT_DISPLAYED in rows:
            continue
        if interval is None or interval.thousandths <= 0:
            why = ledger.MISSING if rows is None else NO_SHOWN_ROW if interval is None else NOT_ABOVE_ZERO
            stop, stopped_at = ledger.Stop(frame, why), now
            break
        now += in_refreshes(interval.thousandths, refresh_hz)
    for frame in sorted(n for n in frames if first < n <= last_held):
        rows = frames[frame]
        if stop is None and frame != run.after(previous):
            stop, stopped_at = ledger.Stop(run.after(previous), ledger.MISSING), now
        previous = frame
        interval = rows.get(ledger.SHOWN)
        if interval is None and ledger.NOT_DISPLAYED in rows:
            cut_waiting = cut_waiting or ("event", "cut") in rows
            continue
        if interval is None or interval.thousandths <= 0:
            if stop is None:
                why = (NOT_ABOVE_ZERO if interval is not None
                       else GENERATED_UNKNOWN if ledger.SHOWN in written[frame] else NO_SHOWN_ROW)
                stop, stopped_at = ledger.Stop(frame, why), now
            continue
        shown = in_refreshes(interval.thousandths, refresh_hz)
        if ("event", "cut") in rows or cut_waiting:
            cuts.append((now, now + shown))
            cut_waiting = False
        now += shown
        timed.append(Timed(frame, rows, now, shown))
    if stop is None:
        stop, stopped_at = _missing_after(run, previous, last_held), now
    return timed, cuts, stop, now if stopped_at is None else stopped_at


def _windows(timed: list[Timed], cuts: list[tuple[int, int]], warmup_us: int,
             end: int) -> tuple[list[Window], int]:
    """The full one-second windows of `timed`, and how many shorter ones were
    skipped. Windows are half-open, so a frame ending on a window's end
    belongs to the next (INV-8). The first starts when the warm-up ends,
    a new one after each full second and at the end of every cut frame
    (INV-18). A cut frame, often a level load, closes the window open when
    it starts, so no window overlaps it, and it is judged by the budget
    alone."""
    cuts = sorted(c for c in cuts if c[1] >= warmup_us)
    cut_ends = {cut_end for _, cut_end in cuts}
    ends = [t.end for t in timed]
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
            held = timed[first:last]
            segments = list(dict.fromkeys(ledger.frame_segment(t.rows) for t in held))
            full.append(Window(start, len(held), sum(t.wall for t in held), segments))
            start = window_end
    return full, skipped
