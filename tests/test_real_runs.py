"""FLED-0141: the answers frameledger gives on an engine's own run files.

The files are Vestige's (tests/fixtures/vestige/README.md). The figures
below are pinned so that a change moving a real answer fails here. The
compare's centres are also worked out again from the CSV by this file's
own few lines; the verdicts and the report's figures are pins alone.
"""

import csv
import json
import statistics
from decimal import Decimal
from pathlib import Path

import pytest

import cli

FIXTURES = Path(__file__).parent / "fixtures" / "vestige"

# measure: (the old runs' centre, then for each new set its centre and verdict)
PINNED = {
    ("frame", "cpu_span", "median"): (10.93, (10.905, "unchanged"), (15.198, "slower")),
    ("frame", "gpu_span", "median"): (11.157, (11.087, "unchanged"), (15.445, "slower")),
    ("frame", "wall", "median"): (11.115, (11.151, "unchanged"), (15.534, "slower")),
    ("frame", "wall", "p99"): (14.831, (13.742, "noisy"), (19.239, "slower")),
    ("cpu", "RenderScene", "median"): (9.493, (9.468, "unchanged"), (13.255, "slower")),
    ("cpu", "cpu_remainder", "median"): (1.416, (1.377, "noisy"), (1.918, "slower")),
    ("gpu", "gpu_remainder", "median"): (5.198, (5.19, "unchanged"), (7.266, "slower")),
    ("gpu", "Shadow", "median"): (3.189, (3.135, "noisy"), (4.389, "slower")),
    ("gpu", "PostProcess", "median"): (2.577, (2.579, "unchanged"), (3.611, "slower")),
    ("mem", "gpu_mb", "median"): (1283.0, (1283.0, "unchanged"), (1283.0, "unchanged")),
}


def run_json(capsys, *args):
    code = cli.main([*map(str, args), "--json"])
    return code, json.loads(capsys.readouterr().out)


def values(name, category, row_name):
    """One row's values over a file's frames, read without the analyser. A
    remainder is no row of the file: it is a frame's span less its passes,
    which in these files are all at depth 0."""
    with open(FIXTURES / name, encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(line for line in stream if not line.startswith("#")))
    if not row_name.endswith("_remainder"):
        return [Decimal(row["value"]) for row in rows if (row["category"], row["name"]) == (category, row_name)]
    left = {row["frame"]: Decimal(row["value"]) for row in rows if row["name"] == f"{category}_span"}
    for row in rows:
        if row["category"] == category:
            assert row["depth"] == "0"
            left[row["frame"]] -= Decimal(row["value"])
    return list(left.values())


def centre(label, category, row_name, statistic):
    """The middle one of three runs' figures, each by nearest rank: of 40
    frames the median is the 20th value, and the 99th percentile the 40th."""
    figures = []
    for n in (1, 2, 3):
        found = sorted(values(f"{label}_{n}.csv", category, row_name))
        part = {"median": 50, "p99": 99}[statistic]
        figures.append(found[-(-part * len(found) // 100) - 1])
    return statistics.median(figures)


@pytest.mark.parametrize("label, place, code, verdict", [("same", 1, 0, "pass"), ("slower", 2, 1, "fail")])
def test_a_compare_against_the_baseline(capsys, label, place, code, verdict):
    got, out = run_json(capsys, "compare", "--baseline", FIXTURES / "baseline.txt", "--new",
                        *(FIXTURES / f"{label}_{n}.csv" for n in (1, 2, 3)))
    assert (got, out["verdict"]) == (code, verdict)
    answers = {(m["category"], m["name"], m["statistic"]): (m["old_centre"], (m["new_centre"], m["verdict"]))
               for m in out["result"]["measures"]}
    assert answers == {key: (pinned[0], pinned[place]) for key, pinned in PINNED.items()}
    for key, (old, (new, _verdict)) in answers.items():
        assert (old, new) == (float(centre("old", *key)), float(centre(label, *key))), key


def test_a_report(capsys):
    code, out = run_json(capsys, "report", FIXTURES / "old_1.csv")
    assert code == 0
    assert [(p["category"], p["name"], p["median_ms"], p["p99_ms"], p["frames"]) for p in out["result"]["passes"]] == [
        ("cpu", "RenderScene", 9.493, 13.102, 40), ("cpu", "cpu_remainder", 1.37, 1.579, 40),
        ("gpu", "gpu_remainder", 5.198, 8.492, 40), ("gpu", "Shadow", 3.07, 4.347, 40),
        ("gpu", "PostProcess", 2.579, 4.831, 40)]
    worst = out["result"]["worst_frames"][0]
    assert (worst["frame"], worst["wall_ms"]) == (9, 14.831)
    assert max(values("old_1.csv", "frame", "wall")) == Decimal("14.831")


def test_a_floor(capsys):
    """40 frames hold no whole one-second window, and one is over 14 ms."""
    path = FIXTURES / "old_1.csv"
    code, out = run_json(capsys, "floor", path, "--fps", "60", "--warmup-s", "0")
    assert code == 2 and "no full one-second window follows" in " ".join(out["summary"])
    code, out = run_json(capsys, "floor", path, "--fps", "60", "--warmup-s", "0", "--no-windows", "--budget-ms", "14")
    assert (code, [f["frame"] for f in out["result"]["slow_frames"]]) == (1, [9])
    walls = values("old_1.csv", "frame", "wall")
    assert out["result"]["time_over_budget_pct"] == round(float(100 * Decimal("14.831") / sum(walls)), 2)
