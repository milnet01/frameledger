"""Labelled sets of runs for compare's tests: a frame's rows, a run of
such frames, sets started in turn, and `compare --json` over them. Every
frame of a run carries the same rows, so a measure's per-run value is
the value written. Test files that build compare runs import these from
here, never from one another.
"""

import json

import cli

HEADER = {
    "schema": 1, "run_id": "r", "engine": "vestige", "tool": {"name": "bench", "version": "1.0"},
    "build_type": "release", "commit": "abc123", "dirty": False,
    "device": "AMD Radeon RX 9070 XT", "renderer": "AMD Radeon RX 9070 XT (radeonsi)",
    "driver": "Mesa 26.2", "api": "opengl-4.5", "resolution": [1920, 1080], "render_scale": 1.0,
    "vsync": False, "pipelined": True, "display": "headless", "scene": "atrium",
    "inputs": [{"name": "atrium", "hash": "sha256:" + "ab" * 32, "bytes": 48213}],
    "started_utc": "2026-10-26T12:00:00Z",
}


def alike(opaque, wall=16.0, gpu_span=12.0):
    """INV-30's frame: every measure fixed but the opaque pass."""
    return {("frame", "wall"): wall, ("frame", "cpu_span"): 8.0, ("frame", "gpu_span"): gpu_span,
            ("cpu", "sim"): 5.0, ("gpu", "opaque"): opaque}


def run_text(rows, frames=120, close=True, dropped=0, static=None, spots=0, **header):
    """A run of `frames` frames in view:1, then `spots` in spot:1, each
    carrying `rows` ({(category, name): ms}); the last frame has no wall,
    as in a real run."""
    fields = {**HEADER, **header}
    lines = [f"# frameledger {json.dumps(fields)}"]
    if static is not None:
        lines.append(f"# frameledger-static {json.dumps(static)}")
    lines.append("run_id,segment,frame,category,name,depth,value")
    total = frames + spots
    for frame in range(total):
        segment = "view:1" if frame < frames else "spot:1"
        for (category, name), value in rows.items():
            if (category, name) == ("frame", "wall") and frame == total - 1:
                continue
            lines.append(f"{fields['run_id']},{segment},{frame},{category},{name},0,{value:.3f}")
    if close:
        lines.append(f'# frameledger-close {{"rows_dropped":{dropped},"frames":{total}}}')
    return "\n".join(lines) + "\n"


def compare(capsys, tmp_path, old, new, *flags):
    """Run `compare --json` on two sets, each a list of run texts; old-i
    started before new-i, interleaved, unless a text sets started_utc.
    Returns (exit code, parsed result or None); standard error is left in
    compare.stderr."""
    args = []
    for label, texts in (("old", old), ("new", new)):
        args.append(f"--{label}")
        for i, text in enumerate(texts, 1):
            path = tmp_path / f"{label}-{i}.csv"
            path.write_text(text, encoding="utf-8")
            args.append(str(path))
    compare.stderr = ""  # never the last call's text, should this one raise
    code = cli.main(["compare", *args, *flags, "--json"])
    captured = capsys.readouterr()
    compare.stderr = captured.err  # a refusal that prints no JSON says why here
    out = captured.out
    return code, json.loads(out) if out else None


def runs(values, start, **kw):
    """One run per value of `values`, each through alike() unless it is a
    dict of rows already; started `start` minutes past the hour, two apart."""
    texts = []
    for i, value in enumerate(values):
        rows = value if isinstance(value, dict) else alike(value)
        texts.append(run_text(rows, run_id=f"r{start}{i}",
                              **{"started_utc": f"2026-10-26T12:{start + 2 * i:02d}:00Z", **kw}))
    return texts


def old(values, **kw):
    return runs(values, 0, **kw)


def new(values, **kw):
    return runs(values, 1, **kw)
