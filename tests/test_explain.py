"""The `explain` command: the rows that grew on a run's slow frames.

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-158 to
INV-162 (§ 4.23). INV-165 to INV-167 and INV-169 too. Each test builds a small run: steady 16 ms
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


def test_a_remainder_takes_off_depth_0_rows_only(tmp_path, capsys):
    """INV-160: a remainder is the span less its depth-0 rows: a nested row
    is part of its parent, not time of its own."""
    slow = frame(40.0, {("frame", "cpu_span"): 30.0, ("cpu", "sim"): 8.0, ("cpu", "path", 1): 7.0})
    code, out = explained(capsys, put(tmp_path, steady(61, f30=slow)), "--frame", "30")
    # 30 - 8 = 22, against 8 - 5 = 3.
    assert rows_of(out)["cpu/cpu_remainder"]["growth"] == 19.0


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
    --all-frames reads it; a file that cannot be read, or one that breaks
    the format, is § 4.8's error result, as report's."""
    frames = steady(61, f30=frame(30.0), f5=frame(extra={("event", "generated"): 1.0}))
    path = put(tmp_path, frames)
    assert cli.main(["explain", path, "--frame", "5", "--json"]) == cli.ERROR
    captured = capsys.readouterr()
    assert (captured.out, "--all-frames reads it" in captured.err) == ("", True)
    code, out = explained(capsys, path, "--frame", "5", "--all-frames")
    assert (code, out["result"]["frame"], out["result"]["all_frames"]) == (0, 5, True)
    code, out = explained(capsys, str(tmp_path / "missing.csv"))
    assert (code, out["verdict"], out["result"]) == (3, "error", {})
    broken = tmp_path / "broken.csv"
    broken.write_text((tmp_path / "run.csv").read_text(encoding="utf-8").replace("8.000", "nope", 1),
                      encoding="utf-8")
    code, out = explained(capsys, str(broken))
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
    lines = out["summary"]
    before = lines[:next((n for n, line in enumerate(lines) if line.startswith("Frame ")), len(lines))]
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


def test_a_wait_that_shrank_gives_nothing_back(tmp_path, capsys):
    """INV-167: no growth counts below 0, a wait's as a span's."""
    around = [frame(extra={("frame", "fence_wait"): 4.0}) for _ in range(62)]
    around[30] = frame(50.0, {("frame", "fence_wait"): 0.0})
    code, out = explained(capsys, put(tmp_path, around))
    assert by_frame(out)[30]["outside_ms"] == 34.0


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


# ------------------------------------------------------------------ INV-169

def causes_of(entries) -> list:
    return [(c["kind"], c["category"], c["name"], c["frames"]) for c in entries]


def the_cause(capsys, tmp_path, wall, extra, around=None):
    """The one cause of a slow frame 30 with `extra`, among frames with `around`."""
    frames = [frame(extra=around) for _ in range(62)]
    frames[30] = frame(wall, {**(around or {}), **extra})
    code, out = explained(capsys, put(tmp_path, frames))
    [found] = out["result"]["common"]["causes"]
    assert found["frames"] == 1
    return found["kind"], found["category"], found["name"]


NO_SINGLE = ("none", None, None)
OUTSIDE = ("outside", None, None)
WAIT_KEPT = {("frame", "fence_wait"): 0.0}


@pytest.mark.parametrize("extra, around, found", [
    # Wall 16 to 36: 20 ms extra, so over half is over 10 ms.
    ({("frame", "cpu_span"): 28.0, ("cpu", "sim"): 25.0}, None, ("row", "cpu", "sim")),
    ({("frame", "cpu_span"): 28.0}, None, ("row", "cpu", "cpu_remainder")),
    ({("frame", "cpu_span"): 28.0, ("cpu", "sim"): 15.0, ("cpu", "ai"): 10.0}, None, NO_SINGLE),  # exactly half
    # No wait recorded: the gpu row may be what the time outside waited for.
    ({("frame", "gpu_span"): 30.0, ("gpu", "opaque"): 28.0}, None, ("row", "gpu", "opaque")),
    # Imported runs put an unrecorded wait in the CPU's busy time.
    ({("frame", "cpu_span"): 28.0, ("frame", "gpu_span"): 30.0, ("gpu", "opaque"): 28.0}, None,
     ("row", "gpu", "opaque")),
    # A wait recorded that did not grow: the GPU did not hold the frame up (Vestige).
    ({("frame", "cpu_span"): 20.0, ("cpu", "sim"): 11.0, ("cpu", "ai"): 6.0, ("frame", "gpu_span"): 30.0,
      ("gpu", "opaque"): 28.0}, WAIT_KEPT, NO_SINGLE),
    ({("frame", "fence_wait"): None, ("frame", "gpu_span"): 30.0, ("gpu", "opaque"): 28.0}, WAIT_KEPT, OUTSIDE),
    ({("frame", "gpu_span"): 30.0, ("gpu", "opaque"): 28.0}, WAIT_KEPT, OUTSIDE),
    ({}, None, OUTSIDE),
    # Passes in step holding half or less of the excess name nothing.
    ({("frame", "cpu_span"): 9.0, ("cpu", "sim"): 5.5, ("cpu", "ai"): 3.5}, {("cpu", "ai"): 3.0}, OUTSIDE),
    ({("gpu", "decals", 1): 14.0}, None, OUTSIDE),  # no depth-0 row holds it
    ({("frame", "fence_wait"): 18.0}, WAIT_KEPT, ("row", "frame", "fence_wait")),
    ({("frame", "fence_wait"): 1.0, ("frame", "present_wait"): 17.0}, WAIT_KEPT, ("row", "frame", "present_wait")),
    # The wait is wall time; this frame's GPU work overlaps it.
    ({("frame", "fence_wait"): 18.0, ("frame", "gpu_span"): 30.0, ("gpu", "opaque"): 28.0}, WAIT_KEPT,
     ("row", "frame", "fence_wait")),
    # The CPU work is wall time; the GPU's overlaps it, though it grew more.
    ({("frame", "cpu_span"): 28.0, ("cpu", "sim"): 25.0, ("frame", "gpu_span"): 34.0, ("gpu", "opaque"): 32.0}, None,
     ("row", "cpu", "sim")),
    # A nested row is part of its depth-0 row, never a cause itself.
    ({("frame", "gpu_span"): 30.0, ("gpu", "opaque"): 28.0, ("gpu", "sky", 1): 17.0}, None, ("row", "gpu", "opaque")),
])
def test_the_cause_of_a_slow_frame(tmp_path, capsys, extra, around, found):
    """INV-169: the one cause that holds over half a slow frame's excess."""
    assert the_cause(capsys, tmp_path, 36.0, extra, around) == found


def test_a_cause_is_found_where_a_wait_may_be_dropped(tmp_path, capsys):
    """INV-169 with INV-167: a wait its neighbours have and it lacks may be
    among the dropped rows, so the GPU pass that holds the excess is named."""
    frames = [frame(extra=WAIT_KEPT) for _ in range(62)]
    frames[30] = frame(36.0, {("frame", "gpu_span"): 30.0, ("gpu", "opaque"): 28.0})
    code, out = explained(capsys, put(tmp_path, frames, dropped=1))
    assert causes_of(out["result"]["common"]["causes"]) == [("row", "gpu", "opaque", 1)]


def test_a_remainder_is_the_cause_of_a_run_with_no_passes(tmp_path, capsys):
    """INV-169: an imported run has spans and no pass rows, and each
    remainder is then its whole span (§ 4.23)."""
    bare = {("cpu", "sim"): None, ("gpu", "opaque"): None}
    assert the_cause(capsys, tmp_path, 36.0, {("frame", "cpu_span"): 28.0}, bare) == ("row", "cpu", "cpu_remainder")


def test_a_cause_grew_enough_to_be_listed(tmp_path, capsys):
    """INV-169: a row under 0.100 ms is no cause, however small the excess."""
    around = {("frame", "wall"): 0.1, ("frame", "cpu_span"): 0.1, ("frame", "gpu_span"): None, ("cpu", "sim"): 0.1,
              ("gpu", "opaque"): None}
    for grown, found in ((0.199, NO_SINGLE), (0.2, ("row", "cpu", "sim"))):
        frames = [frame(0.1, around) for _ in range(62)]
        spent = {("frame", "wall"): grown, ("frame", "cpu_span"): grown, ("cpu", "sim"): grown}
        frames[30] = frame(grown, {**around, **spent})
        code, out = explained(capsys, put(tmp_path, frames))
        assert [c[:3] for c in causes_of(out["result"]["common"]["causes"])] == [found]


@pytest.mark.parametrize("category, big, small, base, found", [
    ("gpu", 20.0, 8.0, 4.0, "passes"),
    ("cpu", 20.0, 8.0, 4.0, "passes"),
    ("gpu", 20.0, 6.0, 4.0, "passes"),  # the least rate is exactly half the greatest
    ("gpu", 20.0, 5.998, 4.0, "row"),
    ("gpu", 21.0, 4.0, 4.0, "row"),  # the small pass did not grow
    ("gpu", 19.0, 2.0, 1.0, "passes"),  # exactly a tenth outside the largest
    ("gpu", 19.001, 2.0, 1.0, "row"),
])
def test_passes_grown_in_step(tmp_path, capsys, category, big, small, base, found):
    """INV-169: with the passes grown at a like rate, no pass is named: a
    program sharing the GPU slows them all (DOOM Ants, 2026-12-23). A pass
    that holds over nine tenths of it is named, whatever the rates."""
    none = {("cpu", "sim"): None, ("gpu", "opaque"): None}
    span = ("frame", f"{category}_span")
    around = {**none, (category, "big"): 10.0, (category, "small"): base, span: 10.0 + base}
    extra = {(category, "big"): big, (category, "small"): small, span: big + small}
    assert the_cause(capsys, tmp_path, 32.0, extra, around) == (found, category, None if found == "passes" else "big")


def test_the_text_of_passes_in_step(tmp_path, capsys):
    """INV-169: passes grown in step are said as one cause."""
    slow = frame(32.0, {("gpu", "opaque"): 20.0, ("gpu", "sky"): 4.0, ("frame", "gpu_span"): 26.0})
    frames = [frame(extra={("gpu", "sky"): 2.0, ("frame", "gpu_span"): 14.0}) for _ in range(62)]
    frames[20] = frames[40] = slow
    assert "extra time: gpu passes in step on 2." in " ".join(text(capsys, put(tmp_path, frames)).split())


def test_a_pass_run_now_and_then_is_named_over_passes_in_step(tmp_path, capsys):
    """INV-169: passes that grew a little in step do not hide the pass that
    grew by more than all of them, and a pass under 0.100 ms has no rate to set."""
    around = {("gpu", "sky"): 2.0, ("gpu", "tiny"): 0.099, ("frame", "gpu_span"): 14.099}
    step = {("gpu", "opaque"): 20.0, ("gpu", "sky"): 4.0, ("frame", "gpu_span"): 26.099}
    assert the_cause(capsys, tmp_path, 32.0, step, around) == ("passes", "gpu", None)
    bake = {**step, ("gpu", "bake"): 13.0}
    assert the_cause(capsys, tmp_path, 32.0, {**bake, ("frame", "gpu_span"): 37.099}, around) == ("row", "gpu", "bake")


def test_common_counts_every_slow_frame(tmp_path, capsys):
    """INV-169: every slow frame past the warm-up is counted, not only the
    --top ones, over all and per segment; events beside their count on all
    judged frames; null with --frame."""
    shadows = {("frame", "gpu_span"): 40.0, ("gpu", "shadows"): 28.0, ("event", "asset_load"): 1.0}
    sim = {("frame", "cpu_span"): 30.0, ("cpu", "sim"): 27.0}
    frames = steady(400)
    for number in range(0, 400, 10):
        frames[number] = frame(extra={("event", "tic"): 1.0})
    for number in (5, 205, 225, 245):  # 5 is in the 2 s warm-up
        frames[number] = frame(40.0, shadows)
    for number in range(300, 400):
        frames[number] = frame(segment="spot:1")
    for number in (330, 350):
        frames[number] = frame(40.0, {**sim, ("event", "tic"): 1.0}, segment="spot:1")
    path = put(tmp_path, frames)
    code, out = explained(capsys, path, "--top", "1", "--warmup-s", "2")
    shared = out["result"]["common"]
    judged = shared["judged_frames"]
    assert (shared["slow_frames"], 400 - 2000 // 16 <= judged <= 400 - 2000 // 16 + 3) == (5, True)
    assert causes_of(shared["causes"]) == [("row", "gpu", "shadows", 3), ("row", "cpu", "sim", 2)]
    assert [(s["segment"], s["slow_frames"], causes_of(s["causes"])) for s in shared["segments"]] == \
        [("view:1", 3, [("row", "gpu", "shadows", 3)]), ("spot:1", 2, [("row", "cpu", "sim", 2)])]
    assert [s["judged_frames"] for s in shared["segments"]] == [judged - 100, 100]
    assert shared["events"] == [{"name": "asset_load", "slow_frames": 3, "judged_frames": 3},
                                {"name": "tic", "slow_frames": 2, "judged_frames": 2 + len(range(130, 300, 10))}]
    said = " ".join(text(capsys, path, "--top", "1", "--warmup-s", "2").split())
    assert ("Over the 5 slow frames after the warm-up, what held more than half of each one's extra time: "
            f"gpu/shadows on 3, cpu/sim on 2. In view:1, 3 slow of {judged - 100} judged: gpu/shadows on 3. "
            "In spot:1, 2 slow of 100 judged: cpu/sim on 2. "
            f"Events on those slow frames: asset_load on 3, against 3 of all {judged} judged after the "
            f"warm-up; tic on 2, against 19 of all {judged} judged after the warm-up.") in said
    assert explained(capsys, path, "--frame", "205")[1]["result"]["common"] is None


@pytest.mark.parametrize("shadowed, dominant", [(1, False), (2, False), (3, True)])
def test_the_text_says_when_nothing_dominates(tmp_path, capsys, shadowed, dominant):
    """INV-169: a cause on half the slow frames is not on most of them, and
    no single row is never the cause that dominates (DOOM Ants)."""
    split = {("frame", "cpu_span"): 28.0, ("cpu", "sim"): 15.0, ("cpu", "ai"): 10.0}
    shadows = {("frame", "gpu_span"): 40.0, ("gpu", "shadows"): 28.0}
    slow = [shadows] * shadowed + [split] * (4 - shadowed)
    path = put(tmp_path, steady(100, **{f"f{30 + 10 * n}": frame(36.0, extra) for n, extra in enumerate(slow)}))
    said = " ".join(text(capsys, path).split())
    assert ("No one cause holds most of them." in said) == (not dominant)
    assert f"gpu/shadows on {shadowed}, no single row on {4 - shadowed}." in said
    assert "In view:1, 4 slow" not in said  # one segment has nothing to set apart


def test_one_slow_frame_has_nothing_in_common(tmp_path, capsys):
    """INV-169: the closing sentences start at two slow frames; --json has
    the counts from none."""
    path = put(tmp_path, steady(61, f30=frame(40.0)))
    assert "what held" not in text(capsys, path)
    code, out = explained(capsys, put(tmp_path, steady(61), "none.csv"))
    assert out["result"]["common"] == {"slow_frames": 0, "judged_frames": 61, "causes": [], "segments": [],
                                       "events": []}


def test_the_closing_text_is_cut_at_five(tmp_path, capsys):
    """INV-169: at most five causes, segments and events, then how many
    more --json holds."""
    frames, events = [], {("event", f"e{n}"): 1.0 for n in range(7)}
    for n in range(7):
        view = [frame(segment=f"view:{n}") for _ in range(30)]
        view[15] = frame(40.0, {("gpu", f"pass{n}"): 28.0, ("frame", "gpu_span"): 40.0, **events}, segment=f"view:{n}")
        frames += view
    said = " ".join(text(capsys, put(tmp_path, [*frames, frame()])).split())
    assert "extra time: gpu/pass0 on 1, " in said and "gpu/pass4 on 1, 2 more in --json. No one" in said
    assert "In view:4, 1 slow of 30 judged: gpu/pass4 on 1. 2 more segments with slow frames in --json." in said
    assert "e4 on 7, against 7 of all 210 judged; 2 more in --json." in said


def test_no_single_row_is_said_past_five_causes(tmp_path, capsys):
    """INV-169: the frames nothing explains are never among the "more"
    (Vestige, 2026-12-23)."""
    split = {("frame", "cpu_span"): 28.0, ("cpu", "sim"): 15.0, ("cpu", "ai"): 10.0}
    slow = [{("gpu", f"pass{n}"): 28.0, ("frame", "gpu_span"): 40.0} for n in range(6)] + [split]
    path = put(tmp_path, steady(120, **{f"f{30 + 10 * n}": frame(36.0, extra) for n, extra in enumerate(slow)}))
    assert "gpu/pass4 on 1, 1 more in --json, no single row on 1." in " ".join(text(capsys, path).split())


def causes_in(tmp_path, capsys, count, header=None, **changed) -> tuple[list, str]:
    """The causes and text of a run whose frames all record a fence_wait."""
    frames = [(segment, {("frame", "fence_wait"): 0.0, **rows}) for segment, rows in steady(count, **changed)]
    path = put(tmp_path, frames, **(header or {}))
    return explained(capsys, path)[1]["result"]["common"]["causes"], " ".join(text(capsys, path).split())


def test_a_wait_is_counted_by_the_gpu_work_before(tmp_path, capsys):
    """INV-169: frames held by a wait are counted by the GPU work they may
    have waited for, that of the earlier frame whose gpu_span grew most,
    nearest on a tie. Growth of half the wait's or less is none long
    enough, and no other cause has any."""
    changed = {f"f{n}": frame(40.0, WAITED) for n in (30, 40, 50, 60, 70, 90)}
    changed |= {"f29": frame(extra=gpu(42.0, 30.0)), "f28": frame(extra={**gpu(20.0, 0.0), ("gpu", "opaque"): 18.0}),
                "f39": frame(extra={("frame", "gpu_span"): 14.0, ("gpu", "opaque"): 12.0}),
                "f38": frame(extra=gpu(42.0, 30.0)),
                "f49": frame(extra={("frame", "gpu_span"): 42.0, ("gpu", "opaque"): 40.0}),
                "f48": frame(extra=gpu(42.0, 30.0)),
                "f59": frame(extra={("frame", "gpu_span"): 42.0, ("gpu", "opaque"): 25.0, ("gpu", "shadows"): 15.0}),
                "f79": frame(extra=gpu(42.0, 30.0)),
                "f80": frame(40.0, {("frame", "cpu_span"): 30.0, ("cpu", "sim"): 27.0}),
                "f89": frame(extra=gpu(22.0, 10.0))}
    causes, said = causes_in(tmp_path, capsys, 120, **changed)
    wait, sim = causes
    assert causes_of(causes) == [("row", "frame", "fence_wait", 6), ("row", "cpu", "sim", 1)]
    assert causes_of(wait["waited_for"]) == [("row", "gpu", "shadows", 2), ("row", "gpu", "opaque", 1),
                                             ("absent", None, None, 2), ("none", None, None, 1)]
    assert sim["waited_for"] == []
    assert ("frame/fence_wait on 6 (GPU work it may have waited for: gpu/shadows on 2, gpu/opaque on 1, none long "
            "enough on 2, no single row on 1), cpu/sim on 1.") in said


@pytest.mark.parametrize("header, found", [
    ({"pipelined": True}, ("row", "gpu", "opaque", 1)), ({"pipelined": False}, ("passes", "gpu", None, 1)),
    ({"pipelined": False, "unknown": ["pipelined"]}, ("row", "gpu", "opaque", 1))])
def test_a_run_not_pipelined_waits_for_its_own_gpu_work(tmp_path, capsys, header, found):
    """INV-169: a wait is for the frame's own GPU work where the header says
    CPU and GPU work do not overlap; a header that lists that as unknown
    does not say so."""
    sky = {("gpu", "sky"): 5.0, ("frame", "gpu_span"): 17.0}
    changed = {f"f{n}": frame(extra=sky) for n in range(61)}
    changed["f29"] = frame(extra={**sky, ("gpu", "opaque"): 40.0, ("frame", "gpu_span"): 47.0})
    changed["f30"] = frame(40.0, {**WAITED, ("gpu", "opaque"): 24.0, ("gpu", "sky"): 12.0, ("frame", "gpu_span"): 38.0})
    [wait], _said = causes_in(tmp_path, capsys, 61, header, **changed)
    assert causes_of(wait["waited_for"]) == [found]


def test_a_gpu_cause_counts_by_itself_and_under_a_wait(tmp_path, capsys):
    """INV-169: a pass behind every slow frame dominates though half of them
    are counted under a wait (review, 2026-12-23)."""
    shadows = gpu(42.0, 30.0)
    alone = steady(60, f20=frame(40.0, shadows), f40=frame(40.0, shadows))
    waits = [("spot:1", {("frame", "fence_wait"): 0.0, **rows}) for _segment, rows in steady(
        60, f19=frame(extra=shadows), f20=frame(40.0, WAITED), f39=frame(extra=shadows), f40=frame(40.0, WAITED))]
    path = put(tmp_path, alone + waits)
    shared = explained(capsys, path)[1]["result"]["common"]
    assert causes_of(shared["causes"]) == [("row", "frame", "fence_wait", 2), ("row", "gpu", "shadows", 2)]
    assert "No one cause" not in text(capsys, path)


def test_slow_frames_all_in_one_of_two_segments(tmp_path, capsys):
    """INV-169: the segment that holds every slow frame is said, since
    another has none (review, 2026-12-23)."""
    frames = [frame() for _ in range(60)] + [frame(segment="spot:1") for _ in range(60)]
    frames[80] = frames[100] = frame(40.0, segment="spot:1")
    assert "In spot:1, 2 slow of 60 judged: time outside cpu_span and any wait recorded on 2." \
        in " ".join(text(capsys, put(tmp_path, [*frames, frame()])).split())


def test_the_text_says_which_frames_it_is_of(tmp_path, capsys):
    """INV-169: with no slow frame in the warm-up the counts still leave its
    frames out, and say so (review, 2026-12-23)."""
    path = put(tmp_path, steady(300, f200=frame(40.0, {("event", "bake"): 1.0}), f250=frame(40.0)))
    said = " ".join(text(capsys, path, "--warmup-s", "2").split())
    judged = explained(capsys, path, "--warmup-s", "2")[1]["result"]["common"]["judged_frames"]
    assert "Over the 2 slow frames after the warm-up," in said and judged < 300
    assert f"bake on 1, against 1 of all {judged} judged after the warm-up." in said
