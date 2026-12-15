"""Lows: frame rates of each segment kind's slowest frames (FLED-0056).

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-138, the
`lows` rule of § 4.8, and INV-139, § 4.9's `too_few_for_low`. Every run
is built here.
"""

import json

import cli
from floor_runs import HEADER

NAMES = ["1% low (p99)", "1% low (mean of slowest 1%)", "0.1% low (p99.9)",
         "0.1% low (mean of slowest 0.1%)"]
LONG_KIND = "k" * 32  # § 4.4's longest segment kind


def run_text(frames: list) -> str:
    """One frame per (segment, wall in ms) entry; a last frame closes the
    run with no wall, as § 4.4 allows."""
    lines = [HEADER, "run_id,segment,frame,category,name,depth,value"]
    for number, (segment, wall) in enumerate(frames):
        lines.append(f"f1,{segment},{number},frame,cpu_span,0,1.000")
        lines.append(f"f1,{segment},{number},frame,wall,0,{wall:.3f}")
    lines.append(f"f1,{frames[-1][0]},{len(frames)},frame,cpu_span,0,1.000")
    lines.append(f'# frameledger-close {{"rows_dropped":0,"frames":{len(frames) + 1}}}')
    return "\n".join(lines) + "\n"


def report(capsys, tmp_path, frames: list) -> tuple[dict, list[str]]:
    """`report --json`'s whole output and `report`'s text lines for one run."""
    path = tmp_path / "run.csv"
    path.write_text(run_text(frames), encoding="utf-8")
    assert cli.main(["report", str(path), "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert cli.main(["report", str(path)]) == 0
    return out, capsys.readouterr().out.splitlines()


def by_kind(out: dict) -> dict:
    return {entry["segment_kind"]: entry for entry in out["result"]["lows"]}


def table_rows(text: list[str], kind: str) -> list[list[str]]:
    """The rows of the `Lows in <kind> segments` table, each split into
    its name and its numbers."""
    start = text.index(f"Lows in {kind} segments:") + 2  # past the title and the header
    rows = []
    for line in text[start:]:
        if not line.strip():
            break
        name = next(n for n in sorted(NAMES, key=len, reverse=True) if line.strip().startswith(n))
        rows.append([name, *line.strip()[len(name):].split()])
    return rows


def test_lows(capsys, tmp_path):
    """INV-138. 1050 view frames: 1035 of 10 ms and 15 of 20 to 34 ms,
    spread through the run. The 99th wall is the 1040th smallest, 24 ms,
    and the 99.9th the 1049th, 33 ms; the slowest 11 walls average 29 ms
    and the slowest 2 33.5 ms. A count rounded down (10 and 1), a mean of
    rates, or an interpolated percentile gives another number. A move
    kind of 50 ms walls must not move view's."""
    slow = iter(range(20, 35))
    view = [("view:1", float(next(slow)) if i % 70 == 69 else 10.0) for i in range(1050)]
    move = [("move:1-2", 50.0)] * 50
    out, text = report(capsys, tmp_path, view[:500] + move + view[500:])
    lows = by_kind(out)
    assert lows["view"] == {
        "segment_kind": "view", "frames": 1050,
        "p99_fps": 41.667, "p99_ms": 24.0,
        "p999_fps": 30.303, "p999_ms": 33.0,
        "slowest_1pct_mean_fps": 34.483, "slowest_1pct_mean_ms": 29.0, "slowest_1pct_frames": 11,
        "slowest_0_1pct_mean_fps": 29.851, "slowest_0_1pct_mean_ms": 33.5, "slowest_0_1pct_frames": 2,
    }
    assert lows["move"]["p99_fps"] == lows["move"]["slowest_0_1pct_mean_fps"] == 20.0
    # In frame_times' order of kinds (run_report.kind_order).
    assert [e["segment_kind"] for e in out["result"]["lows"]] == ["move", "view"]
    assert table_rows(text, "view") == [
        [NAMES[0], "41.667", "24.000", "1"],
        [NAMES[1], "34.483", "29.000", "11"],
        [NAMES[2], "30.303", "33.000", "1"],
        [NAMES[3], "29.851", "33.500", "2"],
    ]
    # The table follows the kind's frame times.
    assert text.index("Lows in view segments:") > text.index("Frame times in view segments:")


def test_a_mean_low_is_never_above_its_twin(capsys, tmp_path):
    """INV-138: the slowest ceil(n/100) walls all sit at or above the
    nearest-rank 99th, so the mean's rate is at most the percentile's;
    likewise for 0.1%. At counts 1, 99, 100, 101, 999, 1000, 1001 and
    2100, of walls from 1 to 97 ms."""
    frames = [("view:1", float(n % 97 + 1)) for n in range(2100)]
    for count in (1, 99, 100, 101, 999, 1000, 1001, 2100):
        out, _ = report(capsys, tmp_path, frames[:count])
        low = by_kind(out)["view"]
        assert low["slowest_1pct_mean_fps"] <= low["p99_fps"], count
        assert low["slowest_0_1pct_mean_fps"] <= low["p999_fps"], count


def test_ranks_are_counted_in_integers(capsys, tmp_path):
    """INV-138: at 41000 walls the 99.9th is the 40959th smallest; the
    floating-point ceil(99.9 * n / 100) would take the 40960th."""
    frames = [("view:1", (i + 1) / 1000) for i in range(41000)]
    out, _ = report(capsys, tmp_path, frames[::-1])
    low = by_kind(out)["view"]
    assert (low["p999_ms"], low["p999_fps"]) == (40.959, 24.415)


def test_a_long_kind_fits(capsys, tmp_path):
    """INV-138: a 32-byte kind's lows table, its title the line the kind
    lengthens, stays within 100 columns, as § 4.8 holds every table."""
    out, text = report(capsys, tmp_path, [(f"{LONG_KIND}:1", 16.667)] * 200)
    assert by_kind(out)[LONG_KIND]["frames"] == 200
    start = text.index(f"Lows in {LONG_KIND} segments:")
    table = text[start:text.index("", start)]
    assert len(table) == 6 and all(len(line) <= 100 for line in table), max(table, key=len)


def warned(out: dict) -> list[str]:
    return [w["message"] for w in out["warnings"] if w["code"] == "too_few_for_low"]


def test_too_few_for_low(capsys, tmp_path):
    """INV-139: kinds of 999 and 50 frames are each warned, with a
    sentence each, naming the kind, its frames and what each mean rests
    on; a kind of 1000 is not. floor gives no such warning on the same
    run, and the warning changes no exit code."""
    frames = [("view:1", 10.0)] * 999 + [("move:1-2", 10.0)] * 1000 + [("", 10.0)] * 50
    out, text = report(capsys, tmp_path, frames)
    assert out["exit_code"] == 0
    unsegmented, view = warned(out)  # in the lows' order of kinds: no segment first  # in the lows' order of kinds
    assert "999 frames in view segments" in view
    assert "the 1% mean rests on 10 frames and the 0.1% mean on 1 frame" in view
    assert unsegmented.startswith("50 frames have no segment, fewer than 1000")
    assert "the 1% mean rests on 1 frame and the 0.1% mean on 1 frame" in unsegmented
    assert [line for line in text if "fewer than 1000" in line] == [
        f"Warning: {unsegmented}.", f"Warning: {view}."]
    assert "Lows in frames with no segment:" in text
    path = tmp_path / "run.csv"
    assert cli.main(["floor", str(path), "--fps", "60", "--json"]) == 0
    assert not warned(json.loads(capsys.readouterr().out))
