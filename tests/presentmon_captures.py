"""PresentMon captures: their columns, a capture's text, and the run an
import makes from one. Used by test_presentmon and
test_generated_frames.
"""

import json
from pathlib import Path

import cli
import ledger


COLUMNS = ["Application", "ProcessID", "SwapChainAddress", "PresentRuntime", "SyncInterval", "MsGPUTime",
           "MsBetweenPresents", "Extra", "MsCPUBusy", "MsGPUBusy", "DisplayedTime", "CPUStartDateTime"]


def row(**values) -> dict:
    """One present, every column filled; `values` replaces any."""
    return {"Application": "game.exe", "ProcessID": "4120", "SwapChainAddress": "0x1F2E3D",
            "PresentRuntime": "DXGI", "SyncInterval": "0", "MsGPUTime": "9.5", "MsBetweenPresents": "16.6",
            "Extra": "x", "MsCPUBusy": "4.0", "MsGPUBusy": "6.0", "DisplayedTime": "1.2",
            "CPUStartDateTime": "2026-11-15T10:00:00.25Z", **values}


def capture_text(rows: list[dict], columns: list[str] = COLUMNS) -> str:
    return "\n".join([",".join(columns), *(",".join(r[c] for c in columns) for r in rows)]) + "\n"


def write(tmp_path: Path, text: str, name: str = "capture.csv") -> str:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return str(path)


def imported(capsys, tmp_path: Path, text: str, *flags: str) -> tuple[int, dict, str]:
    """Import `text`; (exit code, the JSON result or None, standard error)."""
    run_path = tmp_path / "run.csv"
    if run_path.exists():
        run_path.unlink()
    code = cli.main(["import", "presentmon", write(tmp_path, text), "-o", str(run_path), *flags, "--json"])
    captured = capsys.readouterr()
    assert "Traceback" not in captured.err
    return code, json.loads(captured.out) if captured.out else None, captured.err


def values(run: ledger.Run, name: str, category: str = "frame") -> dict[int, int]:
    return {frame: rows[(category, name)].thousandths for frame, rows in run.frames.items()
            if (category, name) in rows}
