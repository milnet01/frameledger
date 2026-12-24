"""Generated frames (FLED-0075): an import marks them, and every command
judges the application's frames unless --all-frames is given.

Invariants INV-119 to INV-121 from docs/specs/FLED-0001-run-file-format.md
§ 5, the rules of § 4.4's event/generated, § 4.18's FrameType and
§ 4.20. Each run is built here as text.
"""

import json

import pytest

import cli
import floor_check
import generated
import ledger
import run_files
import warmup
from floor_runs import HEADER
from alternate_bench import Bench, analyser, without_added
from variant_bench import VariantBench, variant
from presentmon_captures import COLUMNS, capture_text, imported, row, values

APPLICATION_FRAMES = 600  # 10 s at 60 a second, so floor has windows after its 2 s warm-up
GENERATED_FRAMES = APPLICATION_FRAMES  # run_text puts one after each application frame
APPLICATION_CPU_SPAN = 5.0  # run_text's frame/cpu_span on an application frame


def run_text(run_id: str, marked: bool = True, missing_wall: int | None = None, mark: str = "1.000") -> str:
    """The application renders every 16.666 ms and a generated frame comes
    half-way, so every wall is 8.333 ms. Even frames are the application's,
    `frame/cpu_span` 5.000 and a pass `cpu/sim` 4.000; odd frames are
    generated, `frame/cpu_span` 0.000, carrying `event/generated` when
    `marked`. The last frame, a generated one, has no wall, nor has frame
    `missing_wall`."""
    header = HEADER.replace('"run_id":"f1"', f'"run_id":"{run_id}"')
    lines = [header, ledger.COLUMNS]
    count = APPLICATION_FRAMES + GENERATED_FRAMES
    for frame in range(count):
        generated = frame % 2 == 1
        lines.append(f"{run_id},,{frame},frame,cpu_span,0,{0 if generated else APPLICATION_CPU_SPAN:.3f}")
        if frame != count - 1 and frame != missing_wall:
            lines.append(f"{run_id},,{frame},frame,wall,0,8.333")
        if generated and marked:
            lines.append(f"{run_id},,{frame},event,generated,0,{mark}")
        if not generated:
            lines.append(f"{run_id},,{frame},cpu,sim,0,4.000")
    lines.append(f'# frameledger-close {{"rows_dropped":0,"frames":{count}}}')
    return "\n".join(lines) + "\n"


def write(tmp_path, name: str, **options) -> str:
    path = tmp_path / name
    path.write_text(run_text(name.removesuffix(".csv"), **options), encoding="utf-8")
    return str(path)


def command(capsys, *args: str) -> tuple[int, dict]:
    code = cli.main([*args, "--json"])
    return code, json.loads(capsys.readouterr().out)


def sets(tmp_path) -> tuple[list[str], list[str]]:
    """Three runs with event/generated and three without, rows otherwise the same."""
    marked = [write(tmp_path, f"marked{i}.csv") for i in range(1, 4)]
    plain = [write(tmp_path, f"plain{i}.csv", marked=False) for i in range(1, 4)]
    return marked, plain


def left_out(name: str = "") -> str:
    opening = f"{name}: " if name else ""
    return (f"{opening}{GENERATED_FRAMES} of {APPLICATION_FRAMES + GENERATED_FRAMES} frames were generated, "
            "not rendered by the application, and are left out; --all-frames counts them.")


def counted(name: str = "") -> str:
    opening = f"{name}: " if name else ""
    return (f"{opening}{GENERATED_FRAMES} of {APPLICATION_FRAMES + GENERATED_FRAMES} frames were generated, "
            "not rendered by the application, and are counted, as --all-frames asks.")


def only_generated_text() -> str:
    """A run of 300 frames, every one generated: no application frame to judge."""
    lines = [HEADER, ledger.COLUMNS, *(f"f1,,{frame},frame,cpu_span,0,1.000\nf1,,{frame},frame,wall,0,8.000\n"
                                       f"f1,,{frame},event,generated,0,1.000" for frame in range(300))]
    return "\n".join([*lines, '# frameledger-close {"rows_dropped":0,"frames":300}']) + "\n"


NO_APPLICATION_FRAME = ("every one of its 300 frames was generated, so there is no application frame to judge; "
                        "--all-frames counts them")


def budgets(tmp_path) -> str:
    path = tmp_path / "budgets.csv"
    path.write_text('# frameledger-budget {"schema":1}\ncategory,name,kind,depth,statistic,limit_ms\n'
                    "cpu,cpu_remainder,*,,median,0.500\n", encoding="utf-8")
    return str(path)


def centres(out: dict, name: str) -> tuple[float, float]:
    """The old and new centres of frame/`name`'s median."""
    entry = next(m for m in out["result"]["measures"]
                 if (m["category"], m["name"], m["statistic"]) == ("frame", name, "median"))
    return entry["old_centre"], entry["new_centre"]


# INV-119

def test_import_marks_generated_frames(capsys, tmp_path):
    kinds = ["Application", "AMD AFMF"] * 4 + ["Something New"]
    presents = [row(FrameType=kind) for kind in kinds]
    code, out, _ = imported(capsys, tmp_path, capture_text(presents, [*COLUMNS, "FrameType"]))
    assert code == 0
    run = ledger.read(tmp_path / "run.csv")
    marked = values(run, "generated", "event")
    assert marked == {frame: 1000 for frame, kind in enumerate(kinds) if kind != "Application"}
    assert set(run.frames) == set(range(len(kinds)))  # a generated row is kept, not dropped
    assert out["result"]["import"]["generated"] == {"AMD AFMF": 4, "Something New": 1}
    assert "5 were generated (AMD AFMF 4, Something New 1)." in out["summary"]

    code, out, _ = imported(capsys, tmp_path, capture_text(presents))  # no FrameType column
    assert code == 0
    assert values(ledger.read(tmp_path / "run.csv"), "generated", "event") == {}
    assert out["result"]["import"]["generated"] is None
    assert "The capture has no FrameType column, so every frame is read as the application's." in out["summary"]

    code, out, _ = imported(capsys, tmp_path, capture_text([row(FrameType="Application")] * 3, [*COLUMNS, "FrameType"]))
    assert code == 0  # every frame the application's: an empty count, not null
    assert out["result"]["import"]["generated"] == {}
    assert not any("generated (" in sentence for sentence in out["summary"])


# INV-120

def test_application_frames_are_judged(capsys, tmp_path):
    marked, plain = sets(tmp_path)

    code, out = command(capsys, "floor", marked[0], "--fps", "100")
    assert code == 1  # the application renders 60 a second
    assert not all(window["pass"] for window in out["result"]["windows"])
    assert out["summary"][0] == left_out()
    assert (out["result"]["generated_frames"], out["result"]["all_frames"]) == (600, False)

    code, out = command(capsys, "survey", marked[0], "--budget-ms", "10")
    assert code == 1
    assert out["summary"][0] == left_out(marked[0])
    assert (out["result"]["runs"][0]["generated_frames"], out["result"]["all_frames"]) == (600, False)

    code, out = command(capsys, "report", marked[0])
    wall = next(f for f in out["result"]["frame_times"] if f["name"] == "wall")
    assert (wall["median_ms"], wall["frames"]) == (16.666, APPLICATION_FRAMES - 1)  # the last has no wall
    assert out["summary"][0] == left_out()

    code, out = command(capsys, "budget", marked[0], "--budgets", budgets(tmp_path))
    assert code == 1  # a remainder of 1.000 on every application frame
    assert out["summary"][0] == left_out()

    code, out = command(capsys, "compare", "--old", *marked, "--new", *plain, "--measure", "frame/cpu_span")
    old, new = centres(out, "cpu_span")
    assert old == 5.0 and new < old
    assert left_out("old-1") in out["summary"] and not any("new-1:" in s for s in out["summary"])
    assert [r["generated_frames"] for r in out["result"]["runs"]] == [600, 600, 600, 0, 0, 0]
    assert out["result"]["all_frames"] is False

    code, out = command(capsys, "bisect", "--tested", *marked, "--measure", "frame/cpu_span", "--unsegmented",
                        "--bad-above", "2.5")
    assert code == 1  # 5.000, above 2.5
    assert left_out("tested-1") in out["summary"]

    # Without the mark, every frame is the application's: the --all-frames answers.
    for path in plain:
        assert command(capsys, "floor", path, "--fps", "100")[0] == 0
        assert command(capsys, "survey", path, "--budget-ms", "10")[0] == 0


def test_all_frames_counts_every_frame(capsys, tmp_path):
    marked, plain = sets(tmp_path)
    for path in (marked[0], plain[0]):
        assert command(capsys, "floor", path, "--fps", "100", "--all-frames")[0] == 0
        assert command(capsys, "survey", path, "--budget-ms", "10", "--all-frames")[0] == 0
        assert command(capsys, "budget", path, "--budgets", budgets(tmp_path), "--all-frames")[0] == 0

    code, out = command(capsys, "floor", marked[0], "--fps", "100", "--all-frames")
    assert out["summary"][0] == counted()
    assert (out["result"]["generated_frames"], out["result"]["all_frames"]) == (600, True)
    code, out = command(capsys, "floor", plain[0], "--fps", "100", "--all-frames")
    assert not any("generated" in s for s in out["summary"])  # no mark, nothing said
    assert (out["result"]["generated_frames"], out["result"]["all_frames"]) == (0, True)

    code, out = command(capsys, "report", marked[0], "--all-frames")
    wall = next(f for f in out["result"]["frame_times"] if f["name"] == "wall")
    assert (wall["median_ms"], wall["frames"]) == (8.333, 2 * APPLICATION_FRAMES - 1)

    code, out = command(capsys, "compare", "--old", *marked, "--new", *plain, "--measure", "frame/cpu_span",
                        "--all-frames")
    old, new = centres(out, "cpu_span")
    assert old == new
    assert counted("old-1") in out["summary"]
    assert out["result"]["all_frames"] is True

    code, out = command(capsys, "bisect", "--tested", *marked, "--measure", "frame/cpu_span", "--unsegmented",
                        "--bad-above", "2.5", "--all-frames")
    assert code == 0  # the generated frames' 0.000 brings the median down
    assert counted("tested-1") in out["summary"]


# INV-121

def test_a_missing_generated_wall(capsys, tmp_path):
    whole = write(tmp_path, "whole.csv")
    holed = write(tmp_path, "holed.csv", missing_wall=301)  # a generated frame mid-run
    assert command(capsys, "floor", whole, "--fps", "50")[0] == 0
    code, out = command(capsys, "floor", holed, "--fps", "50")
    assert code == 2  # frame 300 has no wall, so the frames after it cannot be placed in time
    assert "Frame 300 has no frame/wall row, so the frames after it cannot be placed in time." in out["summary"]


def test_the_mark_is_one(capsys, tmp_path):
    assert command(capsys, "check", write(tmp_path, "one.csv"))[0] == 0
    code, out = command(capsys, "check", write(tmp_path, "two.csv", mark="2.000"))
    assert code == 1
    breach = out["result"]["files"][0]["breaches"][0]
    assert "event/generated" in breach["message"] and breach["line"] > 2


def test_no_application_frame(capsys, tmp_path):
    path = tmp_path / "all.csv"
    path.write_text(only_generated_text())
    code, out = command(capsys, "floor", str(path), "--fps", "60")
    assert code == 3
    assert "every one of its 300 frames was generated" in out["summary"][0]
    assert command(capsys, "floor", str(path), "--fps", "60", "--warmup-s", "0", "--all-frames")[0] == 0
    old, new = (run_files.write_runs(tmp_path, side, [only_generated_text()] * 3) for side in ("old", "new"))
    code, out = command(capsys, "compare", "--by-scene", "--old", *old, "--new", *new)
    assert {u["reason"] for u in out["result"]["unread"]} == {NO_APPLICATION_FRAME}


def test_every_generated_frames_wall_is_added(capsys, tmp_path):
    """Two generated frames follow each application frame, as in 3x frame
    generation: the application's wall is all three, 24.999 ms."""
    count = 3 * 400
    lines = [HEADER, ledger.COLUMNS]
    for frame in range(count):
        lines.append(f"f1,,{frame},frame,cpu_span,0,1.000")
        if frame != count - 1:
            lines.append(f"f1,,{frame},frame,wall,0,8.333")
        if frame % 3:
            lines.append(f"f1,,{frame},event,generated,0,1.000")
    path = tmp_path / "three.csv"
    path.write_text("\n".join([*lines, f'# frameledger-close {{"rows_dropped":0,"frames":{count}}}']) + "\n",
                    encoding="utf-8")
    code, out = command(capsys, "report", str(path))
    assert next(f for f in out["result"]["frame_times"] if f["name"] == "wall")["median_ms"] == 24.999
    assert command(capsys, "floor", str(path), "--fps", "60")[0] == 1


def test_a_hole_among_generated_frames(capsys, tmp_path):
    """Frame 2 is missing between two generated frames, so frame 0's wall,
    which runs to the next application frame, is not known."""
    lines = [HEADER, ledger.COLUMNS]
    for frame, generated_frame in ((0, False), (1, True), (3, True), (4, False), (5, False)):
        lines.append(f"f1,,{frame},frame,cpu_span,0,1.000")
        lines.append(f"f1,,{frame},frame,wall,0,5.000")
        if generated_frame:
            lines.append(f"f1,,{frame},event,generated,0,1.000")
    path = tmp_path / "holed.csv"
    path.write_text("\n".join([*lines, '# frameledger-close {"rows_dropped":0,"frames":6}']) + "\n")
    run = generated.read(str(path), all_frames=False)
    assert ("frame", "wall") not in run.frames[0]  # never 10.000 or 15.000
    assert run.frames[4][("frame", "wall")].thousandths == 5000


def test_a_hole_after_the_last_application_frame(capsys, tmp_path):
    """Frame 400 is generated, frame 399 is missing and may have been the
    slow one, so the run cannot pass. With frame 399 there it does."""
    lines = [HEADER, ledger.COLUMNS]
    for frame in range(401):
        lines.append(f"f1,,{frame},frame,cpu_span,0,1.000")
        if frame != 400:
            lines.append(f"f1,,{frame},frame,wall,0,8.000")
        if frame >= 399:
            lines.append(f"f1,,{frame},event,generated,0,1.000")
    whole = tmp_path / "whole.csv"
    whole.write_text("\n".join([*lines, '# frameledger-close {"rows_dropped":0,"frames":401}']) + "\n")
    holed = tmp_path / "holed.csv"
    kept = [line for line in lines if not line.startswith("f1,,399,")]
    holed.write_text("\n".join([*kept, '# frameledger-close {"rows_dropped":0,"frames":400}']) + "\n")
    assert command(capsys, "floor", str(whole), "--fps", "60", "--warmup-s", "1")[0] == 0
    code, out = command(capsys, "floor", str(holed), "--fps", "60", "--warmup-s", "1")
    assert code == 2
    assert any(s.startswith("Frame 399 is missing") for s in out["summary"]), out["summary"]
    # The last application frame, left out with the warm-up as it has no wall, is no hole.
    kept_run = warmup.without(generated.read(str(whole), all_frames=False), 1_000_000)
    assert max(kept_run.frames) == 397 and floor_check.timeline(kept_run)[2] is None
    # Frame 399 still is one, past frame 398, which the warm-up left out.
    kept_run = warmup.without(generated.read(str(holed), all_frames=False), 1_000_000)
    assert floor_check.timeline(kept_run)[2] == ledger.Stop(399, ledger.MISSING)


def leading_run(tmp_path, name: str, missing_wall: int | None = None) -> str:
    """Ten generated frames of 100 ms, a second before the first
    application frame, which takes 50 ms; then 16 ms frames."""
    lines = [HEADER, ledger.COLUMNS]
    walls = [100.0] * 10 + [50.0] + [16.0] * 200
    for frame, wall in enumerate(walls):
        lines.append(f"f1,,{frame},frame,cpu_span,0,1.000")
        if frame != missing_wall and frame != len(walls) - 1:
            lines.append(f"f1,,{frame},frame,wall,0,{wall:.3f}")
        if frame < 10:
            lines.append(f"f1,,{frame},event,generated,0,1.000")
    path = tmp_path / name
    path.write_text("\n".join([*lines, f'# frameledger-close {{"rows_dropped":0,"frames":{len(walls)}}}']) + "\n")
    return str(path)


def test_generated_frames_before_the_first(capsys, tmp_path):
    # Their second moves the timeline, so the 50 ms frame ends after a 1 s warm-up and is judged.
    path = leading_run(tmp_path, "leading.csv")
    code, out = command(capsys, "floor", path, "--fps", "60", "--warmup-s", "1", "--no-windows")
    assert code == 1 and out["result"]["frames_over_budget"] == 1
    assert out["summary"][0].startswith("10 of 211 frames were generated")
    # A wall missing among them leaves the start unknown: the 50 ms frame cannot be placed after the warm-up.
    code, out = command(capsys, "floor", leading_run(tmp_path, "unknown.csv", missing_wall=3), "--fps", "60",
                        "--warmup-s", "1", "--no-windows")
    assert code == 2
    assert "Frame 3 has no frame/wall row, so the frames after it cannot be placed in time." in out["summary"]


def test_generated_rows_are_not_read(capsys, tmp_path):
    # Pacing pairs application frames across the generated one between them.
    code, out = command(capsys, "report", write(tmp_path, "marked.csv"))
    assert [p["pairs"] for p in out["result"]["pacing"]] == [APPLICATION_FRAMES - 2]
    # A generated frame's segment and events are not read.
    text = run_text("seg").replace("seg,,1,frame,cpu_span", "seg,load:1,1,frame,cpu_span")
    path = tmp_path / "seg.csv"
    path.write_text(text.replace("seg,,1,event,generated",
                                 "seg,load:1,1,event,cut,0,1.000\nseg,load:1,1,event,generated"))
    code, out = command(capsys, "report", str(path))
    assert {f["segment_kind"] for f in out["result"]["frame_times"]} == {None}
    assert [p["pairs"] for p in out["result"]["pacing"]] == [APPLICATION_FRAMES - 2]  # its cut breaks no pair


def test_every_command_refuses_no_application_frame(capsys, tmp_path):
    path = tmp_path / "all.csv"
    path.write_text(only_generated_text())
    good = [write(tmp_path, f"good{i}.csv") for i in range(1, 4)]
    budget_file = budgets(tmp_path)
    for args in (["report", str(path)], ["budget", str(path), "--budgets", budget_file],
                 ["compare", "--old", str(path), *good[1:], "--new", *good]):
        code, out = command(capsys, *args)
        assert code == 3 and "--all-frames counts them" in out["summary"][-1], args
    code, out = command(capsys, "survey", str(path), "--fps", "60")
    assert out["result"]["runs"][0]["verdict"] == "unjudged"
    bisect = ["bisect", "--measure", "frame/cpu_span", "--unsegmented"]
    code, out = command(capsys, *bisect, "--tested", str(path), "--bad-above", "1")
    assert (code, out["result"]["skip_reason"]) == (125, "unreadable"), out["summary"]
    assert "no application frame to judge" in out["summary"][0], out["summary"]
    code, out = command(capsys, *bisect, "--tested", good[0], "--good", str(path), *good[1:], "--bad", *good)
    # Every run's note also says "--all-frames counts them", so the refusal is found by its own words.
    assert code == 128
    assert any("good-1 is a broken reference file" in s and "no application frame to judge" in s
               for s in out["summary"]), out["summary"]


def test_all_frames_by_scene_and_by_variant(capsys, tmp_path):
    marked, plain = sets(tmp_path)
    for args in (["--by-scene", "--old", *marked, "--new", *plain], ["--base", *marked, "--variant", "v", *plain]):
        code, out = command(capsys, "compare", *args, "--measure", "frame/cpu_span")
        assert any(s.endswith(left_out("base-1" if "--base" in args else "old-1")) for s in out["summary"]), args
        code, out = command(capsys, "compare", *args, "--measure", "frame/cpu_span", "--all-frames")
        assert any(s.endswith(counted("base-1" if "--base" in args else "old-1")) for s in out["summary"]), args
        assert out["result"]["all_frames"] is True


OLD_NEW, BASE_VARIANT = "old and new", "base and variant"  # alternate's two forms
SIDES = {OLD_NEW: ("old", "new"), BASE_VARIANT: ("base", "v")}  # v: the one variant
RUNS_A_SIDE = 3  # the --runs that Bench.args and VariantBench.args pass


def generated_bench(tmp_path) -> VariantBench:
    """A bench whose old and new sources both hold marked generated frames,
    replacing Bench's runs, whose new build is slower. The variant form's
    sides, base and v, run the same two sources."""
    bench = VariantBench(tmp_path)
    for side in ("old", "new"):
        bench.sources[side].write_text(run_text(side), encoding="utf-8")
    bench.sources |= {"base": bench.sources["old"], "v": bench.sources["new"]}
    return bench


def judged(result: dict, form: str) -> tuple[list[dict], dict, list[bool]]:
    """From a result of `form`: its runs, frame/cpu_span's median, and every
    all_frames it holds (the variant form's own and its variant's compare's)."""
    if form == OLD_NEW:
        runs, measures, flags = result["runs"], result["measures"], [result["all_frames"]]
        median = next((m for m in measures
                       if (m["category"], m["name"], m["statistic"]) == ("frame", "cpu_span", "median")), None)
        assert median is not None, measures
        return runs, median, flags
    only = result["variants"][0]
    return only["compare"]["runs"], only["measure"], [result["all_frames"], only["compare"]["all_frames"]]


@pytest.mark.parametrize("all_frames", [False, True])
@pytest.mark.parametrize("form", [OLD_NEW, BASE_VARIANT])
def test_alternate_on_generated_frames(tmp_path, form, all_frames):
    """FLED-0078: both of alternate's engines write runs holding marked
    generated frames, and alternate judges them as compare judges the same
    files: each side's generated frames left out or, with --all-frames,
    counted, and each timed run's § 4.20 sentence among the summary's
    opening ones. A
    warm-up run is never judged, so it gets no sentence.

    alternate hands its files to the code compare runs, so the equality
    with compare checks only what alternate adds; the frame counts and
    centres are what catch a break in the code the two share."""
    bench = generated_bench(tmp_path)
    flags = ["--measure", "frame/cpu_span", *(["--all-frames"] if all_frames else []), "--json"]
    first, second = SIDES[form]
    # Bench.args, called past VariantBench's own, gives the old and new form.
    args = Bench.args(bench, *flags) if form == OLD_NEW else bench.args(*flags, sides=SIDES[form])
    done = analyser([*args, "--warmup", "1"])
    assert done.returncode == 0, done.stderr  # both sides run the same frames
    out = json.loads(done.stdout)
    assert out["command"] == "alternate" and out["result"]["stopped"] is None

    said = counted if all_frames else left_out
    names = [f"{side}-{n}" for side in (first, second) for n in range(1, RUNS_A_SIDE + 1)]
    # The sentences open the summary, after only --measure's own.
    assert out["summary"][0] == "Judging only frame/cpu_span.", out["summary"]
    opening = out["summary"][1:1 + len(names)]
    assert sorted(opening) == sorted(said(name) for name in names), out["summary"]
    assert not any("warmup" in s for s in out["summary"]), out["summary"]

    runs, median, all_frames_said = judged(out["result"], form)
    assert all(flag is all_frames for flag in all_frames_said), all_frames_said
    assert [r["generated_frames"] for r in runs] == [GENERATED_FRAMES] * len(names)
    frames = APPLICATION_FRAMES + GENERATED_FRAMES if all_frames else APPLICATION_FRAMES
    assert median["old_frames"] == median["new_frames"] == [frames] * RUNS_A_SIDE
    assert median["old_centre"] == median["new_centre"]
    if all_frames:
        # Each run is half 0.000, half APPLICATION_CPU_SPAN: the median takes the lower middle.
        assert median["old_centre"] == 0.0
    else:
        assert median["old_centre"] == APPLICATION_CPU_SPAN

    paths = {side: [str(bench.out / f"{side}-{n}.csv") for n in range(1, RUNS_A_SIDE + 1)]
             for side in (first, second)}
    sides = (["--old", *paths["old"], "--new", *paths["new"]] if form == OLD_NEW
             else ["--base", *paths["base"], "--variant", "v", *paths["v"]])
    compared = analyser(["compare", *sides, *flags])
    assert compared.returncode == 0
    assert without_added(out) == without_added(json.loads(compared.stdout))


@pytest.mark.parametrize("all_frames", [False, True])
def test_alternate_variant_of_only_generated_frames(tmp_path, all_frames):
    """FLED-0078 (ExperiRays): alternate names its run files itself, so a
    variant whose every frame is generated is left unjudged with § 4.20's
    reason, where compare --base stops on a file error; with --all-frames it
    is judged. Variant v, beside it, is judged either way."""
    bench = generated_bench(tmp_path)
    bench.sources["g"] = tmp_path / "g-source.csv"
    bench.sources["g"].write_text(only_generated_text(), encoding="utf-8")
    done = analyser(bench.args("--json", *(["--all-frames"] if all_frames else []), sides=("base", "v", "g")))
    if all_frames:
        assert done.returncode in (0, 1), done.stdout + done.stderr  # g judged, pass or fail
    else:
        assert done.returncode == 2, done.stdout + done.stderr  # 2: a variant unjudged
    out = json.loads(done.stdout)
    assert variant(out, "v")["verdict"] == "pass"
    only_generated = variant(out, "g")
    if all_frames:
        assert only_generated["verdict"] != "unjudged" and only_generated["reason"] is None, only_generated
    else:
        assert only_generated["verdict"] == "unjudged"
        assert str(only_generated["reason"]).endswith(NO_APPLICATION_FRAME), only_generated["reason"]


def test_an_empty_run(capsys, tmp_path):
    """A header and a close line with no frame between: judged as nothing,
    never a crash, and never a pass that a frame rate or budget held."""
    path = tmp_path / "empty.csv"
    path.write_text("\n".join([HEADER, ledger.COLUMNS, '# frameledger-close {"rows_dropped":0,"frames":0}']) + "\n")
    for args, exit_code in ((["floor", str(path), "--fps", "60"], 2),
                            (["floor", str(path), "--fps", "60", "--warmup-s", "0", "--no-windows"], 2),
                            (["survey", str(path), "--fps", "60"], 2),
                            (["budget", str(path), "--budgets", budgets(tmp_path)], 2),
                            (["budget", str(path), "--budgets", budgets(tmp_path), "--warmup-s", "1"], 2),
                            (["report", str(path)], 0)):
        code = cli.main([*args, "--json"])
        assert "Traceback" not in capsys.readouterr().err and code == exit_code, args


# The whole-codebase review of 2026-12-23.

def test_a_frame_left_with_no_row(capsys, tmp_path):
    """Frame 0 has a wall alone, and the generated frame after it has none,
    so frame 0's is unknown and nothing of it is left."""
    lines = [HEADER, ledger.COLUMNS, "f1,,0,frame,wall,0,5.000", "f1,,1,frame,cpu_span,0,1.000",
             "f1,,1,event,generated,0,1.000", "f1,,2,frame,cpu_span,0,1.000",
             '# frameledger-close {"rows_dropped":1,"frames":3}']
    path = tmp_path / "bare.csv"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert cli.main(["check", str(path)]) == 0
    capsys.readouterr()
    assert command(capsys, "report", str(path))[0] == 0


def test_an_imports_slow_frame_names_no_pass(capsys, tmp_path):
    """§ 4.18: with no passes, a remainder is the whole span. report already
    names none, and floor and survey must agree."""
    path = tmp_path / "run.csv"
    path.write_text(run_text("p1").replace('"tool":{"name":"bench"', '"tool":{"name":"PresentMon"')
                    .replace(",cpu,sim,", ",cpu,cpu_other,"), encoding="utf-8")
    _, floor = command(capsys, "floor", str(path), "--fps", "120", "--budget-ms", "10")
    _, survey = command(capsys, "survey", str(path), "--budget-ms", "10")
    assert {f["top_pass"] for f in floor["result"]["slow_frames"]} == {None}
    assert survey["result"]["runs"][0]["slowest_over"]["top_pass"] is None
