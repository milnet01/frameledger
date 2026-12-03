"""Runs for compare's named-measure tests: long kind and pass names, a
fixture of rows, and a run with two kinds. Used by test_compare_measure
and test_markdown.
"""

import json

from compare_runs import HEADER, run_text


LONG_KIND = "loading_screen_with_a_long_name1"  # 32 bytes, the most a segment kind may hold


LONG_PASS = "p" * 64  # 64 bytes, the most a name may hold


EXTRA = [f"p{i:02d}" for i in range(1, 12)] + [LONG_PASS]


def rows(wall: float, a: float, c: bool = False) -> dict:
    """One run's frame: gpu/a as given, gpu/b the same in every run, and
    cpu/c only where asked."""
    found = {("frame", "wall"): wall, ("frame", "cpu_span"): 8.0, ("frame", "gpu_span"): 12.0,
             ("gpu", "a"): a, ("gpu", "b"): 3.0}
    return {**found, ("cpu", "c"): 2.0} if c else found


def fixture() -> tuple[list, list]:
    """INV-85's runs: 120 frames each; gpu/a 2 ms slower in every new
    run; frame/wall noisy (both centres 16, spread 2); cpu/c in old-1 only."""
    old = [run_text(rows(wall, 5.0, c=i == 0), run_id=f"old{i}", started_utc=f"2026-11-11T12:{2 * i:02d}:00Z")
           for i, wall in enumerate((15.0, 16.0, 17.0))]
    new = [run_text(rows(wall, 7.0), run_id=f"new{i}", started_utc=f"2026-11-11T12:{2 * i + 1:02d}:00Z")
           for i, wall in enumerate((15.5, 16.5, 16.0))]
    return old, new


def two_kind_run(run_id: str, started: str, offset: float) -> str:
    """120 frames in view:1, then 120 in LONG_KIND:1, each with gpu/b,
    frame/wall and every EXTRA pass; each value moved by `offset`, so
    every run's cells differ."""
    fields = {**HEADER, "run_id": run_id, "started_utc": started}
    lines = [f"# frameledger {json.dumps(fields)}", "run_id,segment,frame,category,name,depth,value"]
    for frame in range(240):
        segment = "view:1" if frame < 120 else f"{LONG_KIND}:1"
        values = {("frame", "wall"): 16.0, ("frame", "cpu_span"): 8.0, ("frame", "gpu_span"): 12.0,
                  ("gpu", "b"): 3.0,
                  **{("gpu", name): 1.0 + i / 10 for i, name in enumerate(EXTRA)}}
        for (category, name), value in values.items():
            if (category, name) == ("frame", "wall") and frame == 239:
                continue
            lines.append(f"{run_id},{segment},{frame},{category},{name},0,{value + offset:.3f}")
    lines.append('# frameledger-close {"rows_dropped":0,"frames":240}')
    return "\n".join(lines) + "\n"
