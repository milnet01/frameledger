"""The `explain` command: the rows that grew on a run's slow frames.

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-158 to
INV-162 (§ 4.23). INV-165 to INV-167 too. Each test builds a small run: steady 16 ms
frames in one segment unless it says otherwise, and the frames a test is
about. Most runs are shorter than the default warm-up, so `explained` and
`text` turn it off.
"""

import json

import pytest
from run_files import run_text
from schema_samples import HEADER

import cli

SEGMENT = "view:1"
STEADY = {("frame", "wall"): 16.0, ("frame", "cpu_span"): 8.0, ("frame", "gpu_span"): 12.0,
          ("cpu", "sim"): 5.0, ("gpu", "opaque"): 10.0}


def frame(wall: float = 16.0, extra: dict | None = None, segment: str = SEGMENT) -> tuple[str, dict]:
    """One frame: STEADY's rows with this wall, then `extra`'s, keyed
    (category, name) or (category, name, depth); a None value drops a row."""
    rows = {**STEADY, ("frame", "wall"): wall, **(extra or {})}
    return segment, {key: value for key, value in rows.items() if value is not None}


def steady(count: int, **changed) -> list:
    """`count` steady frames, then a last one, which run_text writes with no
    wall; `changed` replaces frame fN with the frame given."""
    frames = [frame() for _ in range(count)] + [frame()]
    for key, value in changed.items():
        frames[int(key[1:])] = value
    return frames


def put(tmp_path, frames, name="run.csv", dropped=0, **header) -> str:
    path = tmp_path / name
    path.write_text(run_text({**HEADER, "run_id": "r", **header}, frames, dropped=dropped), encoding="utf-8")
    return str(path)


def _no_warmup(flags) -> tuple:
    return flags if "--warmup-s" in flags else (*flags, "--warmup-s", "0")


def explained(capsys, path, *flags):
    code = cli.main(["explain", path, *_no_warmup(flags), "--json"])
    out = json.loads(capsys.readouterr().out)
    assert out["exit_code"] == code
    return code, out


def text(capsys, path, *flags) -> str:
    assert cli.main(["explain", path, *_no_warmup(flags)]) == 0
    return capsys.readouterr().out


def by_frame(out) -> dict:
    return {entry["frame"]: entry for entry in out["result"]["frames"]}


# ------------------------------------------------------------------ INV-158

def test_neighbours_clipped_at_segment_edge(tmp_path, capsys):
    """INV-158: neighbours are in the frame's own segment, so a segment's
    edge, like the run's, leaves fewer."""
    frames = [frame(segment="spot:1") for _ in range(20)] + [frame() for _ in range(41)]
    frames[10] = frame(40.0, segment="spot:1")
    frames[25] = frame(40.0)
    code, out = explained(capsys, put(tmp_path, frames))
    assert code == 0
    found = by_frame(out)
    assert found[25]["neighbours"] == 5 + 30  # 20 to 24 before, 26 to 55 after
    assert found[10]["neighbours"] == 10 + 9  # 0 to 9 before; 11 to 19 after, the rest another segment's
    assert (found[25]["segment"], found[10]["segment"]) == ("view:1", "spot:1")


def test_cut_frames_are_not_neighbours(tmp_path, capsys):
    """INV-158: a frame holding event/cut, and one with no wall, is no
    neighbour; a cut frame is still judged itself."""
    cut = {("event", "cut"): 1.0}
    frames = steady(80, f40=frame(40.0), f38=frame(40.0, cut), f45=frame(16.0, cut),
                    f42=frame(None))
    code, out = explained(capsys, put(tmp_path, frames))
    found = by_frame(out)
    assert found[40]["neighbours"] == 60 - 3
    assert 38 in found


def test_too_few_neighbours(tmp_path, capsys):
    """INV-158: a frame with fewer than 10 neighbours is not explained, and
    is counted whatever --top or --frame asks; exactly 10 is enough."""
    frames = [frame(segment="spot:1") for _ in range(10)] + [frame() for _ in range(12)]
    frames[15] = frame(40.0)
    path = put(tmp_path, frames)
    code, out = explained(capsys, path, "--top", "1")
    assert code == 0
    assert out["result"]["too_few_neighbours"] == 10
    assert [(e["frame"], e["neighbours"]) for e in out["result"]["frames"]] == [(15, 10)]
    code, out = explained(capsys, path, "--frame", "3")
    assert (code, out["result"]["frames"], out["result"]["too_few_neighbours"]) == (0, [], 10)
    assert "Frame 3 has 9 neighbours, fewer than 10, so it is not explained." in out["summary"]


# ------------------------------------------------------------------ INV-159

@pytest.mark.parametrize("wall, slow", [(24.0, 0), (24.001, 1)])
def test_one_and_a_half_times_is_not_slow(tmp_path, capsys, wall, slow):
    """INV-159: slow is strictly over 1.5 times the neighbours' median; no
    slow frame is still exit 0."""
    code, out = explained(capsys, put(tmp_path, steady(61, f30=frame(wall))))
    assert (code, out["verdict"], out["result"]["slow_frames"]) == (0, "none", slow)
    assert [e["excess_ms"] for e in out["result"]["frames"]] == ([8.001] if slow else [])


def test_even_count_median(tmp_path, capsys):
    """INV-159: an even count's median is its lower middle (stats.median),
    never the mean of the two middles: 10 neighbours, five at 10 ms and
    five at 20, give 10."""
    frames = [frame(10.0) for _ in range(5)] + [frame(20.0) for _ in range(5)] + [frame(16.0), frame()]
    code, out = explained(capsys, put(tmp_path, frames), "--frame", "10")
    entry = out["result"]["frames"][0]
    assert (entry["neighbours"], entry["median_ms"], entry["excess_ms"]) == (10, 10.0, 6.0)


def test_ties_and_top(tmp_path, capsys):
    """INV-159: the slow frames by excess, largest first, a tie to the lower
    frame number; slow_frames counts them all."""
    path = put(tmp_path, steady(81, f50=frame(40.0), f35=frame(50.0), f20=frame(40.0)))
    code, out = explained(capsys, path, "--top", "2")
    assert [e["frame"] for e in out["result"]["frames"]] == [35, 20]
    assert (out["result"]["slow_frames"], out["result"]["top"], out["result"]["frame"]) == (3, 2, None)
    code, out = explained(capsys, path)
    assert [e["frame"] for e in out["result"]["frames"]] == [35, 20, 50]
    assert out["result"]["top"] == 10


# ------------------------------------------------------------------ INV-160

def rows_of(out, key="rows") -> dict:
    return {f"{r['category']}/{r['name']}": r for r in out["result"]["frames"][0][key]}


def test_missing_row_counts_zero(tmp_path, capsys):
    """INV-160: a neighbour lacking a row counts 0, so a pass on a timer,
    here on every fourth frame, shows its whole time; an ms row is listed
    from 0.100 ms of growth."""
    frames = steady(61)
    for number in range(0, 61, 4):
        frames[number] = frame(extra={("gpu", "bloom"): 3.0})
    frames[30] = frame(30.0, {("gpu", "bloom"): 3.0, ("gpu", "opaque"): 10.1, ("cpu", "sim"): 5.099})
    code, out = explained(capsys, put(tmp_path, frames), "--frame", "30")
    listed = rows_of(out)
    assert listed["gpu/bloom"] == {"category": "gpu", "name": "bloom", "depth": 0, "parent": None,
                                   "value": 3.0, "median": 0.0, "growth": 3.0}
    assert listed["gpu/opaque"]["growth"] == 0.1
    assert "cpu/sim" not in listed
    assert list(listed)[0] == "gpu/bloom"


def test_no_gpu_result_is_not_zero(tmp_path, capsys):
    """INV-160 with INV-5: a neighbour with no gpu_span is left out of the
    gpu rows' medians, never counted as 0 ms."""
    no_gpu = frame(extra={("frame", "gpu_span"): None, ("gpu", "opaque"): None})
    frames = steady(61, f30=frame(30.0))
    for number in range(1, 61, 2):
        frames[number] = no_gpu
    code, out = explained(capsys, put(tmp_path, frames), "--frame", "30")
    assert out["result"]["frames"][0]["neighbours"] == 60
    assert not any(name.startswith("gpu/") for name in rows_of(out))


def test_parent_by_file_order(tmp_path, capsys):
    """INV-160: a row's parent is the nearest earlier row of its category,
    in file order, at a depth one less; with none, null."""
    slow = {("frame", "wall"): 30.0, ("frame", "cpu_span"): 8.0, ("frame", "gpu_span"): 12.0,
            ("cpu", "early", 1): 1.0, ("cpu", "sim"): 5.0, ("gpu", "shadows"): 1.0, ("gpu", "cascade0", 1): 1.0,
            ("gpu", "opaque"): 10.0, ("gpu", "decals", 1): 1.0, ("gpu", "blend", 2): 1.0}
    code, out = explained(capsys, put(tmp_path, steady(61, f30=(SEGMENT, slow))), "--frame", "30")
    parents = {name: (r["depth"], r["parent"]) for name, r in rows_of(out).items()}
    assert parents["gpu/cascade0"] == (1, "shadows")
    assert parents["gpu/decals"] == (1, "opaque")
    assert parents["gpu/blend"] == (2, "decals")
    assert parents["cpu/early"] == (1, None)
    assert parents["gpu/shadows"] == (0, None)


def test_ext_rows_apart(tmp_path, capsys):
    """INV-160: an ext row is listed when it grew at all, in its own unit, in
    ext_rows and never among the ms rows."""
    ext = {("ext.vestige", "draws"): 100.0, ("ext.vestige", "tris"): 9000.0}
    frames = [frame(extra=ext) for _ in range(62)]
    frames[30] = frame(30.0, {("ext.vestige", "draws"): 100.05, ("ext.vestige", "tris"): 9000.0,
                              ("gpu", "opaque"): 10.05})
    code, out = explained(capsys, put(tmp_path, frames), "--frame", "30")
    assert list(rows_of(out, "ext_rows")) == ["ext.vestige/draws"]
    assert rows_of(out, "ext_rows")["ext.vestige/draws"]["growth"] == pytest.approx(0.05)
    assert not any(name.startswith("ext.") or name == "gpu/opaque" for name in rows_of(out))


# ------------------------------------------------------------------ INV-161

def test_of_which_chain(tmp_path, capsys):
    """INV-161: under a depth-0 row the text names the deepest row reached
    by stepping to the child that grew most, while it holds more than half
    of the depth-0 row's growth; a child holding half or less is not."""
    slow = {("frame", "wall"): 30.0, ("frame", "cpu_span"): 8.0, ("frame", "gpu_span"): 12.0,
            ("cpu", "sim"): 5.0, ("gpu", "shadows"): 6.0, ("gpu", "cascade3", 1): 5.0, ("gpu", "cull", 2): 2.8,
            ("gpu", "cascade0", 1): 1.0, ("gpu", "opaque"): 14.0, ("gpu", "sky", 1): 2.0}
    out = text(capsys, put(tmp_path, steady(61, f30=(SEGMENT, slow))), "--frame", "30")
    assert "gpu/shadows +6.000 (of which gpu/cascade3 +5.000)" in out
    assert "(of which gpu/cascade3 +5.000), gpu/opaque +4.000; " in out
    assert "; 3 more rows in --json." in out


def test_text_names_five_depth_0_rows(tmp_path, capsys):
    """INV-161: the text names at most five depth-0 rows, and counts the
    rows the JSON holds beyond them."""
    extra = {("gpu", f"pass{n}"): float(n) for n in range(1, 8)}
    out = text(capsys, put(tmp_path, steady(61, f30=frame(30.0, extra))), "--frame", "30")
    line = next(line for line in out.splitlines() if line.startswith("Frame 30 "))
    assert "gpu/pass7 +7.000, gpu/pass6 +6.000, gpu/pass5 +5.000, gpu/pass4 +4.000, gpu/pass3 +3.000; " in line
    assert "gpu/pass2" not in line
    assert line.endswith("; 2 more rows in --json.")
    assert line.startswith("Frame 30 in view:1 took 30.000 ms, against a median of 16.000 ms over 60 neighbours: ")


def test_no_depth_0_row_grew(tmp_path, capsys):
    """INV-161: with no depth-0 row grown the text says no single row shows
    where the excess went, and never that no row grew when a nested one
    did; a frame no slower than its neighbours has no excess to place
    (UT Ants, 2026-12-22)."""
    frames = steady(81, f30=frame(51.1), f60=frame(40.0, {("gpu", "decals", 1): 2.0}))
    path = put(tmp_path, frames)
    none = "no depth-0 row compared grew by 0.100 ms or more"
    out = text(capsys, path)
    assert f"{none}, so no single row shows where its extra 35.100 ms went; at least 35.100 ms of the extra " in out
    assert f"{none}, so no single row shows where its extra 24.000 ms went; at least 24.000 ms of the extra " in out
    assert "; 1 more row in --json." in out
    assert f"{none}." in text(capsys, path, "--frame", "10")


def test_events_on_frame_and_before(tmp_path, capsys):
    """INV-161: every event row on the frame and on the frame numbered one
    less, apart, cut included; none from the frame after, nor across a hole."""
    on = {("event", "cut"): 1.0, ("event", "shader_compile"): 2.0, ("event", "fog_bake"): 1.0}
    frames = steady(81, f30=frame(30.0, on), f29=frame(extra={("event", "tic"): 2.0}),
                    f31=frame(extra={("event", "tic"): 1.0}), f50=frame(40.0))
    frames[49] = None
    path = put(tmp_path, frames)
    code, out = explained(capsys, path)
    found = by_frame(out)
    assert found[30]["events"] == [{"name": "cut", "value": 1.0}, {"name": "shader_compile", "value": 2.0},
                                   {"name": "fog_bake", "value": 1.0}]
    assert found[30]["events_before"] == [{"name": "tic", "value": 2.0}]
    assert found[50]["events_before"] == []
    assert "; events: cut 1, shader_compile 2, fog_bake 1; on the frame before: tic 2" in text(capsys, path)


# ------------------------------------------------------------------ INV-162

@pytest.mark.parametrize("flags", [["--top", "3", "--frame", "5"], ["--top", "10", "--frame", "5"],
                                   ["--top", "0"], ["--top", "1001"], ["--top", "2.5"], ["--frame", "-1"],
                                   ["--frame", "999"], ["--frame", "61"]])
def test_frame_and_top_refusals(tmp_path, capsys, flags):
    """INV-162: --top and --frame together, --top outside 1 to 1000, and a
    --frame naming no frame or one with no wall are exit 3, printing
    nothing on standard output."""
    path = put(tmp_path, steady(61, f30=frame(30.0)))
    assert cli.main(["explain", path, *flags, "--json"]) == cli.ERROR
    assert capsys.readouterr().out == ""


def test_generated_frame_and_unread_file(tmp_path, capsys):
    """INV-162: --frame naming a generated frame is refused unless
    --all-frames reads it; a file that cannot be read is § 4.8's error
    result, as report's."""
    frames = steady(61, f30=frame(30.0), f5=frame(extra={("event", "generated"): 1.0}))
    path = put(tmp_path, frames)
    assert cli.main(["explain", path, "--frame", "5", "--json"]) == cli.ERROR
    captured = capsys.readouterr()
    assert (captured.out, "--all-frames reads it" in captured.err) == ("", True)
    code, out = explained(capsys, path, "--frame", "5", "--all-frames")
    assert (code, out["result"]["frame"], out["result"]["all_frames"]) == (0, 5, True)
    code, out = explained(capsys, str(tmp_path / "missing.csv"))
    assert (code, out["verdict"], out["result"]) == (3, "error", {})


def test_frame_explains_a_fast_frame(tmp_path, capsys):
    """INV-162: --frame explains its frame whatever its time; the counts are
    still the whole run's."""
    code, out = explained(capsys, put(tmp_path, steady(61, f30=frame(30.0))), "--frame", "10")
    assert code == 0
    assert [(e["frame"], e["excess_ms"]) for e in out["result"]["frames"]] == [(10, 0.0)]
    assert (out["result"]["top"], out["result"]["frame"], out["result"]["slow_frames"]) == (None, 10, 1)


def test_wall_unknown_under_generated_reading(tmp_path, capsys):
    """INV-162: an application frame whose wall § 4.20's reading leaves
    unknown is refused with that reason, not as a frame the file writes no
    wall for; --all-frames reads it as written (review-code, 2026-12-17)."""
    gap = frame(extra={("event", "generated"): 1.0, ("frame", "wall"): None})
    path = put(tmp_path, steady(61, f30=frame(30.0), f5=gap))
    assert cli.main(["explain", path, "--frame", "4", "--json"]) == cli.ERROR
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "no frame/wall row" not in captured.err and "--all-frames" in captured.err
    code, out = explained(capsys, path, "--frame", "4", "--all-frames")
    assert (code, out["result"]["frame"]) == (0, 4)


def test_waits_are_depth_0(tmp_path, capsys):
    """INV-160: a wait is at depth 0 with no parent, whatever depth it is
    written at, so the text names it among the depth-0 rows (review-code,
    2026-12-17)."""
    path = put(tmp_path, steady(61, f30=frame(40.0, {("frame", "fence_wait", 1): 20.0})))
    code, out = explained(capsys, path)
    rows = {(r["category"], r["name"]): r for r in by_frame(out)[30]["rows"]}
    assert (rows[("frame", "fence_wait")]["depth"], rows[("frame", "fence_wait")]["parent"]) == (0, None)
    assert "frame/fence_wait +20.000" in text(capsys, path)


# ------------------------------------------------------------------ INV-165

def test_warmup_leaves_out_start_up_frames(tmp_path, capsys):
    """INV-165: --top ranks no slow frame ending inside the warm-up, 2 s by
    default, counts them, and says how to rank them (Vestige, 2026-12-22)."""
    path = put(tmp_path, steady(200, f0=frame(90.0), f1=frame(80.0), f150=frame(40.0)))
    assert cli.main(["explain", path, "--json"]) == 0
    result = json.loads(capsys.readouterr().out)["result"]
    assert [e["frame"] for e in result["frames"]] == [150]
    assert (result["warmup_s"], result["slow_frames"], result["slow_in_warmup"]) == (2.0, 3, 2)
    assert "2 slow frames ended inside the 2 s warm-up and are left out; --warmup-s 0 ranks them too." \
        in " ".join(text(capsys, path, "--warmup-s", "2").split())
    code, out = explained(capsys, path)
    assert [e["frame"] for e in out["result"]["frames"]] == [0, 1, 150]
    assert (out["result"]["warmup_s"], out["result"]["slow_in_warmup"]) == (0.0, 0)
    assert "warm-up" not in " ".join(out["summary"])


@pytest.mark.parametrize("warmup, left_out", [("0.499", 0), ("0.504", 0), ("0.505", 1)])
def test_a_frame_ending_as_the_warmup_does_is_ranked(tmp_path, capsys, warmup, left_out):
    """INV-165: as floor's, a frame ending exactly at the warm-up's end is
    past it. Frame 29 ends at 29 x 16 + 40 = 504 ms."""
    path = put(tmp_path, steady(61, f29=frame(40.0)))
    code, out = explained(capsys, path, "--warmup-s", warmup)
    assert (out["result"]["slow_in_warmup"], len(out["result"]["frames"])) == (left_out, 1 - left_out)


def test_a_frame_past_a_hole_is_ranked(tmp_path, capsys):
    """INV-165: past a missing frame the timeline is too early by an unknown
    time, so no frame there is said to have ended in the warm-up
    (review-code, 2026-12-23)."""
    frames = steady(199, f5=frame(40.0), f150=frame(50.0))
    frames[20:140] = [None] * 120
    code, out = explained(capsys, put(tmp_path, frames), "--warmup-s", "2")
    assert ([e["frame"] for e in out["result"]["frames"]], out["result"]["slow_in_warmup"]) == ([150], 1)


@pytest.mark.parametrize("slow, flags, said", [
    ((0, 150), (), "The one slow frame after it follows."),
    ((0, 150, 160), (), "Of those after it, the 2 furthest over their neighbours' median follow, furthest first."),
    ((0, 150, 160), ("--top", "1"), "Of those after it, the one furthest over its neighbours' median follows."),
    ((150,), (), "It follows."),
    ((150, 160), ("--top", "1"), "The one furthest over its neighbours' median follows."),
    ((0,), (), "1 slow frame ended inside the 2 s warm-up and is left out; --warmup-s 0 ranks it too."),
])
def test_the_text_says_which_frames_follow(tmp_path, capsys, slow, flags, said):
    """INV-165: never that a frame left out follows."""
    path = put(tmp_path, steady(199, **{f"f{n}": frame(40.0 + n / 10) for n in slow}))
    code, out = explained(capsys, path, *flags, "--warmup-s", "2")
    before = [s for s in out["summary"] if not s.startswith("Frame ")]
    assert before[-1] == said


def test_frame_explains_one_in_the_warmup(tmp_path, capsys):
    """INV-165: --frame explains a frame inside the warm-up, and a warm-up
    frame is still a neighbour."""
    path = put(tmp_path, steady(61, f5=frame(40.0)))
    code, out = explained(capsys, path, "--frame", "5", "--warmup-s", "2")
    assert [(e["frame"], e["neighbours"]) for e in out["result"]["frames"]] == [(5, 35)]
    assert out["result"]["slow_in_warmup"] == 1
    assert not any("left out" in s for s in out["summary"])


# ------------------------------------------------------------------ INV-166

def gpu(span: float, shadows: float) -> dict:
    return {("frame", "gpu_span"): span, ("gpu", "shadows"): shadows}


WAITED = {("frame", "fence_wait"): 20.0}


def test_gpu_work_of_the_frames_before(tmp_path, capsys):
    """INV-166: with a grown wait, each earlier frame a wait may reach whose
    gpu_span grew is named with its own rows, nearest first (DOOM Ants,
    UT Ants, 2026-12-22)."""
    frames = steady(61, f30=frame(40.0, WAITED), f29=frame(extra={**gpu(42.0, 30.0), ("cpu", "sim"): 9.0}),
                    f28=frame(extra=gpu(20.0, 8.0)), f27=frame(extra=gpu(50.0, 38.0)))
    path = put(tmp_path, frames)
    code, out = explained(capsys, path)
    before = by_frame(out)[30]["gpu_before"]
    assert [(b["frame"], b["frames_before"], b["gpu_span"], b["median"], b["growth"]) for b in before] == \
        [(29, 1, 42.0, 12.0, 30.0), (28, 2, 20.0, 12.0, 8.0)]
    assert [(r["name"], r["growth"]) for r in before[0]["rows"]] == [("shadows", 30.0)]
    assert ("; GPU work that grew before it: frame 29, 1 before, gpu_span +30.000 (gpu/shadows +30.000), "
            "frame 28, 2 before, gpu_span +8.000 (gpu/shadows +8.000)") in text(capsys, path)


@pytest.mark.parametrize("header, reached", [
    ({}, 2), ({"frames_in_flight": 1}, 1), ({"frames_in_flight": 2}, 2), ({"frames_in_flight": 3}, 3),
    ({"frames_in_flight": 9}, 3), ({"frames_in_flight": 0}, 2), ({"frames_in_flight": -1}, 2)])
def test_frames_in_flight_says_how_far_back(tmp_path, capsys, header, reached):
    """INV-166: as many frames back as frames_in_flight, at most 3; 2 when
    the header does not say."""
    grown = {f"f{n}": frame(extra=gpu(42.0, 30.0)) for n in (26, 27, 28, 29)}
    path = put(tmp_path, steady(61, f30=frame(40.0, WAITED), **grown), **header)
    code, out = explained(capsys, path)
    assert [b["frames_before"] for b in by_frame(out)[30]["gpu_before"]] == list(range(1, reached + 1))


@pytest.mark.parametrize("wait, changed, named", [
    ({("frame", "fence_wait"): 0.1}, {}, [29]),
    ({("frame", "present_wait"): 20.0}, {}, [29]),  # Vestige writes no fence_wait
    ({}, {}, []),
    ({("frame", "fence_wait"): 0.099}, {}, []),
    (WAITED, {"f29": frame(extra=gpu(12.099, 0.0))}, []),
    (WAITED, {"f29": None, "f28": frame(extra=gpu(42.0, 30.0))}, []),  # a hole ends the walk
    (WAITED, {"f29": frame(extra={("frame", "gpu_span"): None, ("gpu", "opaque"): None}),
              "f28": frame(extra=gpu(42.0, 30.0))}, [28]),  # no GPU result is not 0, nor a hole
])
def test_when_earlier_gpu_work_is_named(tmp_path, capsys, wait, changed, named):
    """INV-166: only once a wait grew by 0.100 ms, and only a frame whose
    gpu_span did."""
    path = put(tmp_path, steady(61, **{"f30": frame(40.0, wait), "f29": frame(extra=gpu(42.0, 30.0)), **changed}))
    code, out = explained(capsys, path)
    assert [b["frame"] for b in by_frame(out)[30]["gpu_before"]] == named
    assert ("GPU work" in " ".join(out["summary"])) == bool(named)


def test_earlier_gpu_work_against_its_own_segment(tmp_path, capsys):
    """INV-166: an earlier frame is set against its own neighbours, not the
    slow frame's, and a generated frame left out is not counted back."""
    heavy = [frame(extra=gpu(42.0, 30.0), segment="menu:1") for _ in range(20)]
    frames = heavy + [frame(40.0, WAITED)] + [frame() for _ in range(40)]
    code, out = explained(capsys, put(tmp_path, frames))
    assert by_frame(out)[20]["gpu_before"] == []
    made = frame(extra={("event", "generated"): 1.0})
    frames = steady(61, f30=frame(40.0, WAITED), f29=made, f28=frame(extra=gpu(42.0, 30.0)))
    code, out = explained(capsys, put(tmp_path, frames))
    assert [(b["frame"], b["frames_before"]) for b in by_frame(out)[30]["gpu_before"]] == [(28, 1)]
    assert "frame 28, 1 application frame before, gpu_span +30.000" in " ".join(out["summary"])


def test_an_earlier_frame_needs_ten_neighbours(tmp_path, capsys):
    """INV-166: an earlier frame with 9 neighbours is not named; with 10 it is."""
    for beside, named in ((9, []), (10, [10])):
        frames = [frame(segment="menu:1") for _ in range(beside)]
        frames += [frame(extra=gpu(42.0, 30.0), segment="menu:1"), frame(40.0, WAITED), *(frame() for _ in range(40))]
        code, out = explained(capsys, put(tmp_path, frames))
        assert [b["frame"] for b in by_frame(out)[beside + 1]["gpu_before"]] == named


# ------------------------------------------------------------------ INV-167

@pytest.mark.parametrize("extra, lost", [
    ({}, 34.0),
    ({("frame", "cpu_span"): 18.0}, 24.0),
    ({("frame", "cpu_span"): 18.0, ("frame", "fence_wait"): 4.0, ("frame", "present_wait"): 3.0}, 17.0),
    ({("frame", "cpu_span"): 2.0}, 34.0),  # a span that shrank gives nothing back
    ({("frame", "gpu_span"): 42.0}, 34.0),  # GPU work overlaps: a wait would show it (DOOM Ants)
    ({("frame", "cpu_span"): 60.0}, 0.0),
    ({("frame", "cpu_span"): 41.901}, 0.099),
])
def test_time_outside_cpu_span_and_the_waits(tmp_path, capsys, extra, lost):
    """INV-167: the least of the excess outside cpu_span and the waits; the
    text names it from 0.100 ms."""
    path = put(tmp_path, steady(61, f30=frame(50.0, extra)))
    code, out = explained(capsys, path)
    assert by_frame(out)[30]["outside_ms"] == lost
    said = f"; at least {lost:.3f} ms of the extra time is outside cpu_span"
    assert (said in text(capsys, path)) == (lost >= 0.1)


@pytest.mark.parametrize("waits, where", [
    ([], "cpu_span, and the frame records no wait"), (["present_wait"], "cpu_span and present_wait"),
    (["fence_wait"], "cpu_span and fence_wait"),
    (["fence_wait", "present_wait"], "cpu_span, fence_wait and present_wait")])
def test_the_text_names_the_waits_recorded(tmp_path, capsys, waits, where):
    """INV-167: a wait the engine never wrote is not one the time is
    outside of, as on a PresentMon import (review-code, 2026-12-23)."""
    path = put(tmp_path, steady(61, f30=frame(50.0, {("frame", wait): 0.0 for wait in waits})))
    assert f" ms of the extra time is outside {where}." in text(capsys, path)


def test_outside_is_never_more_than_the_frames_own(tmp_path, capsys):
    """INV-167: medians of parts do not add up to the wall's median, so the
    figure is capped at the frame's own time outside its rows."""
    def parts(wall, cpu, wait):
        return frame(wall, {("frame", "cpu_span"): cpu, ("frame", "fence_wait"): wait})
    around = [parts(10.0, 10.0, 0.0), parts(10.0, 2.0, 8.0), parts(18.0, 10.0, 8.0)] * 10
    path = put(tmp_path, [*around, parts(40.0, 28.0, 12.0), *around, frame()])
    code, out = explained(capsys, path)
    entry = by_frame(out)[30]
    assert (entry["excess_ms"], entry["outside_ms"]) == (30.0, 0.0)


NO_CPU = {("frame", "cpu_span"): None}


@pytest.mark.parametrize("frames, dropped, lost", [
    (steady(61, f30=frame(50.0, NO_CPU)), 1, None),
    ([frame(50.0 if n == 30 else 16.0, None if n == 30 else NO_CPU) for n in range(62)], 1, None),
    # A wait its neighbours have and it lacks may be among the dropped rows.
    ([frame(50.0 if n == 30 else 16.0, None if n == 30 else {("frame", "fence_wait"): 1.0}) for n in range(62)],
     1, None),
    ([frame(50.0 if n == 30 else 16.0, None if n == 30 else {("frame", "fence_wait"): 1.0}) for n in range(62)],
     0, 34.0),
    # A generated frame left out: its wall is in frame 30's, its waits are not read.
    (steady(61, f30=frame(8.0), f31=frame(42.0, {("event", "generated"): 1.0, ("frame", "present_wait"): 30.0})),
     0, None),
])
def test_outside_is_unknown(tmp_path, capsys, frames, dropped, lost):
    """INV-167: null where the frame's own rows cannot say."""
    path = put(tmp_path, frames, dropped=dropped)
    code, out = explained(capsys, path)
    assert by_frame(out)[30]["outside_ms"] == lost
    assert ("outside" in text(capsys, path)) == (lost is not None)


def test_outside_is_unknown_in_an_unfinished_run(tmp_path, capsys):
    """INV-167: with no close line, nothing says no row was dropped."""
    frames = [frame(50.0 if n == 30 else 16.0, None if n == 30 else {("frame", "fence_wait"): 1.0})
              for n in range(62)]
    path = tmp_path / "unfinished.csv"
    path.write_text(run_text({**HEADER, "run_id": "r"}, frames, close=False), encoding="utf-8")
    code, out = explained(capsys, str(path))
    assert by_frame(out)[30]["outside_ms"] is None
