"""Runs for the noisy-run tests: a calm run's rows and the text of a run.
Used by test_noisy_run and test_no_segment_wording.
"""

import json

from compare_runs import HEADER


CALM = [("view:1", 16.0)] * 1000


def run_text(frames: list[tuple[str, float]], run_id: str, minute: int, generated: frozenset[int] = frozenset()
             ) -> str:
    """A run of one frame per (segment, frame/wall ms) in `frames`; each
    frame number in `generated` is marked event/generated."""
    fields = {**HEADER, "run_id": run_id, "started_utc": f"2026-11-21T12:{minute:02d}:00Z"}
    lines = [f"# frameledger {json.dumps(fields)}", "run_id,segment,frame,category,name,depth,value"]
    for frame, (segment, wall) in enumerate(frames):
        for name, value in (("wall", wall), ("cpu_span", 8.0), ("gpu_span", 12.0)):
            lines.append(f"{run_id},{segment},{frame},frame,{name},0,{value:.3f}")
        if frame in generated:
            lines.append(f"{run_id},{segment},{frame},event,generated,0,1.000")
    lines.append(f'# frameledger-close {{"rows_dropped":0,"frames":{len(frames)}}}')
    return "\n".join(lines) + "\n"
