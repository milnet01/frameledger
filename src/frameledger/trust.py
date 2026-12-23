"""Whether one run's numbers can be trusted: S5's warning half.

The rules are docs/specs/FLED-0001-run-file-format.md § 4.9. A warning
never changes a verdict or an exit code; an absent header field gives
none, since absent means unknown. The warnings come back as
ledger.Notice, so `report` and `floor` turn them into sentences as they
do the file's own. `check` never calls this: it judges the file, not
the run. Comparing two runs (the refusal half of S5) is FLED-0008's.
"""

from __future__ import annotations

import ledger
import quoting
import stats

# Matched anywhere in `renderer` or `device`, in any case.
SOFTWARE_RENDERERS = ("llvmpipe", "lavapipe", "softpipe", "swrast", "swiftshader",
                      "software rasterizer", "gdi generic", "microsoft basic render driver")
CPU_LOAD_LIMIT = 0.5  # `load` is a share of the machine, 1 being every logical CPU busy
# Percent, on gpu_busy_pct.start. Not compare.LoadLimits.max_gpu_busy, which reads
# the peak, a run's busiest moment, and so is set higher (§ 4.10).
GPU_BUSY_LIMIT = 10
# Below 100 frames the nearest-rank 99th percentile is the slowest frame,
# so the 1% low is one frame's time.
FEWEST_FRAMES = 100
# § 4.9's shown_wall_mismatch: the two sums may differ by this many walls'
# medians. They differ by the change in queue delay, which can grow by the
# swap chain's depth and more as the queue fills (the three engines).
MISMATCH_WALLS = 6
WALL = ("frame", "wall")


def warnings(run: ledger.Run, measured: int, cut_frames: set[int] | None = None) -> list[ledger.Notice]:
    """The § 4.9 warnings for a run that meets the format, in the spec's
    table order. `measured` is how many frames the command judges; a cut
    counts only on a frame in `cut_frames`, or on any frame when it is
    None."""
    header = run.header
    found = []

    def warn(code: str, message: str) -> None:
        found.append(ledger.Notice(code, message))

    # A field the header lists in `unknown` holds a stand-in, so it is not
    # judged; facts_unknown says which warnings that skips (§ 4.18.1).
    if "build_type" not in run.unknown and header["build_type"].casefold() == "debug":
        warn("debug_build", f"the build type is '{header['build_type']}', so the run timed a "
             "Debug build")
    sanitizers = header.get("sanitizers")
    if sanitizers:  # absent is unknown and [] is none: neither warns
        names = quoting.listed(f"'{quoting.quoted(name)}'" for name in sanitizers)
        warn("sanitizer_build", f"the build has {'sanitizer' if len(sanitizers) == 1 else 'sanitizers'} "
             f"{names}, so the run timed instrumented code")
    for field in ("renderer", "device"):
        if field not in run.unknown and any(name in header[field].casefold() for name in SOFTWARE_RENDERERS):
            warn("software_renderer", f"the {field} is '{quoting.quoted(header[field], quoting.LONG_QUOTE)}', "
                 "which draws in software, "
                 "so the run says nothing about a GPU")
            break
    load = header.get("load", {}).get("start")
    if load is not None and load > CPU_LOAD_LIMIT:
        warn("cpu_load", f"load.start is {load}, above {CPU_LOAD_LIMIT}: the CPU was busy before the "
             "run, so other work may have slowed it")
    busy = header.get("gpu_busy_pct", {}).get("start")
    if busy is not None and busy > GPU_BUSY_LIMIT:
        warn("gpu_load", f"gpu_busy_pct.start is {busy}, above {GPU_BUSY_LIMIT}: the GPU was busy "
             "before the run, so other work may have slowed it")
    if header.get("power") == "battery":
        warn("on_battery", "the power is 'battery', so the machine may have held its speed down")
    if header.get("throttled"):  # absent is unknown, never "not throttled"
        warn("throttled", "throttled is true: the CPU or GPU was slowed for heat or power during the run")
    settled, settling = header.get("settled_frames"), header.get("settling_frames")
    if settled is not None and settling is not None and settled < settling:
        warn("settling_short", f"settled_frames is {settled}, below settling_frames {settling}, so a "
             "segment was timed before it settled")
    if measured < FEWEST_FRAMES:
        warn("too_few_frames", f"only {measured} {'frame is' if measured == 1 else 'frames are'} "
             f"measured, fewer than {FEWEST_FRAMES}, so the 99th percentile is the slowest frame")
    # A cut is judged against the nearest earlier frame present, not frame
    # - 1: dropped rows can take a whole frame from the middle of a segment.
    # The nearest one counts though a warm-up left it out (§ 4.24).
    previous, frames = None, run.warmup.frames if run.warmup else run.frames
    for frame in sorted(frames):
        rows = frames[frame]
        if (("event", "cut") in rows and previous is not None and frame in run.frames
                and (cut_frames is None or frame in cut_frames)
                and ledger.frame_segment(previous) == ledger.frame_segment(rows)):
            warn("cut_in_stretch", f"frame {frame} has an event/cut inside segment "
                 f"'{ledger.frame_segment(rows) or 'none'}', so the frames after it may cost "
                 "more than the segment's own")
        previous = rows
    return found


def shown_wall_mismatch(run: ledger.Run) -> list[ledger.Notice]:
    """§ 4.9's shown_wall_mismatch, once per run, over every frame as
    written, generated included: the walls from the first shown frame to
    the frame before the highest with a frame/shown_interval, against the
    intervals after the first shown frame up to that highest one. Not
    judged without a first shown frame, or where a frame in the range is
    missing or has no wall: other warnings already say so."""
    frames = run.frames if run.written_frames is None else run.written_frames
    first = ledger.first_shown(frames)
    last_interval = max((n for n, rows in frames.items() if ledger.SHOWN in rows), default=None)
    if first is None or last_interval is None:
        return []
    walls = []
    for number in range(first, last_interval):
        rows = frames.get(number)
        if rows is None or WALL not in rows:
            return []
        walls.append(rows[WALL].thousandths)
    wall_sum = sum(walls)
    shown_sum = sum(frames[n][ledger.SHOWN].thousandths for n in range(first + 1, last_interval + 1)
                    if ledger.SHOWN in frames[n])
    median = stats.median(walls)
    if abs(shown_sum - wall_sum) <= MISMATCH_WALLS * median:
        return []
    return [ledger.Notice("shown_wall_mismatch", f"from frame {first} to frame {last_interval} the shown intervals "
                          f"sum to {_ms(shown_sum)} ms and the walls to {_ms(wall_sum)} ms, more than {MISMATCH_WALLS} "
                          f"times the walls' median of {_ms(median)} ms apart, so the shown_clock source may "
                          "be on another clock, or rows were lost")]


def _ms(thousandths: int) -> str:
    return f"{thousandths / 1000:.3f}"
