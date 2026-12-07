"""Run files the tests write: `run_text`, the text of a run from its
header and frames, and `write_runs`, which puts run texts in a folder.
noisy_runs keeps its own run_text: its last frame has a wall, and it
marks generated frames.
"""

import json
from pathlib import Path


def run_text(header: dict, frames: list, close: bool = True, dropped: int = 0, static: dict | None = None
             ) -> str:
    """A run of `frames`, each (segment, rows) or None, a hole: that frame
    number is left out. A row's key is (category, name) at depth 0, or
    (category, name, depth). Every row carries the header's run_id. The
    last frame has no frame/wall, as in a real run. `static`, when given,
    is written as the static line after the header."""
    lines = [f"# frameledger {json.dumps(header)}"]
    if static is not None:
        lines.append(f"# frameledger-static {json.dumps(static)}")
    lines.append("run_id,segment,frame,category,name,depth,value")
    for number, entry in enumerate(frames):
        if entry is None:
            continue
        segment, rows = entry
        for (category, name, *deeper), value in rows.items():
            if (category, name) == ("frame", "wall") and number == len(frames) - 1:
                continue
            depth = deeper[0] if deeper else 0
            lines.append(f"{header['run_id']},{segment},{number},{category},{name},{depth},{value:.3f}")
    if close:
        lines.append(f'# frameledger-close {{"rows_dropped":{dropped},"frames":{len(frames)}}}')
    return "\n".join(lines) + "\n"


def write_runs(folder: Path, label: str, texts: list[str]) -> list[str]:
    """Each text written to folder/<label>-<n>.csv, n from 1; returns the paths."""
    folder.mkdir(parents=True, exist_ok=True)
    paths = [folder / f"{label}-{i}.csv" for i, _ in enumerate(texts, 1)]
    for path, text in zip(paths, texts, strict=True):
        path.write_text(text, encoding="utf-8")
    return [str(path) for path in paths]
