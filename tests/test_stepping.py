"""`compare --varies NAME --step VALUE …` and `alternate`'s form of it: how
cost grows as one setting changes.

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-171 to
INV-175, the rules of § 4.25. Every frame of a run carries the same rows
within a segment, so a measure's per-run value is the value written.
"""

import json
import re

import pytest

import cli
from alternate_bench import Bench, analyser
from compare_runs import run_text as steady_text
from scene_files import Files

GPU = ("--measure", "gpu/x")


def rows(x=5.0, wall=16.0) -> dict:
    frame = {("frame", "wall"): wall, ("frame", "cpu_span"): 8.0, ("frame", "gpu_span"): 12.0, ("cpu", "sim"): 5.0}
    return frame if x is None else {**frame, ("gpu", "x"): x}


def near(x: float) -> list[float]:
    return [x, x + 0.01, x + 0.02]


def step(files: Files, xs: list, wall: float = 16.0, **header) -> list[str]:
    return [files.run("atrium", {"view:1": rows(x, wall)}, **header) for x in xs]


def scales(files: Files, costs: dict[str, float]) -> dict[str, list[str]]:
    """Three runs a render scale, each header holding its scale."""
    return {value: step(files, near(x), render_scale=float(value)) for value, x in costs.items()}


def flags(varies: str, steps: dict[str, list[str]]) -> list[str]:
    args = ["--varies", varies]
    for value, paths in steps.items():
        args += ["--step", value, *paths]
    return args


def stepped(capsys, varies: str, steps: dict[str, list[str]], *more: str) -> tuple[int, dict]:
    code = cli.main(["compare", *flags(varies, steps), *more, "--json"])
    out = json.loads(capsys.readouterr().out)
    assert out["exit_code"] == code
    return code, out


def cells(out: dict, name: str = "x") -> list[dict]:
    return next(m for m in out["result"]["stepped_measures"] if m["name"] == name)["steps"]


# --------------------------------------------------------------------- INV-171

def test_each_step_is_one_compare_with_the_step_before(capsys, tmp_path):
    """INV-171: the values are put in number order, whatever order they
    were given in, and each step's compare is `compare`'s own."""
    steps = scales(Files(tmp_path), {"1": 11.0, "0.5": 5.0, "0.75": 7.0})
    code, out = stepped(capsys, "render_scale", steps, *GPU)
    assert (code, out["verdict"]) == (0, "pass")
    assert [s["value"] for s in out["result"]["steps"]] == [0.5, 0.75, 1.0]
    assert out["result"]["steps"][0]["compare"] is None
    for before, after, place in (("0.5", "0.75", 1), ("0.75", "1", 2)):
        cli.main(["compare", "--old", *steps[before], "--new", *steps[after], "--override", "render_scale=r", *GPU,
                  "--json"])
        plain = re.sub(r"\bnew-(\d+)\b", rf"render_scale_{after}-\1", re.sub(
            r"\bold-(\d+)\b", rf"render_scale_{before}-\1", capsys.readouterr().out))
        wanted = json.loads(plain)["result"]
        del wanted["baseline"], wanted["warmup_s"]  # the command's own keys
        assert out["result"]["steps"][place]["compare"] == wanted


def test_the_figures_of_each_step(capsys, tmp_path):
    """INV-171: the change from the step before, divided by the difference
    in value, and the change from the first step."""
    _, out = stepped(capsys, "render_scale", scales(Files(tmp_path), {"0.5": 5.0, "0.75": 7.0, "1": 11.0}), *GPU)
    first, second, third = cells(out)
    assert first == {"value": 0.5, "centre": 5.01, "spread": 0.02, "from_previous": None, "from_first": None}
    assert (second["centre"], second["from_first"]) == (7.01, 2.0)
    assert second["from_previous"] == {"change": 2.0, "change_pct": 39.92, "cost_per_1": 8.0,
                                       "smallest_change": 0.1503, "verdict": "slower"}
    assert (third["from_previous"]["change"], third["from_previous"]["cost_per_1"], third["from_first"]) == (
        4.0, 16.0, 6.0)


def test_a_cost_per_1_keeps_its_figures_however_small(capsys, tmp_path):
    """INV-171: per pixel, 2 ms over 1 036 800 pixels is not 0."""
    files = Files(tmp_path)
    steps = {str(pixels): step(files, near(x)) for pixels, x in ((1036800, 5.0), (2073600, 7.0), (4147200, 9.0))}
    _, out = stepped(capsys, "pixels", steps, *GPU)
    assert cells(out)[1]["from_previous"]["cost_per_1"] == 1.92901e-06
    cli.main(["compare", *flags("pixels", steps), *GPU])
    text = capsys.readouterr().out
    assert "+1.929e-06" in text
    assert "From pixels 1036800 to 4147200 the gpu/x median in view went from 5.010 to 9.010 ms (+4.000)." in text


def test_a_spread_is_the_steps_own(capsys, tmp_path):
    """INV-171: one wide step does not widen its neighbours' spread, though
    it widens the change each of the two compares would call."""
    files = Files(tmp_path)
    steps = {"1": step(files, near(5.0)), "2": step(files, [9.0, 9.1, 9.3]), "3": step(files, near(12.0))}
    _, out = stepped(capsys, "lights", steps, *GPU)
    assert [c["spread"] for c in cells(out)] == [0.02, 0.3, 0.02]
    assert cells(out)[1]["from_previous"]["smallest_change"] == 0.3


def test_the_opening_sentences_name_five_measures(capsys, tmp_path):
    """§ 4.25's text: the tables show every measure, the sentences five."""
    files = Files(tmp_path)
    names = [f"p{i}" for i in range(6)]
    steps = {str(n): [files.run("atrium", {"view:1": {**rows(), **{("gpu", name): 1.0 + n for name in names}}})
                      for _ in range(3)] for n in (1, 2, 3)}
    _, out = stepped(capsys, "lights", steps, *(word for name in names for word in ("--measure", f"gpu/{name}")))
    assert len(out["result"]["stepped_measures"]) == 6
    assert sum(s.startswith("From lights 1 to 3 ") for s in out["summary"]) == 5
    assert out["summary"][-1] == "The tables show 1 more measure."


def test_a_cheaper_step_costs_less_than_nothing(capsys, tmp_path):
    """INV-171: a level of detail that saves time as it goes up; and -0 is 0."""
    files = Files(tmp_path)
    steps = {"-0": step(files, near(9.0)), "2": step(files, near(5.0)), "4": step(files, near(3.0))}
    code, out = stepped(capsys, "lod", steps, *GPU)
    assert code == 0
    assert [s["name"] for s in out["result"]["steps"]] == ["lod_0", "lod_2", "lod_4"]
    assert [(c["from_previous"]["cost_per_1"], c["from_previous"]["verdict"], c["from_first"])
            for c in cells(out)[1:]] == [(-2.0, "faster", -4.0), (-1.0, "faster", -6.0)]


def test_a_name_at_two_depths(capsys, tmp_path):
    """INV-171: a pass nested in one view and not in another is two
    measures, and every sentence says which it means."""
    files = Files(tmp_path)
    steps = {str(n): [files.run("atrium", {"view:1": rows(5.0 + n),
                                           "view:2": {**rows(None), ("gpu", "outer"): 9.0, ("gpu", "x", 1): nested}})
                      for nested in (1.0, 2.5, 4.0)] for n in (1, 2, 3)}
    _, out = stepped(capsys, "lights", steps, *GPU)
    assert [m["depth"] for m in out["result"]["stepped_measures"]] == [0, 1]
    assert out["result"]["steps"][1]["reason"] == "gpu/x median in view at depth 1 is too noisy to judge"
    said = [s for s in out["summary"] if s.startswith("From lights 1 to 3 ")]
    assert ["at depth 1" in s for s in said] == [False, True]


def test_memory_and_a_minimum_are_stepped_too(capsys, tmp_path):
    """INV-171: a mem measure is in MB, and :min is the best frame."""
    files = Files(tmp_path)
    steps = {str(n): [files.run("atrium", {"view:1": {**rows(5.0 + n), ("mem", "vram"): 100.0 * n}})
                      for _ in range(3)] for n in (1, 2, 4)}
    code, out = stepped(capsys, "lights", steps, "--measure", "mem/vram", "--measure", "gpu/x:min")
    assert code == 0
    memory, least = cells(out, "vram"), cells(out)
    assert [c["from_previous"]["verdict"] for c in memory[1:]] == ["larger", "larger"]
    assert [c["from_previous"]["cost_per_1"] for c in memory[1:]] == [100.0, 100.0]
    assert [c["centre"] for c in least] == [6.0, 7.0, 9.0]
    assert any("mem/vram median in view went from 100.000 to 400.000 MB (+300.000)." in s for s in out["summary"])


# --------------------------------------------------------------------- INV-172

def test_a_dearer_step_is_not_a_failure(capsys, tmp_path):
    """INV-172: every step slower, exit 0; the frame/wall median is judged
    where no --measure is given."""
    files = Files(tmp_path)
    steps = {str(n): step(files, near(5.0), wall=10.0 + n) for n in (1, 2, 4)}
    code, out = stepped(capsys, "lights", steps)
    assert (code, out["verdict"]) == (0, "pass")
    assert [m["name"] for m in out["result"]["stepped_measures"]] == ["wall"]
    assert [c["from_previous"]["verdict"] for c in cells(out, "wall")[1:]] == ["slower", "slower"]
    assert out["result"]["measures_asked"] == []


@pytest.mark.parametrize("name, spoilt, words", [
    ("noisy", {"xs": [5.0, 7.0, 9.0]}, "gpu/x median in view is too noisy to judge"),
    ("load", {"xs": near(7.0), "load": {"start": 0.1, "end": 0.1, "peak": 0.9}}, "a run was taken under load"),
    ("lacking", {"xs": [7.0, 7.01, None]}, "no named measure is in every run (gpu/x)"),
])
def test_a_step_that_cannot_be_judged_is_inconclusive(capsys, tmp_path, name, spoilt, words):
    """INV-172: a noisy pass, load, or a run without the measure: exit 2,
    each step it touches with its reason."""
    files = Files(tmp_path)
    steps = {"0": step(files, near(5.0)), "8": step(files, near(6.0)), "16": step(files, **spoilt)}
    code, out = stepped(capsys, "lights", steps, *GPU)
    assert (code, out["verdict"]) == (2, "inconclusive")
    assert [s["reason"] is None for s in out["result"]["steps"]] == [True, True, False]
    assert words in out["result"]["steps"][2]["reason"]
    assert any(s.startswith("At lights 16: ") for s in out["summary"])
    assert "The result is inconclusive: 1 of the 2 steps after the first was not judged." in out["summary"]
    if name == "load":  # which runs, and by how much
        assert "lights_16-1 was taken under load: load.peak 0.9, above 0.25." in out["summary"]


def test_one_measure_of_two_that_is_noisy_is_said(capsys, tmp_path):
    """INV-172: a compare passes or fails on the measure it can judge; a
    step is judged only when every measure is."""
    files = Files(tmp_path)
    def run(x, y):
        return files.run("atrium", {"view:1": {**rows(x), ("gpu", "y"): y}})
    steps = {str(n): [run(5.0 + n, y) for y in (3.0, 4.0, 5.0)] for n in (1, 2, 3)}
    code, out = stepped(capsys, "lights", steps, *GPU, "--measure", "gpu/y")
    assert code == 2
    assert out["result"]["steps"][1]["reason"] == "gpu/y median in view is too noisy to judge"


def two_passes(files, seconds) -> dict[str, list[str]]:
    """Three steps whose gpu/x rises; `seconds` gives each step's gpu/y,
    None for a run without it."""
    return {str(n): [files.run("atrium", {"view:1": {key: value for key, value in {
        **rows(5.0 + n), ("gpu", "y"): y}.items() if value is not None}}) for y in ys]
        for n, ys in enumerate(seconds, 1)}


def test_a_measure_one_run_lacks_is_said_beside_one_judged(capsys, tmp_path):
    """INV-172: a compare passes over a measure not in every run."""
    steps = two_passes(Files(tmp_path), ([3.0] * 3, [3.0, 3.0, None], [3.0] * 3))
    code, out = stepped(capsys, "lights", steps, *GPU, "--measure", "gpu/y")
    assert code == 2
    assert out["result"]["steps"][1]["reason"] == (
        "gpu/y median in view is not in every run of this step and the one before")


def test_a_measure_one_step_has_is_no_misspelling(capsys, tmp_path):
    """INV-172: a pass only the last step runs is left unjudged; a name no
    run has is refused."""
    steps = two_passes(Files(tmp_path), ([None] * 3, [None] * 3, [3.0] * 3))
    code, out = stepped(capsys, "lights", steps, *GPU, "--measure", "gpu/y")
    assert (code, out["verdict"]) == (2, "inconclusive")
    code, out = stepped(capsys, "lights", steps, *GPU, "--measure", "gpu/z")
    assert (code, out["verdict"]) == (3, "error")
    assert out["result"] == {"named_measures": ["gpu/x", "gpu/z"], "baseline": None, "warmup_s": 0.0}


def test_a_99th_percentile_of_too_few_frames(capsys, tmp_path):
    """INV-172: beside a measure that is judged, as § 4.10's too_few."""
    files = Files(tmp_path)
    steps = {str(n): step(files, near(5.0 + n)) for n in (1, 2, 3)}
    args = [*GPU, "--measure", "frame/cpu_span:p99"]
    code, out = stepped(capsys, "lights", steps, *args)
    assert code == 2
    assert out["result"]["steps"][1]["reason"] == "frame/cpu_span p99 in view is in too few frames to judge"
    cli.main(["compare", *flags("lights", steps), *args])
    assert re.search(r"^ +2 .* too few$", capsys.readouterr().out, re.M)


def test_noise_where_every_kind_is_short(capsys, tmp_path):
    """INV-172: with no long kind beside it, a short one is judged, as in a
    compare (§ 4.10's step 3)."""
    files = Files(tmp_path)
    steps = {str(n): [files.run("atrium", {"load:1": (rows(x), 10)}) for x in (1.0, 5.0, 9.0)] for n in (1, 2, 3)}
    code, _ = stepped(capsys, "lights", steps, *GPU)
    assert code == 2


def test_a_noisy_short_kind_is_passed_over(capsys, tmp_path):
    """INV-172: as in a compare, a kind with under 100 frames beside a long
    one does not make a step inconclusive."""
    files = Files(tmp_path)
    steps = {str(n): [files.run("atrium", {"view:1": rows(5.0 + n), "load:1": (rows(wobble), 10)})
                      for wobble in (1.0, 5.0, 9.0)] for n in (1, 2, 3)}
    code, out = stepped(capsys, "lights", steps, *GPU)
    assert code == 0
    assert any(s.startswith("Some figures in load segments are not known, and are passed over") for s in out["summary"])


def test_a_pass_only_a_short_kind_has_is_not_passed_over(capsys, tmp_path):
    """INV-172: no longer kind answers for it, so its noise is the answer."""
    files = Files(tmp_path)
    steps = {str(n): [files.run("atrium", {"view:1": rows(None), "load:1": (rows(wobble), 10)})
                      for wobble in (1.0, 5.0, 9.0)] for n in (1, 2, 3)}
    code, out = stepped(capsys, "lights", steps, *GPU)
    assert code == 2
    assert out["result"]["steps"][1]["reason"] == "gpu/x median in load is too noisy to judge"


def test_runs_with_no_wall_and_no_measure_named(capsys, tmp_path):
    """INV-172: refused in words that blame no --measure; with one run
    lacking it, the step is not judged."""
    files = Files(tmp_path)
    bare = {key: value for key, value in rows().items() if key != ("frame", "wall")}
    steps = {str(n): [files.run("atrium", {"view:1": bare}) for _ in range(3)] for n in (1, 2, 3)}
    code, out = stepped(capsys, "lights", steps)
    assert (code, out["verdict"]) == (3, "error")
    assert out["summary"][-1].startswith("No run has a frame/wall, which is judged without --measure")
    steps = {str(n): step(files, near(5.0)) for n in (1, 2, 3)}
    steps["3"][2] = files.run("atrium", {"view:1": bare})
    code, out = stepped(capsys, "lights", steps)
    assert code == 2
    assert "frame/wall median in view is not in every run" in out["result"]["steps"][2]["reason"]
    for paths in steps.values():  # one run a step lacks it: some run has it, so it is no refusal
        paths[2] = files.run("atrium", {"view:1": bare})
    assert stepped(capsys, "lights", steps)[0] == 2


def test_a_pass_the_first_step_lacks(capsys, tmp_path):
    """INV-172: no lights, no light pass. The later steps still have their
    figures, and nothing is worked out from the absent one."""
    files = Files(tmp_path)
    steps = {"0": step(files, [None] * 3), "8": step(files, near(5.0)), "16": step(files, near(6.0))}
    code, out = stepped(capsys, "lights", steps, *GPU)
    assert code == 2
    none, eight, sixteen = cells(out)
    assert (none["centre"], none["spread"]) == (None, None)
    assert (eight["centre"], eight["from_previous"], eight["from_first"]) == (5.01, None, None)
    assert (sixteen["from_previous"]["change"], sixteen["from_first"]) == (1.0, None)
    cli.main(["compare", *flags("lights", steps), *GPU])
    text = capsys.readouterr().out
    assert re.search(r"^ +8 .* not judged$", text, re.M)
    assert eight["spread"] != eight["centre"]
    row = re.search(r"^ +8 .*$", text, re.M).group().split()
    assert row[:3] == ["8", "5.010", f"{eight['spread']:.3f}"]


# --------------------------------------------------------------------- INV-173

def test_a_header_field_is_checked_as_a_number(capsys, tmp_path):
    """INV-173: 0.50 matches a header's 0.5 (DOOM Ants), needs no
    --override, and names the runs 0.5."""
    files = Files(tmp_path)
    steps = scales(files, {"0.50": 5.0, "0.75": 6.0, "1.0": 7.0})
    code, out = stepped(capsys, "render_scale", steps, *GPU)
    assert (code, out["result"]["in_header"]) == (0, True)
    assert [s["name"] for s in out["result"]["steps"]] == ["render_scale_0.5", "render_scale_0.75", "render_scale_1"]
    assert [o["field"] for o in out["overrides"]] == ["render_scale"]


@pytest.mark.parametrize("varies, last, words", [
    ("render_scale", {"render_scale": 0.9}, "render_scale_3-1's header says render_scale is 0.9, not the 3"),
    ("frames_in_flight", {}, "frames_in_flight_3-1's header does not hold frames_in_flight"),
    ("resolution", {}, "--varies resolution is a header field that is not a number"),
    ("vsync", {}, "--varies vsync is a header field that is not a number"),
])
def test_a_header_that_disagrees_is_refused(capsys, tmp_path, varies, last, words):
    files = Files(tmp_path)
    own = {"render_scale": lambda n: {"render_scale": n}, "frames_in_flight": lambda n: {"frames_in_flight": n}}
    steps = {str(n): step(files, near(5.0), **own.get(varies, lambda n: {})(n)) for n in (1, 2)}
    steps["3"] = step(files, near(5.0), **last)
    code, out = stepped(capsys, varies, steps, *GPU)
    assert (code, out["result"]) == (3, {})
    assert words in out["summary"][0]


def test_a_field_only_the_later_steps_hold_is_refused(capsys, tmp_path):
    """The first step lacking it is as much a disagreement as the last."""
    files = Files(tmp_path)
    steps = {"1": step(files, near(5.0))}
    steps.update({str(n): step(files, near(5.0), frames_in_flight=n) for n in (2, 3)})
    code, out = stepped(capsys, "frames_in_flight", steps, *GPU)
    assert (code, out["result"]) == (3, {}), out
    assert "frames_in_flight_2-1's header holds frames_in_flight, unlike the runs' before it" in out["summary"][0]


def test_a_long_header_value_can_be_named(capsys, tmp_path):
    """INV-173: two thirds as a double writes it, against the nine places
    --step takes."""
    files = Files(tmp_path)
    steps = scales(files, {"0.5": 5.0, "1": 7.0})
    steps["0.666666667"] = step(files, near(6.0), render_scale=0.6666666666666666)
    code, _ = stepped(capsys, "render_scale", steps, *GPU)
    assert code == 0


def test_nothing_is_worked_out_across_a_refused_step(capsys, tmp_path):
    """INV-173: 1 to 2 and 3 to 4 compare, 2 to 3 is refused. Each keeps its
    own figures, no change spans the refusal, and a noisy step beside it is
    counted and said too."""
    files = Files(tmp_path)
    steps = {"1": step(files, near(5.0), tier="low"), "2": step(files, near(6.0), tier="low"),
             "3": step(files, near(7.0), tier="high"), "4": step(files, [6.0, 8.0, 10.0], tier="high")}
    code, out = stepped(capsys, "lights", steps, *GPU)
    assert (code, out["verdict"]) == (3, "error")
    assert [c["from_first"] for c in cells(out)] == [None, 1.0, None, None]
    assert [c["centre"] for c in cells(out)] == [5.01, 6.01, 7.01, 8.0]
    assert not any(s.startswith("From lights") for s in out["summary"])
    assert "The steps cannot be compared: 2 of the 3 steps after the first were not judged." in out["summary"]
    assert [s[:12] for s in out["summary"] if s.startswith("At lights")] == ["At lights 3:", "At lights 4:"]


def test_a_header_that_does_not_know_the_setting_is_refused(capsys, tmp_path):
    """INV-173: a listed field holds a stand-in, which may equal the step's
    value by chance."""
    files = Files(tmp_path)
    steps = scales(files, {"0.5": 5.0, "0.75": 6.0})
    steps["1"] = step(files, near(7.0), render_scale=1.0, unknown=["render_scale"])
    code, out = stepped(capsys, "render_scale", steps, *GPU)
    assert code == 3
    assert "render_scale_1-1's header says render_scale is unknown" in out["summary"][0]


def test_a_label_is_said_to_be_unchecked(capsys, tmp_path):
    files = Files(tmp_path)
    _, out = stepped(capsys, "lights", {n: step(files, near(5.0)) for n in ("0", "8", "16")}, *GPU)
    assert out["result"]["in_header"] is False
    assert "No run's header holds it, so the values are as typed, not checked." in out["summary"][0]


def test_other_fields_that_differ_need_an_override(capsys, tmp_path):
    """INV-173: a label's steps can be scenes of their own (Vestige). They
    are refused, and with --override judged, each field and reason named."""
    files = Files(tmp_path)
    steps = {str(n): [files.run(f"crowd{n}", {"view:1": rows(x)}) for x in near(5.0 + n)] for n in (8, 16, 32)}
    code, out = stepped(capsys, "characters", steps, *GPU)
    assert (code, out["verdict"]) == (3, "error")
    assert "scene differs" in out["result"]["steps"][1]["reason"]
    assert stepped(capsys, "characters", steps)[1]["result"]["steps"][1]["reason"] == (
        out["result"]["steps"][1]["reason"])  # the same without --measure
    code, out = stepped(capsys, "characters", steps, *GPU, "--override", "scene=a scene a count",
                        "--override", "tier=never differs")
    assert code == 0
    assert 'scene may differ ("a scene a count")' in out["summary"][0]
    assert [w["message"] for w in out["warnings"] if w["code"] == "override_unused"] == [
        "--override tier was given, but every run has the same value"]


# --------------------------------------------------------------------- INV-174

def test_an_override_used_by_one_step_is_not_unused(capsys, tmp_path):
    files = Files(tmp_path)
    steps = {n: step(files, near(5.0)) for n in ("0", "8")}
    steps["16"] = step(files, near(5.0), tier="high")
    code, out = stepped(capsys, "lights", steps, *GPU, "--override", "tier=only the last names it")
    assert code == 0
    assert "override_unused" not in [w["code"] for w in out["warnings"]]


def test_the_warm_up_and_generated_frames_are_left_out(capsys, tmp_path):
    """§ 4.24 and § 4.20 hold for every step: a pass dear only in the first
    2 s, and one dear only on generated frames."""
    files = Files(tmp_path)
    made = {**rows(50.0), ("event", "generated"): 1.0}
    def runs(x):
        return [files.run("atrium", {"load:1": (rows(40.0, wall=20.0), 100), "view:1": (rows(x), 120),
                                     "view:2": (made, 200)}) for _ in range(3)]
    steps = {str(n): runs(5.0 + n) for n in (1, 2, 3)}
    code, out = stepped(capsys, "lights", steps, *GPU, "--warmup-s", "2.01")
    assert (code, out["result"]["warmup_s"]) == (0, 2.01)
    assert [m["segment_kind"] for m in out["result"]["stepped_measures"]] == ["view"]
    assert [c["centre"] for c in cells(out)] == [6.0, 7.0, 8.0]
    assert "The first 2.01 s of every run are left out, as --warmup-s asks." in out["summary"]
    assert sum("frames were generated" in s for s in out["summary"]) == 9
    _, out = stepped(capsys, "lights", steps, *GPU, "--all-frames")
    view = next(m for m in out["result"]["stepped_measures"] if m["segment_kind"] == "view")
    assert view["steps"][0]["centre"] == 50.0


def test_vsync_is_warned_of_where_the_wall_is_judged(capsys, tmp_path):
    """INV-174: vsync hides a cost in frame/wall, never in a pass (UT Ants)."""
    files = Files(tmp_path)
    steps = {n: step(files, near(5.0), vsync=True) for n in ("0", "8", "16")}
    _, out = stepped(capsys, "lights", steps)
    assert [w["code"] for w in out["warnings"]].count("vsync_on") == 1
    _, out = stepped(capsys, "lights", steps, *GPU)
    assert "vsync_on" not in [w["code"] for w in out["warnings"]]


def test_a_warning_about_a_shared_step_is_given_once(capsys, tmp_path):
    """INV-174: the middle step's runs are in two compares."""
    files = Files(tmp_path)
    steps = {n: step(files, near(5.0), build_type="debug") for n in ("0", "8", "16")}
    _, out = stepped(capsys, "lights", steps, *GPU)
    debug = [w["message"].split(":")[0] for w in out["warnings"] if w["code"] == "debug_build"]
    assert sorted(debug) == sorted(f"lights_{n}-{i}" for n in ("0", "8", "16") for i in (1, 2, 3))


def test_steps_taken_as_blocks_are_named(capsys, tmp_path):
    """INV-174: lights 0 and 8 ran in turn; 16 ran after both."""
    files = Files(tmp_path)
    def at(minutes):
        return [files.run("atrium", {"view:1": rows()}, minute=m) for m in minutes]
    _, out = stepped(capsys, "lights", {"0": at((0, 2, 4)), "8": at((1, 3, 5)), "16": at((6, 7, 8))}, *GPU)
    assert [w["message"].split(":")[0] for w in out["warnings"] if w["code"] == "not_interleaved"] == [
        "lights_8 and lights_16"]


# --------------------------------------------------------------------- INV-175

F3 = ["f1", "f2", "f3"]  # never read: a setup error stops first
THREE = ["--step", "1", *F3, "--step", "2", *F3, "--step", "3", *F3]
SETUP_ERRORS = [
    (["--step", "1", *F3], "--step needs --varies NAME"),
    (["--varies", "lights"], "--varies has 0 --step values; it needs at least 3"),
    (["--varies", "lights", *THREE[:10]], "--varies has 2 --step values; it needs at least 3"),
    (["--varies", "lights", *THREE, "--step", "1.0", *F3], "--step 1 is given twice"),
    (["--varies", "lights", *THREE, "--step", "4", "f1", "f2"], "--step 4 has 2 runs; each needs at least 3"),
    (["--varies", "lights", *THREE, "--step"], "--step needs a value"),
    (["--varies", "lights", *THREE, "--step", "high", *F3], "--step 'high' is not a number"),
    (["--varies", "lights", *THREE, "--step", "-1", *F3], "--step '-1' must be 0 or more"),
    (["--varies", "lights", *THREE, "--step", "0.0000000001", *F3], "more than 9 decimal places"),
    (["--varies", "Render Scale", *THREE], "--varies 'Render Scale' is not a setting's name"),
    *((["--varies", "lights", *THREE, *clash], f"{clash[0]} cannot be given with them") for clash in (
        ["--old", *F3], ["--new", *F3], ["--base", *F3], ["--variant", "a", *F3],
        ["--baseline", "b"], ["--baseline", ""], ["--by-scene"])),
]


@pytest.mark.parametrize("args, words", SETUP_ERRORS, ids=[words[:50] for _, words in SETUP_ERRORS])
def test_setup_errors(capsys, args, words):
    """INV-175: exit 3 before any file is read, nothing on standard output."""
    assert cli.main(["compare", *args]) == 3
    captured = capsys.readouterr()
    assert captured.out == ""
    assert words in captured.err


def step_bench(tmp_path) -> tuple[Bench, list[str]]:
    bench = Bench(tmp_path)
    args = ["alternate", "--varies", "lights", "--out", str(bench.out), "--runs", "3"]
    for value, opaque in (("16", 12.0), ("0", 10.0), ("8", 11.0)):
        source = tmp_path / f"lights_{value}-source.csv"
        source.write_text(steady_text({("frame", "wall"): 16.0, ("frame", "cpu_span"): 8.0,
                                       ("frame", "gpu_span"): 14.0, ("gpu", "opaque"): opaque}), encoding="utf-8")
        bench.sources[f"lights_{value}"] = source
        args += ["--step", value, bench.command(f"lights_{value}")]
    return bench, args


def test_alternate_runs_the_steps_forwards_then_backwards(tmp_path):
    """INV-175: so a steady drift does not land on the last step."""
    bench, args = step_bench(tmp_path)
    done = analyser([*args, "--measure", "gpu/opaque", "--json"])
    assert done.returncode == 0, done.stderr
    up = ["lights_0", "lights_8", "lights_16"]
    assert bench.order() == [*up, *reversed(up), *up]
    assert bench.files() == sorted(f"{side}-{i}.csv" for side in up for i in (1, 2, 3))
    out = json.loads(done.stdout)
    assert [c["centre"] for c in cells(out, "opaque")] == [10.0, 11.0, 12.0]
    assert list(out["result"]["commands"]) == up


def test_alternate_names_the_step_whose_command_has_no_place_for_a_file(capsys, tmp_path):
    _, args = step_bench(tmp_path)
    assert cli.main([a.replace(" {run}", "") if "lights_8" in a else a for a in args]) == 3
    assert "--step 8 must hold {run}" in capsys.readouterr().err
