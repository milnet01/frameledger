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
from decimal import ROUND_CEILING, Decimal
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

    notices = judged_notices(run, judged)
    shown = [n for n in notices if n.code not in FLOOR_REASONS]
    summary = reasons + run_report.warning_sentences(shown) + [opening]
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
                       f"the {run_report.ms(budget):.3f} ms budget; the longest was frame {longest.frame}, "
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
                     "pass": _window_passes(w, limit)} for w in full],
        "windows_skipped": skipped,
        "slow_frames": [slow_frame(t) for t in slow],
        "frames_over_budget": len(slow),
        "allowed": allowed,
        "rows_dropped": dropped,
        "finished": run.close is not None,
    }
    return {"verdict": verdict, "summary": summary,
            "warnings": run_report.warning_entries(notices), "result": result}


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


def frame_check(run: ledger.Run, warmup_us: int, budget: int, allowed: int) -> FrameCheck:
    """More judged frames over `budget` microseconds than `allowed` fail
    the run, whatever else is wrong with it: each such frame's own wall is
    real. Otherwise dropped rows, no close line, a stop in the timeline or
    no frame after the warm-up make it inconclusive."""
    run_report.refuse_breaches(run)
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
        reasons.append(f"the writer dropped {run_report.counted(run.close['rows_dropped'], 'row')}, so the file "
                       "does not hold the whole run")
    if stop:
        reasons.append(f"{stop}, so the frames after it cannot be placed in time")
    return reasons


def judged_notices(run: ledger.Run, judged: list[Timed]) -> list[ledger.Notice]:
    """The file's notices and § 4.9's warnings over the judged frames."""
    return run.notices + trust.warnings(run, len(judged), {t.frame for t in judged})


def slow_frame(entry: Timed) -> dict:
    """One timeline() entry as § 4.8's worst_frames shape."""
    frame, rows, _end, wall = entry
    return {"frame": frame, "segment": ledger.frame_segment(rows), "wall_ms": run_report.ms(wall),
            "top_pass": run_report.top_pass(rows)}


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
    return run_report.ms(window.wall_us) / window.frames if window.frames else math.inf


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
