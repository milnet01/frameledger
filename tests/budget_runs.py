"""Runs and budgets for the budget command: a frame's rows, a run's text,
a budget file's text, `budget` to run the command, and `entry` to find
one of its results. Used by test_budget and test_no_segment_wording.
"""

import json

import cli


HEADER = {
    "schema": 1, "run_id": "r", "engine": "doom-ants", "tool": {"name": "bench", "version": "1.0"},
    "build_type": "release", "commit": "c80d41d", "dirty": False,
    "device": "AMD Radeon RX 9070 XT", "renderer": "AMD Radeon RX 9070 XT (radeonsi)",
    "driver": "Mesa 26.2", "api": "vulkan-1.3", "resolution": [1920, 1080], "render_scale": 1.0,
    "vsync": False, "pipelined": True, "display": "headless", "scene": "e1m1",
    "inputs": [{"name": "e1m1", "hash": "sha256:" + "ab" * 32, "bytes": 48213}],
    "started_utc": "2026-10-29T12:00:00Z",
}


COLUMNS = "category,name,kind,depth,statistic,limit_ms"


def frame(segment="view:1", wall=10.0, gpu_span=True, **gpu):
    """One frame: (segment, {(category, name, depth): value}). Each keyword
    is a gpu pass at depth 0, or at depth D when given as (value, D)."""
    rows = {("frame", "wall", 0): wall, ("frame", "cpu_span", 0): 8.0}
    if gpu_span:
        rows[("frame", "gpu_span", 0)] = 12.0
    for name, value in gpu.items():
        value, depth = value if isinstance(value, tuple) else (value, 0)
        rows[("gpu", name, depth)] = value
    return segment, rows


def run_text(frames, close=True, dropped=0, **header):
    """A run of `frames`; a None leaves that frame number out, a hole. The
    last frame has no frame/wall, as in a real run."""
    fields = {**HEADER, **header}
    lines = [f"# frameledger {json.dumps(fields)}", "run_id,segment,frame,category,name,depth,value"]
    for number, entry in enumerate(frames):
        if entry is None:
            continue
        segment, rows = entry
        for (category, name, depth), value in rows.items():
            if (category, name) == ("frame", "wall") and number == len(frames) - 1:
                continue
            lines.append(f"r,{segment},{number},{category},{name},{depth},{value:.3f}")
    if close:
        lines.append(f'# frameledger-close {{"rows_dropped":{dropped},"frames":{len(frames)}}}')
    return "\n".join(lines) + "\n"


def budget_text(*lines, header='{"schema":1}'):
    return "\n".join([f"# frameledger-budget {header}", COLUMNS, *lines]) + "\n"


def budget(capsys, tmp_path, run, budgets, *flags):
    """Run `budget --json` on a run text and a budget text. Returns (exit
    code, parsed result)."""
    run_path, budget_path = tmp_path / "run.csv", tmp_path / "budgets.csv"
    run_path.write_text(run, encoding="utf-8")
    budget_path.write_text(budgets, encoding="utf-8")
    code = cli.main(["budget", str(run_path), "--budgets", str(budget_path), *flags, "--json"])
    out = json.loads(capsys.readouterr().out)
    assert out["exit_code"] == code
    return code, out


def entry(entries, **match):
    found = [e for e in entries if all(e[k] == v for k, v in match.items())]
    assert len(found) == 1, (match, entries)
    return found[0]
