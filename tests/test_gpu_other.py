"""The header's gpu_busiest_other (FLED-0133).

Invariant from docs/specs/FLED-0001-run-file-format.md § 5: INV-150, the
rule of § 4.2's `gpu_busiest_other`. INV-151, compare's sentence, is in
tests/test_compare_load.py.
"""

import json

import pytest

import cli
from compare_runs import alike, run_text

WELL_FORMED = {"good": {"name": "kwin_wayland", "gpu_ms": 4120},
               "a fraction": {"name": "Xwayland", "gpu_ms": 0.5},
               "an extra key": {"name": "kwin_wayland", "gpu_ms": 4120, "pid": 2174}}
MALFORMED = {"an empty name": {"name": "", "gpu_ms": 4120},
             "a name not a string": {"name": 7, "gpu_ms": 4120},
             "no name": {"gpu_ms": 4120},
             "gpu_ms 0": {"name": "kwin_wayland", "gpu_ms": 0},
             "gpu_ms negative": {"name": "kwin_wayland", "gpu_ms": -1},
             "gpu_ms true": {"name": "kwin_wayland", "gpu_ms": True},
             "gpu_ms a string": {"name": "kwin_wayland", "gpu_ms": "4120"},
             "not an object": "kwin_wayland"}


@pytest.mark.parametrize("case", [*WELL_FORMED, *MALFORMED])
def test_busiest_other_shape(capsys, tmp_path, case):
    """INV-150: a malformed value warns busiest_other_shape once and is
    never a breach, so check exits 0 either way; only the field differs."""
    value = WELL_FORMED.get(case, MALFORMED.get(case))
    path = tmp_path / "run.csv"
    path.write_text(run_text(alike(10.0), gpu_busiest_other=value), encoding="utf-8")
    assert cli.main(["check", str(path), "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    codes = [w["code"] for w in out["warnings"]]
    assert codes.count("busiest_other_shape") == (case in MALFORMED)
    assert "unknown_field" not in codes
