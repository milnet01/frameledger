"""Run files for the bisect tests: a header, rows, a run's text, and
`run`, which builds one around a gpu measure. Used by test_bisect and
test_markdown.
"""

import json


HEADER = {
    "schema": 1, "run_id": "r", "engine": "ut-ants", "tool": {"name": "ut-bench", "version": "1.0"},
    "build_type": "release", "commit": "c80d41d", "dirty": False,
    "device": "AMD Radeon RX 9070 XT", "renderer": "AMD Radeon RX 9070 XT (radeonsi)",
    "driver": "Mesa 26.2", "api": "opengl-4.5", "resolution": [1920, 1080], "render_scale": 1.0,
    "vsync": False, "pipelined": True, "display": "headless", "scene": "DM-ArchNemesis",
    "inputs": [{"name": "DM-ArchNemesis", "hash": "sha256:" + "ab" * 32, "bytes": 48213}],
    "started_utc": "2026-10-26T12:00:00Z",
}


def rows(opaque=None, **extra):
    """One frame's rows, {(category, name, depth): value}: every measure
    fixed, and gpu/opaque when given. `extra` adds rows keyed
    "category__name" at depth 0."""
    frame = {("frame", "wall", 0): 16.0, ("frame", "cpu_span", 0): 8.0, ("frame", "gpu_span", 0): 12.0,
             ("cpu", "sim", 0): 5.0}
    if opaque is not None:
        frame[("gpu", "opaque", 0)] = opaque
    for key, value in extra.items():
        category, name = key.split("__")
        frame[(category, name, 0)] = value
    return frame


def run_text(frames, close=True, dropped=0, **header):
    """A run of `frames`, a list of (segment, rows); the last frame has no
    frame/wall, as in a real run."""
    fields = {**HEADER, **header}
    lines = [f"# frameledger {json.dumps(fields)}", "run_id,segment,frame,category,name,depth,value"]
    for number, (segment, frame_rows) in enumerate(frames):
        for (category, name, depth), value in frame_rows.items():
            if (category, name) == ("frame", "wall") and number == len(frames) - 1:
                continue
            lines.append(f"{fields['run_id']},{segment},{number},{category},{name},{depth},{value:.3f}")
    if close:
        lines.append(f'# frameledger-close {{"rows_dropped":{dropped},"frames":{len(frames)}}}')
    return "\n".join(lines) + "\n"


def run(opaque, frames=120, segment="view:1", **header):
    """A run whose every frame has gpu/opaque `opaque`."""
    return run_text([(segment, rows(opaque))] * frames, **header)
