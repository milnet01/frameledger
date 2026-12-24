"""The `floor` command: S8's window and single-frame checks.

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-7,
INV-8, INV-9 and INV-18. INV-1's floor half is in test_check.py, beside
its check half. tests/floor_runs.py writes the fixtures named here and
builds the one-off runs.
"""

import json
import re
import subprocess
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import cli
import floor_check
from floor_runs import WARMUP, run_text

ROOT = Path(__file__).parent.parent

FIXTURES = Path(__file__).parent / "fixtures"


def run_floor(capsys, path, *flags):
    code = cli.main(["floor", "--json", str(path), "--fps", "60", *flags])
    out = json.loads(capsys.readouterr().out)
    assert out["exit_code"] == code
    return code, out


def run_walls(capsys, tmp_path, walls, *flags, cuts=()):
    path = tmp_path / "run.csv"
    path.write_text(run_text(walls, cuts), encoding="utf-8")
    return run_floor(capsys, path, *flags)


def test_unfinished_and_dropped(capsys, tmp_path):
    """INV-7: no close line, or rows dropped, is inconclusive even when
    everything passes, and the first sentence says why, before any other
    warning."""
    path = FIXTURES / "passing-run.csv"
    code, out = run_floor(capsys, path)
    assert (code, out["verdict"]) == (0, "pass")
    assert out["result"]["finished"] and out["result"]["rows_dropped"] == 0

    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    unfinished = tmp_path / "unfinished.csv"
    negative = "".join(lines[:-1]).replace("f1,view:1,5,frame,cpu_span,0,8.000", "f1,view:1,5,frame,cpu_span,0,-0.004")
    unfinished.write_text(negative, encoding="utf-8")
    code, out = run_floor(capsys, unfinished)
    assert (code, out["verdict"]) == (2, "inconclusive")
    assert "no close line" in out["summary"][0]
    assert any("negative" in s for s in out["summary"][1:])
    assert out["result"]["finished"] is False

    dropped = tmp_path / "dropped.csv"
    dropped.write_text("".join(lines).replace('"rows_dropped":0', '"rows_dropped":3'), encoding="utf-8")
    code, out = run_floor(capsys, dropped)
    assert (code, out["verdict"]) == (2, "inconclusive")
    assert "dropped 3 rows" in out["summary"][0]
    assert out["result"]["rows_dropped"] == 3
    assert all(w["pass"] for w in out["result"]["windows"])


def test_time_over_budget(capsys, tmp_path):
    """INV-182: slow frames are weighed by how long they lasted: 2 of 28
    judged frames, and 640 of 1056 ms. The verdict is the frame check's."""
    walls = [*WARMUP, *[16.0] * 26, 320.0, 320.0]
    code, out = run_walls(capsys, tmp_path, walls, "--no-windows")
    assert (code, out["result"]["frames_over_budget"]) == (1, 2)
    assert out["result"]["time_over_budget_pct"] == 60.61
    assert ("Frames: 2 of 28 after the warm-up took longer than the 16.667 ms budget, filling 60.61% of the judged "
            "frames' time; the longest was frame 151, 320.000 ms.") in out["summary"]
    code, out = run_walls(capsys, tmp_path, walls, "--no-windows", "--allow-frames", "2")
    assert (code, out["result"]["time_over_budget_pct"]) == (0, 60.61)


def test_time_over_budget_at_its_edges(capsys, tmp_path):
    """INV-182: 0 with no slow frame; null with no frame judged or the
    frame check off; and a share too near 0 or 100 to print is not called either."""
    def share(walls, *flags):
        _, out = run_walls(capsys, tmp_path, walls, *flags)
        return out["result"]["time_over_budget_pct"], " ".join(out["summary"])
    assert share([*WARMUP, *[16.0] * 80])[0] == 0
    assert share([16.0] * 3)[0] is None
    assert share([*WARMUP, 20.0], "--no-frames")[0] is None
    pct, said = share([*WARMUP, *[16.0] * 40_000, 17.0], "--no-windows")
    assert pct == 0 and "filling under 0.01% of the judged frames' time" in said
    pct, said = share([*WARMUP, *[17.0] * 40_000, 1.0], "--no-windows")
    assert pct == 100 and "filling over 99.99% of the judged frames' time" in said
    assert "filling 100.00% of" in share([*WARMUP, 20.0], "--no-windows")[1]


def test_window_rate(capsys):
    """INV-8: a window passes when the mean wall of the frames ending in
    it is at most 1000/N ms, and a frame ending exactly on a window's end
    belongs to the next window."""
    code, out = run_floor(capsys, FIXTURES / "one-hitch.csv", "--no-frames")
    assert (code, out["verdict"]) == (1, "fail")
    windows = out["result"]["windows"]
    assert [(w["start_s"], w["fps"]) for w in windows if not w["pass"]] == [(2.0, 59)]
    assert out["result"]["slow_frames"] == []

    # 59 frames of 16.1 ms end in the first window. Counting the 51.1 ms
    # frame that ends on its end would raise their mean to 16.683 ms.
    code, out = run_floor(capsys, FIXTURES / "edge-frame.csv", "--no-frames")
    assert (code, out["verdict"]) == (0, "pass")
    assert out["result"]["windows"][0] == {"start_s": 2.0, "frames": 59, "fps": 59, "mean_ms": 16.1, "pass": True,
                                           "segments": ["view:1"]}


def test_steady_frame_time_passes(capsys):
    """DOOM's review: frames of exactly 1000/N ms hold N FPS, though a
    window starting just before a frame ends holds only 59 of them."""
    # The first window starts 16.650 ms before frame 120 ends, at 2.00004 s.
    code, out = run_floor(capsys, FIXTURES / "exact-budget.csv", "--no-frames", "--warmup-s", "1.98339")
    assert (code, out["verdict"]) == (0, "pass")
    assert out["result"]["windows"][0]["fps"] == 59


def vsync_walls(fps: Decimal, frames: int) -> list[float]:
    """Walls of a run locked to `fps`, each frame ending on the display's
    tick rounded to a whole microsecond, as a writer would record it."""
    ends = [int((k * 1_000_000 / fps).to_integral_value(ROUND_HALF_UP)) for k in range(frames + 1)]
    return [(b - a) / 1000 for a, b in zip(ends, ends[1:], strict=False)]


def test_vsync_rates_pass(capsys, tmp_path):
    """DOOM's second review: a run locked to 144 Hz or 59.94 Hz holds that
    rate. Its walls alternate either side of 1000/N ms, so the limit and
    the default budget round 1000/N up, never to the nearest."""
    for fps, frames in (("144", 1300), ("59.94", 540)):
        # This --fps follows run_floor's --fps 60, so it replaces it.
        code, out = run_walls(capsys, tmp_path, vsync_walls(Decimal(fps), frames), "--fps", fps)
        assert (code, out["verdict"]) == (0, "pass"), (fps, out["summary"])
        assert out["result"]["windows"] and all(w["pass"] for w in out["result"]["windows"])


def test_single_frame_budget(capsys):
    """INV-9: one frame over the budget fails even when every window passes;
    --no-frames turns the check off; --allow-frames 1 tolerates exactly one;
    a 16.667 ms frame meets the default 60 FPS budget."""
    path = FIXTURES / "fast-with-one-spike.csv"
    code, out = run_floor(capsys, path)
    assert (code, out["verdict"]) == (1, "fail")
    assert all(w["pass"] for w in out["result"]["windows"])
    assert out["result"]["frames_over_budget"] == 1
    assert out["result"]["slow_frames"] == [
        {"frame": 300, "segment": "view:1", "wall_ms": 30.0, "top_pass": "cpu/cpu_remainder"}]

    assert run_floor(capsys, path, "--no-frames")[0] == 0
    code, out = run_floor(capsys, path, "--allow-frames", "1")
    assert (code, out["result"]["allowed"]) == (0, 1)
    assert run_floor(capsys, path, "--budget-ms", "7.999", "--allow-frames", "1")[0] == 1
    # The spike ends at 2.43 s: inside a longer warm-up, it is not judged.
    assert run_floor(capsys, path, "--warmup-s", "2.5")[0] == 0

    code, out = run_floor(capsys, FIXTURES / "exact-budget.csv")
    assert (code, out["result"]["frames_over_budget"]) == (0, 0)
    assert run_floor(capsys, FIXTURES / "exact-budget.csv", "--budget-ms", "16.666")[0] == 1


def test_cuts_and_partial_windows(capsys):
    """INV-18: a cut starts a new window; windows under one second are
    skipped and counted; with no full window the window check is
    inconclusive."""
    code, out = run_floor(capsys, FIXTURES / "cut-mid-second.csv", "--no-frames")
    assert (code, out["verdict"]) == (0, "pass")
    result = out["result"]
    # Each window after a cut starts where the cut frame ends: 3.249 s and 3.715 s.
    assert [w["start_s"] for w in result["windows"]] == [2.0, 3.715, 4.715]
    assert result["windows_skipped"] == 3

    code, out = run_floor(capsys, FIXTURES / "short-views.csv")
    assert (code, out["verdict"]) == (2, "inconclusive")
    assert out["result"]["windows"] == [] and out["result"]["windows_skipped"] == 4
    assert "no full one-second window" in out["summary"][0]
    # The verdict gives the reason, so the summary does not say it again.
    assert sum("no full one-second window" in s.lower() for s in out["summary"]) == 1, out["summary"]
    # Without the window check, the frames alone decide.
    assert run_floor(capsys, FIXTURES / "short-views.csv", "--no-windows")[0] == 0


def test_cut_frame_is_left_out_of_windows(capsys, tmp_path):
    """The three engines' review: a cut frame, such as a 400 ms level load,
    starts the next window at its end, so it fails only the budget."""
    walls = WARMUP + [16.0] * 75 + [400.0] + [16.0] * 200
    code, out = run_walls(capsys, tmp_path, walls, "--no-frames", cuts=(200,))
    assert (code, out["verdict"]) == (0, "pass")
    assert out["result"]["windows"][1]["start_s"] == 3.599
    code, out = run_walls(capsys, tmp_path, walls, cuts=(200,))
    assert code == 1 and out["result"]["slow_frames"][0]["frame"] == 200
    # A load that starts before the warm-up ends and finishes after it.
    code, out = run_walls(capsys, tmp_path, WARMUP + [400.0] + [16.0] * 200, "--no-frames", cuts=(125,))
    assert (code, out["result"]["windows"][0]["start_s"]) == (0, 2.399)


def test_long_cut_frame_overlaps_no_window(capsys, tmp_path):
    """DOOM's second review: a cut frame longer than a second, a level
    load, closes the window open when it starts, so no window it spans
    is left with no frame ending in it."""
    walls = WARMUP + [16.0] * 75 + [3000.0] + [16.0] * 200
    code, out = run_walls(capsys, tmp_path, walls, "--no-frames", cuts=(200,))
    assert (code, out["verdict"]) == (0, "pass"), out["summary"]
    # The load runs from 3.199 s to 6.199 s; the window open when it starts is skipped.
    assert [w["start_s"] for w in out["result"]["windows"]] == [2.0, 6.199, 7.199, 8.199]


def test_window_with_no_frame_names_none(capsys, tmp_path):
    """A window no frame ends in fails, and the summary says so in words,
    never as a mean of "inf ms"."""
    walls = WARMUP + [16.0] * 75 + [3000.0] + [16.0] * 200
    code, out = run_walls(capsys, tmp_path, walls, "--no-frames")
    assert (code, out["verdict"]) == (1, "fail")
    # The 3 s frame, not a cut, ends at 6.199 s: no frame ends from 4 s to 6 s.
    assert [(w["fps"], w["mean_ms"]) for w in out["result"]["windows"][2:4]] == [(0, None), (0, None)]
    assert not any("inf" in s for s in out["summary"]), out["summary"]
    assert any("had no frame end in it" in s for s in out["summary"]), out["summary"]


def segmented_run(tmp_path, parts):
    """A run file from (segment, walls) parts, in order; its last frame,
    which has no wall, stays in view:1."""
    owners = [segment for segment, walls in parts for _ in walls]

    def named(row):
        frame = int(row[1])
        return f"f1,{owners[frame] if frame < len(owners) else 'view:1'},{frame},"
    path = tmp_path / "segments.csv"
    text = run_text([wall for _, walls in parts for wall in walls])
    path.write_text(re.sub(r"^f1,view:1,(\d+),", named, text, flags=re.MULTILINE), encoding="utf-8")
    return path


def test_windows_name_their_segments(capsys, tmp_path):
    """INV-163: a window names the segments of the frames ending in it,
    once each and in the order first met, whether it passes or fails."""
    path = segmented_run(tmp_path, [
        ("room:9", WARMUP),
        ("room:2", [16.0] * 30), ("room:1", [16.0] * 20), ("room:2", [16.0] * 12),
        ("room:3", [9.0]),  # ends at exactly 3 s, so it is the next window's
        ("", [16.0] * 20), ("room:2", [16.0] * 42),
        ("room:4", [3000.0]),  # no frame ends from 4 s to 6 s
        ("room:5", [16.0] * 70)])
    _code, out = run_floor(capsys, path, "--no-frames")
    assert [(w["start_s"], w["pass"], w["segments"]) for w in out["result"]["windows"]] == [
        (2.0, True, ["room:2", "room:1"]), (3.0, True, ["room:3", "", "room:2"]),
        (4.0, False, []), (5.0, False, []), (6.0, False, ["room:4"]), (7.0, True, ["room:5"])]


def test_failing_windows_segments_in_text(capsys, tmp_path):
    """INV-163: the text names the segments of a failing window only, "-"
    for frames with no segment, and cuts a long list to the width."""
    path = segmented_run(tmp_path, [
        ("room:9", WARMUP), ("quiet:1", [16.0] * 62), ("", [9.0]), ("room:2", [20.0] * 50),
        *((f"corridor:{n}", [20.0] * 5) for n in range(10)), ("room:4", [3000.0]),
        ("room:6", [16.0] * 62), ("quiet:2", [16.0] * 80)])  # quiet:2 starts ending frames after 9 s
    assert cli.main(["floor", str(path), "--fps", "60", "--no-frames"]) == 1
    text = capsys.readouterr().out
    rows = text[text.index("Windows below the frame rate:"):].splitlines()
    assert rows[1].split() == ["start", "s", "frames", "mean", "ms", "segments"]
    assert rows[2].split()[0] == "3.000" and rows[2].endswith("  -, room:2")
    assert rows[3].split()[0] == "4.000" and "room:2, corridor:0, corridor:1" in rows[3]
    assert rows[3].endswith("...") and len(rows[3]) == 100
    assert rows[4].split() == ["5.000", "1", "20.000", "corridor:9"]  # it ends at exactly 5 s
    assert rows[5].split() == ["6.000", "0", "none", "none"]
    assert rows[7].split()[0] == "8.000" and rows[7].endswith("  room:4, room:6")
    assert "quiet" not in text
    assert "  Some segments are cut: see --json." in rows

    # Escaping a control character widens it, so the cut comes after. No list is cut in the second run.
    for name, cut in (("k\x01\x02", True), ("k", False)):
        path = segmented_run(tmp_path, [("room:9", WARMUP), *((f"{name}:{n}", [20.0] * 5) for n in range(12))])
        assert cli.main(["floor", str(path), "--fps", "60", "--no-frames"]) == 1
        text = capsys.readouterr().out
        rows = text[text.index("Windows below the frame rate:"):].splitlines()
        assert max(map(len, rows)) <= 100, rows
        assert ("  Some segments are cut: see --json." in rows) == cut
        assert cli.main(["floor", str(path), "--fps", "60", "--no-frames", "--markdown"]) == 1
        markdown = capsys.readouterr().out
        assert ":9 |" in markdown and "are cut" not in markdown  # the row is whole, to its last segment


def test_cut_on_a_window_boundary(tmp_path):
    """A cut frame ending exactly where a window ends starts the next one
    once, and the window it overlaps is skipped. Run apart, so a loop that
    never ends fails the test."""
    path = tmp_path / "boundary.csv"
    # 77 frames of 13 ms take the timeline from 1.999 s to exactly 3 s.
    path.write_text(run_text(WARMUP + [13.0] * 77 + [16.0] * 130, cuts=(201,)), encoding="utf-8")
    done = subprocess.run([sys.executable, "-I", str(ROOT / "src" / "frameledger"), "floor", "--json",
                           str(path), "--fps", "60"], capture_output=True, text=True, timeout=30, check=False)
    out = json.loads(done.stdout)
    assert (done.returncode, out["verdict"]) == (0, "pass")
    # The cut frame starts at 2.987 s, inside the window from 2 s, so that one is skipped.
    assert [w["start_s"] for w in out["result"]["windows"]] == [3.0, 4.0]
    # The cut frame ends at 3 s, so the window starting there leaves it out.
    assert out["result"]["windows"][0]["fps"] == 62


def test_last_window_ending_on_the_run_end(capsys, tmp_path):
    """The frame ending exactly at the run's end opens a last, short
    window, which is skipped and counted."""
    # 187 frames of 16 ms and one of 9 end the run exactly at 5 s.
    code, out = run_walls(capsys, tmp_path, WARMUP + [16.0] * 187 + [9.0])
    assert code == 0
    assert [w["start_s"] for w in out["result"]["windows"]] == [2.0, 3.0, 4.0]
    assert out["result"]["windows_skipped"] == 1


def test_warmup_boundary(capsys):
    """A frame ending exactly when the warm-up ends is judged."""
    path = FIXTURES / "fast-with-one-spike.csv"
    # 300 frames of 8 ms, then the 30 ms spike, ending at 2.430 s.
    assert run_floor(capsys, path, "--warmup-s", "2.43")[0] == 1
    assert run_floor(capsys, path, "--warmup-s", "2.430001")[0] == 0


def test_nothing_judged_is_inconclusive(capsys):
    """A frame check with no frame after the warm-up has not passed."""
    path = FIXTURES / "passing-run.csv"
    code, out = run_floor(capsys, path, "--no-windows", "--warmup-s", "100")
    assert (code, out["verdict"]) == (2, "inconclusive")
    # The verdict sentence follows the warnings, here too_few_frames (§ 4.8).
    assert any(s.startswith("The floor check is inconclusive: no frame ends after")
               for s in out["summary"])
    # Said there, and not again in the summary.
    assert sum("no frame ends after" in s.lower() for s in out["summary"]) == 1, out["summary"]


def test_a_reason_the_verdict_leaves_out_is_in_the_summary(capsys, tmp_path):
    """Where the verdict sentence gives another reason, an incomplete run
    or a failure, the summary still says why each check could not run,
    once (ExperiRays)."""
    no_window, no_frame = "no full one-second window follows", "no frame ends after"
    lines = (FIXTURES / "passing-run.csv").read_text(encoding="utf-8").splitlines(keepends=True)
    unfinished = tmp_path / "unfinished.csv"
    unfinished.write_text("".join(lines[:-1]), encoding="utf-8")
    code, out = run_floor(capsys, unfinished, "--warmup-s", "100")
    assert (code, out["verdict"]) == (2, "inconclusive")
    assert "incomplete" in next(s for s in out["summary"] if s.startswith("The floor check"))
    for reason in (no_window, no_frame):
        assert sum(reason in s.lower() for s in out["summary"]) == 1, (reason, out["summary"])

    code, out = run_floor(capsys, FIXTURES / "short-views.csv", "--budget-ms", "1")
    assert (code, out["verdict"]) == (1, "fail")
    assert sum(no_window in s.lower() for s in out["summary"]) == 1, out["summary"]


def test_timeline_gap_is_inconclusive(capsys, tmp_path):
    """§ 6: a frame other than the last with no wall, or a frame number
    with no rows at all, stops the timeline."""
    rows = (FIXTURES / "passing-run.csv").read_text(encoding="utf-8")
    gap = tmp_path / "gap.csv"
    gap.write_text(rows.replace("f1,view:1,200,frame,wall,0,16.000\n", ""), encoding="utf-8")
    code, out = run_floor(capsys, gap)
    assert (code, out["verdict"]) == (2, "inconclusive")
    assert out["summary"][0].startswith("Frame 200 has no frame/wall row")

    hole = tmp_path / "hole.csv"
    hole.write_text("".join(line for line in rows.splitlines(keepends=True)
                            if not line.startswith("f1,view:1,200,")), encoding="utf-8")
    code, out = run_floor(capsys, hole)
    assert (code, out["verdict"]) == (2, "inconclusive")
    assert out["summary"][0].startswith("Frame 200 is missing")
    # A frame over the budget still fails a run with a hole.
    spiked = tmp_path / "spiked.csv"
    spike_rows = (FIXTURES / "fast-with-one-spike.csv").read_text(encoding="utf-8").splitlines(keepends=True)
    spiked.write_text("".join(line for line in spike_rows if not line.startswith("f1,view:1,280,")), encoding="utf-8")
    assert run_floor(capsys, spiked)[0] == 1
    assert cli.main(["check", "--json", str(hole)]) == 0
    warnings = json.loads(capsys.readouterr().out)["warnings"]
    assert [w["code"] for w in warnings] == ["frame_missing", "frame_count"]


def test_frame_failure_stands_under_drops(capsys, tmp_path):
    """The three engines' review: a frame's own wall row is real, so a
    frame over the budget fails even with rows dropped. The window check,
    which a missing frame can move, stays inconclusive."""
    rows = (FIXTURES / "fast-with-one-spike.csv").read_text(encoding="utf-8")
    dropped = tmp_path / "dropped.csv"
    dropped.write_text(rows.replace('"rows_dropped":0', '"rows_dropped":1'), encoding="utf-8")
    code, out = run_floor(capsys, dropped)
    assert (code, out["verdict"]) == (1, "fail")
    assert "dropped 1 row" in out["summary"][0]

    rows = (FIXTURES / "one-hitch.csv").read_text(encoding="utf-8")
    dropped.write_text(rows.replace('"rows_dropped":0', '"rows_dropped":1'), encoding="utf-8")
    code, out = run_floor(capsys, dropped, "--no-frames")
    assert (code, out["verdict"]) == (2, "inconclusive")
    assert any("may be an artefact" in s for s in out["summary"])


def test_a_run_past_a_day_is_not_windowed(capsys, tmp_path, monkeypatch):
    """INV-134 (FLED-0088): the window check steps through every second
    after the warm-up, so it judges at most 24 h of them. Past that it is
    inconclusive without stepping; these walls would be about 10**9
    windows. The frame check still judges every frame, so a frame over
    the budget fails the run, as under INV-7."""
    past = ("run goes on for 999999999.999 s (about 277778 h) after the 2 s warm-up, "
            "more than the 24 h the window check judges at most")
    huge = WARMUP + [1.0] + [999999999.999] * 1000  # the warm-up ends where the first huge frame starts

    def never(*_args):  # were the guard lost, stepping would hang the suite rather than fail it
        raise AssertionError("the window check stepped through a run past 24 h")

    with monkeypatch.context() as patched:
        patched.setattr(floor_check, "_windows", never)
        code, out = run_walls(capsys, tmp_path, huge, "--no-frames")
        assert (code, out["verdict"], out["result"]["windows"]) == (2, "inconclusive", [])
        assert sum(past in s for s in out["summary"]) == 1, out["summary"]
        code, out = run_walls(capsys, tmp_path, huge)
        assert (code, out["verdict"], out["result"]["frames_over_budget"]) == (1, "fail", 1000)
        assert sum(past in s for s in out["summary"]) == 1, out["summary"]

        # With rows dropped too, the verdict gives that reason, and the length has its own sentence.
        dropped = tmp_path / "dropped.csv"
        dropped.write_text(run_text(huge).replace('"rows_dropped":0', '"rows_dropped":1'), encoding="utf-8")
        code, out = run_floor(capsys, dropped, "--no-frames")
        assert (code, out["verdict"]) == (2, "inconclusive")
        assert "dropped 1 row" in out["summary"][0]
        assert any(s.startswith("The " + past) for s in out["summary"]), out["summary"]
        assert sum(past in s for s in out["summary"]) == 1, out["summary"]

    # Exactly 24 h is judged. The windows start each second from 2 s; the last
    # starts at 86401 s and ends at 86402 s, where the run ends.
    code, out = run_walls(capsys, tmp_path, WARMUP + [1.0, 86_400_000.0], "--no-frames")
    assert (code, len(out["result"]["windows"])) == (1, 86_400)
    code, out = run_walls(capsys, tmp_path, WARMUP + [1.0, 86_400_000.001], "--no-frames")
    assert (code, out["result"]["windows"]) == (2, [])


def test_bad_options_are_exit_3(capsys):
    path = str(FIXTURES / "passing-run.csv")
    # Too short a frame and too long a one: each sentence names its own,
    # then the range and floor's hint.
    outside = "outside 0.001 to 1000000000 ms; to judge frames alone, pass --budget-ms and --no-windows"
    too_long = f"--fps 1E-30 gives a frame time of 1.000e+33 ms, {outside}"
    too_short = f"--fps 1E+7 gives a frame time of 1.000e-4 ms, {outside}"
    for flags, words in ((["--fps", "0"], "--fps: '0' must be above zero"),
                         (["--fps", "sixty"], "--fps: 'sixty' is not a number"),
                         (["--fps", "60", "--budget-ms", "16.6667"],
                          "--budget-ms: '16.6667' has more than three decimal places"),
                         (["--fps", "60", "--warmup-s", "-1"], "--warmup-s: '-1' must be 0 or more"),
                         (["--fps", "60", "--allow-frames", "-1"], "--allow-frames: '-1' must be a whole number"),
                         (["--fps", "60", "--allow-frames", "\u0663"],
                          "--allow-frames: '\u0663' must be a whole number"),
                         (["--fps", "60", "--allow-frames", "\u00b2"],
                          "--allow-frames: '\u00b2' must be a whole number"),
                         (["--fps", "60", "--no-windows", "--no-frames"], "--no-windows and --no-frames together"),
                         ([], "the following arguments are required: --fps"),
                         (["--fps", "1e-30"], too_long),
                         (["--fps", "1e7"], too_short),
                         (["--fps", "60", "--budget-ms", "1e30"], "--budget-ms: '1e30' must be below 1000000000"),
                         # 1e-999999 overflows, so no frame time is given; 1e999999
                         # does not, and gives one too short.
                         (["--fps", "1e-999999"], f"--fps 1E-999999 gives a frame time {outside}"),
                         (["--fps", "1e999999"], f"--fps 1E+999999 gives a frame time of 1.000e-999996 ms, {outside}"),
                         # 1000/N underflows to zero here, so again no frame time is given.
                         (["--fps", "1e1000030"], f"--fps 1E+1000030 gives a frame time {outside}"),
                         # An exponent decimal cannot hold is still a number.
                         (["--fps", "1E-99999999999999999999999"],
                          "--fps: '1E-99999999999999999999999' has an exponent too far from zero to work with"),
                         # Not a number, though its exponent is (UT Ants).
                         (["--fps", "Infinitye5"], "--fps: 'Infinitye5' is not a number"),
                         (["--fps", "nane5"], "--fps: 'nane5' is not a number"),
                         (["--fps", "1e"], "--fps: '1e' is not a number"),
                         (["--fps", "1 e99999999999999999999"], "--fps: '1 e99999999999999999999' is not a number"),
                         # 1000/N here is inexact as well as below range (ExperiRays).
                         (["--fps", "3e1000030"], f"--fps 3E+1000030 gives a frame time {outside}"),
                         # An exponent too long for int() is still an exponent (UT Ants).
                         (["--fps", "1e" + "9" * 5000], "has an exponent too far from zero to work with"),
                         (["--fps", "60", "--warmup-s", "1e999999"], "--warmup-s: '1e999999' must be below 1000000000"),
                         (["--fps", "1e7", "--budget-ms", "16"], too_short)):
        assert cli.main(["floor", path, *flags]) == 3, flags
        assert words in capsys.readouterr().err, flags
    # The window check needs 1000/N ms in range; the frame check alone does not.
    assert cli.main(["floor", path, "--fps", "1e7", "--budget-ms", "16", "--no-windows"]) == 0
    # Vestige's second review: even an --fps beyond decimal range.
    capsys.readouterr()
    for given, shown in (("1e-999999", "1E-999999"), ("1e999999", "1E+999999"), ("1e9", "1000000000")):
        assert cli.main(["floor", path, "--fps", given, "--budget-ms", "16", "--no-windows"]) == 0
        assert f"passes the {shown} FPS floor" in capsys.readouterr().out


def test_huge_warmup_is_exit_3(capsys):
    """FLED-0023: a --warmup-s of 1000000000 s or more is exit 3 with a
    sentence, not a traceback; just below it is judged."""
    path = str(FIXTURES / "passing-run.csv")
    for huge in ("1e400", "9" * 5000, "1000000000"):
        assert cli.main(["floor", path, "--fps", "60", "--warmup-s", huge]) == 3, huge[:10]
        err = capsys.readouterr().err
        assert "--warmup-s: '" in err and "' must be below 1000000000" in err, huge[:10]
    code, out = run_floor(capsys, FIXTURES / "passing-run.csv", "--warmup-s", "999999999.999")
    assert (code, out["verdict"]) == (2, "inconclusive")


def test_long_warmup_is_shown_as_given(capsys):
    """FLED-0024: a warm-up of a million seconds or more is shown in full,
    not rounded into exponent form; a short one reads as before."""
    for given, shown in (("999999999", "999999999"), ("1234567.000001", "1234567.000001"),
                         ("100.50", "100.5"), ("0.000001", "0.000001")):
        code, out = run_floor(capsys, FIXTURES / "passing-run.csv", "--warmup-s", given)
        assert any(f"the {shown} s warm-up" in s for s in out["summary"]), (given, out["summary"])


def test_breach_is_exit_3(capsys):
    """§ 6: floor never skips a malformed row; it stops naming the line."""
    code, out = run_floor(capsys, FIXTURES / "zero-wall.csv")
    assert (code, out["verdict"], out["result"]) == (3, "error", {})
    assert "line" in out["summary"][0]


# The whole-codebase review of 2026-12-23.

def test_only_the_stops_own_warning_is_left_to_it(capsys, tmp_path):
    """Frame 10 has no wall and frame 50 is missing. The reason says the
    first, so the second needs its own sentence."""
    lines = run_text([16.0] * 300).splitlines()
    kept = [line for line in lines if ",10,frame,wall," not in line and ",50," not in line]
    path = tmp_path / "run.csv"
    path.write_text("\n".join(kept) + "\n", encoding="utf-8")
    assert cli.main(["floor", str(path), "--fps", "60"]) == 2
    out = capsys.readouterr().out
    assert "Frame 10 has no frame/wall" in out and "no row names frame 50" in out
    assert out.count("frame 10") == 0


def test_a_frame_rate_decimal_cannot_shorten(capsys, tmp_path):
    path = tmp_path / "run.csv"
    path.write_text(run_text([16.0] * 10), encoding="utf-8")
    assert cli.main(["floor", str(path), "--fps", "1e1000000", "--budget-ms", "16.667", "--no-windows"]) == 2
    assert "Traceback" not in "".join(capsys.readouterr())
