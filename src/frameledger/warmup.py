"""--warmup-s for the commands that report or compare a whole run (FLED-0153).

The rules are docs/specs/FLED-0001-run-file-format.md § 4.24. `read`
drops the frames ending before the warm-up does, on floor's timeline, so
every figure worked out from the run follows. floor, budget, survey and
explain never come here: each places the warm-up itself, and floor and
explain still need the frames inside it.
"""

from __future__ import annotations

import dataclasses

import floor_check
import generated
import ledger
import run_report


def read(path: str, all_frames: bool, warmup_us: int = 0) -> ledger.Run:
    """generated.read's run without its warm-up. Raises LedgerError as that
    does, and when no frame ends after the warm-up."""
    return without(generated.read(path, all_frames), warmup_us)


def without(run: ledger.Run, warmup_us: int) -> ledger.Run:
    """`run` without the frames ending before `warmup_us`, or `run` itself
    at 0. A frame with no wall has no known end, so above 0 it is left out
    too, as under `budget`. A run breaking the format is returned as read,
    for the command to refuse with its breach."""
    if not warmup_us or run.breaches:
        return run
    timed, _cuts, stop, stopped_at = floor_check.timeline(run)
    kept = [t for t in timed if t.end >= warmup_us]
    if not kept:
        # A run cut short is told so: "a longer run" would hide a crash.
        why = "; ".join(floor_check.incomplete(run, stop)) or "a longer run or a shorter --warmup-s is the fix"
        raise ledger.LedgerError(f"no frame is known to end after the {floor_check.seconds(warmup_us)} s warm-up, so "
                                 f"there is nothing to judge: {why}", run.path)
    first = kept[0]
    return dataclasses.replace(
        run, frames={t.frame: t.rows for t in kept},
        # A stop after the warm-up leaves no doubt which frames it holds.
        warmup=ledger.Warmup(warmup_us, run.frames, stop if stop is not None and stopped_at < warmup_us else None),
        # The first frame kept still starts when it did, so a graph's times stay
        # the run's, unless the timeline stopped before it.
        start_us=first.end - first.wall,
        start_unknown=stop if stop is not None and stop.frame < first.frame else None,
        written_frames=run.frames if run.written_frames is None else run.written_frames)


def unplaced(run: ledger.Run) -> ledger.Stop | None:
    """Warmup.unsure, or None with no warm-up."""
    return run.warmup.unsure if run.warmup else None


def report_sentences(run: ledger.Run) -> list[str]:
    """What `report` says of the warm-up it left out; nothing without one."""
    if run.warmup is None:
        return []
    total = len(run.warmup.frames)
    left_out = total - len(run.frames)
    said = [f"{left_out} of {run_report.counted(total, 'frame')} {'is' if left_out == 1 else 'are'} left out: "
            f"--warmup-s {floor_check.seconds(run.warmup.us)} leaves out each that ended before then, or has no "
            "frame/wall to say when it ended."]
    stop = unplaced(run)
    if stop:
        clause = str(stop)
        said.append(f"{clause[0].upper()}{clause[1:]}, so the frames after it cannot be placed in time, and some of "
                    "those left out may have ended after the warm-up.")
    return said


def runs_sentence(warmup_us: int) -> str:
    """What a command over many runs says of the warm-up it left out of each."""
    return f"The first {floor_check.seconds(warmup_us)} s of every run are left out, as --warmup-s asks."
