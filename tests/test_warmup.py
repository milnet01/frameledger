"""--warmup-s on report, compare, alternate and bisect (FLED-0153, INV-170).

`warmed` builds the run most tests use: 100 frames of 20 ms, which end 2 s
in, whose opaque pass takes `warm` ms, then 120 frames of 16 ms where it
takes `opaque`. The frame numbered 99 ends at exactly 2 s, so a 2 s
warm-up keeps it, as floor does.
"""

import json

import pytest

import cli
import run_files
from alternate_bench import Bench, analyser
from baseline_runs import write_baseline
from compare_runs import HEADER, alike, compare
from scene_files import by_scene, scene
from variant_bench import flags as variant_flags
from variant_bench import variant

LEFT_OUT = "The first 2 s of every run are left out, as --warmup-s asks."


def warmed(warm=10.0, opaque=10.0, number=0, frames=120, change=None, **header):
    """The run described above, started `number` minutes past the hour.
    `change` edits its list of (segment, rows), None being a hole."""
    every = [("view:1", alike(warm, wall=20.0))] * 100 + [("view:1", alike(opaque))] * frames
    if change:
        change(every)
    fields = {**HEADER, "run_id": f"r{number}", "started_utc": f"2026-10-26T12:{number:02d}:00Z", **header}
    return run_files.run_text(fields, every)


def sets(warm=(10.0, 20.0), opaque=(10.0, 10.0), **options):
    """Three old and three new runs, started in turn; each pair gives the
    old runs' value and the new runs'."""
    return tuple([warmed(warm[side], opaque[side], 2 * i + side, **options) for i in range(3)] for side in (0, 1))


def hole(number):
    def change(every):
        every[number] = None
    return change


def no_wall(number):
    def change(every):
        segment, rows = every[number]
        every[number] = (segment, {key: value for key, value in rows.items() if key != ("frame", "wall")})
    return change


def measure(out, name, statistic="median"):
    return next(m for m in out["result"]["measures"] if (m["name"], m["statistic"]) == (name, statistic))


def report(capsys, path, *flags):
    code = cli.main(["report", str(path), *flags, "--json"])
    return code, json.loads(capsys.readouterr().out)


def test_compare_leaves_out_the_warmup(capsys, tmp_path):
    """INV-170: a pass slower in the warm-up alone fails the compare by
    default and passes it with the flag; each run keeps the frame ending
    exactly at 2 s and loses its last, which has no wall."""
    runs = sets(warm=(10.0, 20.0), opaque=(10.0, 10.0), frames=60)
    code, out = compare(capsys, tmp_path, *runs)
    assert (code, out["verdict"], out["result"]["warmup_s"]) == (1, "fail", 0.0)
    assert measure(out, "opaque")["old_frames"] == [160] * 3
    assert LEFT_OUT not in out["summary"]

    code, out = compare(capsys, tmp_path, *runs, "--warmup-s", "2")
    assert (code, out["verdict"], out["result"]["warmup_s"]) == (0, "pass", 2.0)
    assert measure(out, "opaque")["new_frames"] == [60] * 3
    assert [entry["frames"] for run in out["result"]["runs"] for entry in run["noise"]] == [60] * 6
    assert out["summary"][0] == LEFT_OUT


def test_a_slowdown_after_the_warmup_is_found(capsys, tmp_path):
    """INV-170: the flag hides nothing past the warm-up."""
    code, out = compare(capsys, tmp_path, *sets(warm=(20.0, 20.0), opaque=(10.0, 11.0), frames=60), "--warmup-s", "2")
    assert (code, out["verdict"]) == (1, "fail")
    assert measure(out, "opaque")["change"] == 1.0


@pytest.mark.parametrize("spoil, said", [(hole, "is missing"), (no_wall, "has no frame/wall row")])
def test_a_stop_in_the_warmup_is_inconclusive(capsys, tmp_path, spoil, said):
    """INV-170: past a missing frame, or one with no wall, in the warm-up no
    frame can be placed, so too many may be left out. One after it changes
    no other frame kept, and without the flag neither matters."""
    code, out = compare(capsys, tmp_path, *sets(change=spoil(50)), "--warmup-s", "2")
    assert (code, out["verdict"]) == (2, "inconclusive")
    assert any(s.startswith(f"In old-1 frame 50 {said}, so the frames after it cannot be placed in time")
               for s in out["summary"])
    assert any(f"old-1's frame 50 {said}" in s and "inside the warm-up" in s for s in out["summary"])
    for flags, number, frames in ((("--warmup-s", "2"), 150, 119), (("--warmup-s", "2"), 100, 119)):
        code, out = compare(capsys, tmp_path, *sets(warm=(10.0, 10.0), change=spoil(number)), *flags)
        assert (code, out["verdict"]) == (0, "pass")
        assert measure(out, "opaque")["new_frames"] == [frames] * 3
    code, out = compare(capsys, tmp_path, *sets(warm=(10.0, 10.0), change=spoil(50)))
    assert (code, out["verdict"]) == (0, "pass")


def test_a_warmup_longer_than_a_run_is_refused(capsys, tmp_path):
    """INV-170: with no frame left there is nothing to judge: exit 3, the
    file and the fix named, never a pass."""
    code, out = compare(capsys, tmp_path, *sets(), "--warmup-s", "60")
    assert (code, out["verdict"], out["result"]) == (3, "error", {})
    assert "old-1.csv" in out["summary"][0]
    assert "no frame is known to end after the 60 s warm-up" in out["summary"][0]
    assert LEFT_OUT.replace("2 s", "60 s") not in out["summary"]


def test_a_run_cut_short_in_the_warmup_says_so(capsys, tmp_path):
    """INV-170: a run that crashed while it started is told that, not that
    it should have been longer."""
    path = tmp_path / "run.csv"
    text = warmed(frames=0)
    path.write_text(text[:text.index("# frameledger-close")], encoding="utf-8")
    code, out = report(capsys, path, "--warmup-s", "2.5")
    assert (code, out["result"]) == (3, {})
    assert "the file has no close line, so the run did not finish" in out["summary"][0]
    assert "a longer run" not in out["summary"][0]


def test_a_pass_only_in_the_warmup_is_not_a_misspelling(capsys, tmp_path):
    """INV-170: --measure naming a pass that ran only in the warm-up is
    refused as any name no run has, and the warm-up is said."""
    def load(every):
        every[10] = ("view:1", {**every[10][1], ("gpu", "load"): 3.0})
    code, out = compare(capsys, tmp_path, *sets(change=load), "--measure", "gpu/load", "--warmup-s", "2")
    assert (code, out["summary"][0]) == (3, LEFT_OUT)
    assert "No run has gpu/load" in out["summary"][1]


@pytest.mark.parametrize("seconds", ["-1", "1000000000"])
@pytest.mark.parametrize("command", ["report", "compare", "alternate"])
def test_a_warmup_out_of_range_is_refused(capsys, command, seconds):
    """§ 4.24: exit 3, before any file is read."""
    given = ["x.csv"] if command == "report" else []
    assert cli.main([command, *given, f"--warmup-s={seconds}"]) == 3
    assert "--warmup-s" in capsys.readouterr().err


def test_report_leaves_out_the_warmup(capsys, tmp_path):
    """INV-170: report's figures are over the frames kept, and it says how
    many were left out; a change from the warm-up's last frame is no pair."""
    path = tmp_path / "run.csv"
    path.write_text(warmed(warm=20.0, opaque=10.0), encoding="utf-8")
    code, out = report(capsys, path)
    assert (code, out["result"]["warmup_s"]) == (0, 0.0)
    assert not any("left out" in s for s in out["summary"])

    code, out = report(capsys, path, "--warmup-s", "2.02")  # past frame 99, which ends at 2 s
    assert (code, out["result"]["warmup_s"]) == (0, 2.02)
    assert out["summary"][0] == ("102 of 220 frames are left out: --warmup-s 2.02 leaves out each that "
                                 "ended before then, or has no frame/wall to say when it ended.")
    assert "The figures below are over the other 118 frames, in view segments." in out["summary"]
    opaque = next(p for p in out["result"]["passes"] if p["name"] == "opaque")
    assert (opaque["median_ms"], opaque["frames"]) == (10.0, 118)
    assert out["result"]["pacing"][0]["pairs"] == 117
    assert out["result"]["lows"][0]["frames"] == 118


def test_report_says_a_hole_leaves_the_warmup_unsure(capsys, tmp_path):
    path = tmp_path / "run.csv"
    path.write_text(warmed(change=hole(50)), encoding="utf-8")
    code, out = report(capsys, path, "--warmup-s", "2")
    assert code == 0
    assert out["summary"][1].startswith("Frame 50 is missing, so the frames after it cannot be placed in time")


def test_the_graph_keeps_the_runs_times(capsys, tmp_path):
    """§ 4.21's page draws the frames kept where they were in the run."""
    path, page = tmp_path / "run.csv", tmp_path / "page.html"

    def slow(every):
        every[150] = ("view:1", alike(10.0, wall=40.0))
    path.write_text(warmed(change=slow), encoding="utf-8")
    assert cli.main(["report", str(path), "--html", str(page), "--warmup-s", "2.5"]) == 0
    capsys.readouterr()
    assert "slowest frame 40.000 ms, frame 150, at 2.840 s" in page.read_text(encoding="utf-8")


def test_no_graph_past_a_hole_before_the_first_frame_kept(capsys, tmp_path):
    """§ 4.21: a hole among leading generated frames past the warm-up leaves
    no doubt what is cut, yet the frames kept cannot be placed."""
    def lead(every):
        for number in range(105):
            every[number] = ("view:1", {**every[number][1], ("event", "generated"): 1.0})
        every[105] = None
    path, page = tmp_path / "run.csv", tmp_path / "page.html"
    path.write_text(warmed(change=lead), encoding="utf-8")
    code, out = report(capsys, path, "--html", str(page), "--warmup-s", "1")
    assert code == 0 and not any("cannot be placed" in s for s in out["summary"])
    assert "There is no graph: the timeline cannot be built past frame 105." in page.read_text(encoding="utf-8")


def test_a_cut_after_a_frame_left_out_for_its_wall(capsys, tmp_path):
    """§ 4.9's nearest earlier frame may be one left out past the warm-up:
    here it is in another segment, so the cut starts a stretch."""
    def cut(every):
        every[150] = ("view:2", every[150][1])
        no_wall(150)(every)
        every[151] = ("view:1", {**alike(10.0), ("event", "cut"): 1.0})
    path = tmp_path / "run.csv"
    path.write_text(warmed(change=cut), encoding="utf-8")
    _, out = report(capsys, path, "--warmup-s", "2")
    assert not any(w["code"] == "cut_in_stretch" for w in out["warnings"])


def test_a_cut_on_the_first_frame_kept_still_warns(capsys, tmp_path):
    """§ 4.9: a cut is judged against the frame before it, left out or not;
    one inside the warm-up, on frame 50, is not judged."""
    def cut(every):
        every[50] = every[100] = ("view:1", {**alike(10.0), ("event", "cut"): 1.0})
    path = tmp_path / "run.csv"
    path.write_text(warmed(change=cut), encoding="utf-8")
    _, out = report(capsys, path, "--warmup-s", "2.01")
    assert [w["message"].split(" has")[0] for w in out["warnings"] if w["code"] == "cut_in_stretch"] == ["frame 100"]


@pytest.mark.parametrize("all_frames", [False, True])
def test_generated_frames_are_counted_over_the_whole_file(capsys, tmp_path, all_frames):
    """§ 4.20's count is the file's, whatever the warm-up left out."""
    def mark(every):
        for number in range(1, 200, 2):
            every[number] = ("view:1", {**every[number][1], ("event", "generated"): 1.0})
    path = tmp_path / "run.csv"
    path.write_text(warmed(change=mark), encoding="utf-8")
    code, out = report(capsys, path, "--warmup-s", "2", *(["--all-frames"] if all_frames else []))
    assert (code, out["result"]["generated_frames"]) == (0, 100)
    assert out["summary"][0].startswith("100 of 220 frames were generated")


def test_by_scene_leaves_out_the_warmup(capsys, tmp_path):
    """INV-170: every scene's runs, and a run all warm-up is unread, so the
    command is inconclusive."""
    old, new = ([path for name in ("atrium", "cellar")
                 for path in run_files.write_runs(tmp_path / name, label, sets(frames=60, scene=name)[side])]
                for side, label in enumerate(("old", "new")))
    assert by_scene(capsys, old, new)[0] == 1
    code, out = by_scene(capsys, old, new, "--warmup-s", "2")
    assert (code, out["result"]["warmup_s"]) == (0, 2.0)
    assert [scene(out, name)["verdict"] for name in ("atrium", "cellar")] == ["pass", "pass"]
    assert out["summary"][0] == LEFT_OUT

    short = run_files.write_runs(tmp_path, "short", [warmed(number=9, frames=1)])
    code, out = by_scene(capsys, old, [*new, *short], "--warmup-s", "2.5")
    assert (code, len(out["result"]["unread"])) == (2, 1)
    assert "no frame is known to end after the 2.5 s warm-up" in out["result"]["unread"][0]["reason"]

    unsure = run_files.write_runs(tmp_path, "unsure", [warmed(number=9, change=no_wall(50))])
    code, out = by_scene(capsys, old, [*new, *unsure], "--warmup-s", "2")
    assert (code, scene(out, "atrium")["verdict"]) == (2, "inconclusive")
    assert "new-4's frame 50 has no frame/wall row inside the warm-up" in scene(out, "atrium")["reason"]


def test_variants_leave_out_the_warmup(capsys, tmp_path):
    """INV-170: the base's runs and every variant's."""
    base, slow_start = (run_files.write_runs(tmp_path, side, texts)
                        for side, texts in zip(("base", "a"), sets(frames=60), strict=True))
    for flags, code, verdict in (((), 1, "fail"), (("--warmup-s", "2"), 0, "pass")):
        assert cli.main(["compare", *variant_flags(base, {"a": slow_start}), *flags, "--json"]) == code
        out = json.loads(capsys.readouterr().out)
        assert variant(out, "a")["verdict"] == verdict
    assert out["summary"][0] == LEFT_OUT and out["result"]["warmup_s"] == 2.0

    # The slow start on the base's side, which without the flag reads as the variant being faster.
    for flags, verdict in (((), "faster"), (("--warmup-s", "2"), "unchanged")):
        cli.main(["compare", *variant_flags(slow_start, {"a": base}), *flags, "--json"])
        judged = variant(json.loads(capsys.readouterr().out), "a")["compare"]["measures"]
        assert next(m for m in judged if m["name"] == "opaque")["verdict"] == verdict


def test_alternate_leaves_out_the_warmup(tmp_path):
    """INV-170: alternate judges as compare does; its --warmup, whole runs
    thrown away, is another flag."""
    bench = Bench(tmp_path)
    for side, text in zip(("old", "new"), sets(frames=60), strict=True):
        bench.sources[side].write_text(text[0], encoding="utf-8")
    done = analyser(bench.args("--warmup-s", "2", "--warmup", "1", "--json"))
    out = json.loads(done.stdout)
    assert (done.returncode, out["verdict"]) == (0, "pass"), done.stderr
    assert (out["result"]["warmup"], out["result"]["warmup_s"]) == (1, 2.0)
    assert LEFT_OUT in out["summary"]


def test_bisect_leaves_out_the_warmup(capsys, tmp_path):
    """INV-170: a tested commit slow only while it starts is good; one with
    a hole in the warm-up, or no frame after it, is skipped."""
    def bisect(text, *flags):
        paths = run_files.write_runs(tmp_path, "tested", [text])
        code = cli.main(["bisect", "--tested", *paths, "--measure", "gpu/opaque", "--kind", "view",
                         "--bad-above", "15", *flags, "--json"])
        return code, json.loads(capsys.readouterr().out)

    slow_start = warmed(warm=20.0, frames=60)
    assert bisect(slow_start)[0] == 1
    code, out = bisect(slow_start, "--warmup-s", "2")
    assert (code, out["result"]["warmup_s"], out["summary"][0]) == (0, 2.0, LEFT_OUT)
    code, out = bisect(warmed(change=hole(50)), "--warmup-s", "2")
    assert (code, out["result"]["skip_reason"]) == (125, "incomplete")
    code, out = bisect(slow_start, "--warmup-s", "60")
    assert (code, out["result"]["skip_reason"]) == (125, "unreadable")
    assert cli.main(["bisect", "--dry-run", "10", "--measure", "gpu/opaque", "--kind", "view", "--bad-above", "15",
                     "--warmup-s", "2", "--json"]) == 0
    assert LEFT_OUT not in json.loads(capsys.readouterr().out)["summary"]  # no run was read


def test_bisect_references_leave_out_the_warmup(capsys, tmp_path):
    """INV-170: the references are cut as the tested runs are; one with a
    stop in its warm-up stops the bisect."""
    def bisect(good_change=None):
        args = []
        for label, texts in (("tested", [warmed(20.0, 10.0, frames=60)]),
                             ("good", [warmed(20.0, 10.0, i, frames=60, change=good_change) for i in range(3)]),
                             ("bad", [warmed(20.0, 12.0, i, frames=60) for i in range(3)])):
            args += [f"--{label}", *run_files.write_runs(tmp_path, label, texts)]
        code = cli.main(["bisect", *args, "--measure", "gpu/opaque", "--kind", "view", "--warmup-s", "2", "--json"])
        return code, json.loads(capsys.readouterr().out)

    code, out = bisect()
    assert (code, out["result"]["references"]["good_centre"], out["result"]["bad_above"]) == (0, 10.0, 11.0)
    code, out = bisect(no_wall(50))
    assert (code, out["summary"][0]) == (128, LEFT_OUT)
    assert "good-1" in out["summary"][1] and "frame 50 has no frame/wall row" in out["summary"][1]


def test_a_baselines_runs_leave_out_the_warmup(capsys, tmp_path):
    """INV-170: and the sentences come overrides, baseline, warm-up."""
    slow_start, new = sets(warm=(20.0, 10.0), frames=60)
    paths = run_files.write_runs(tmp_path, "base", slow_start)
    kept = write_baseline(tmp_path / "baseline.txt", paths)
    code = cli.main(["compare", "--baseline", kept, "--new", *run_files.write_runs(tmp_path, "new", new),
                     "--override", "scene=a test", "--warmup-s", "2", "--json"])
    out = json.loads(capsys.readouterr().out)
    assert (code, measure(out, "opaque")["verdict"]) == (0, "unchanged")
    assert [s.split(" ")[0] for s in out["summary"][:3]] == ["Overrides", "The", "The"]
    assert "baseline" in out["summary"][1] and out["summary"][2] == LEFT_OUT
