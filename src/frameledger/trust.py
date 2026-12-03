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
    previous = None
    for frame in sorted(run.frames):
        rows = run.frames[frame]
        if (("event", "cut") in rows and previous is not None
                and (cut_frames is None or frame in cut_frames)
                and ledger.frame_segment(previous) == ledger.frame_segment(rows)):
            warn("cut_in_stretch", f"frame {frame} has an event/cut inside segment "
                 f"'{ledger.frame_segment(rows) or 'none'}', so the frames after it may cost "
                 "more than the segment's own")
        previous = rows
    return found
