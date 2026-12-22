"""The `explain` command: the rows that grew on a run's slow frames.

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-158 to
INV-162 (§ 4.23). Each test builds a small run: steady 16 ms frames in
one segment unless it says otherwise, and the frames a test is about.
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


def put(tmp_path, frames, name="run.csv") -> str:
    path = tmp_path / name
    path.write_text(run_text({**HEADER, "run_id": "r"}, frames), encoding="utf-8")
    return str(path)


def explained(capsys, path, *flags):
    code = cli.main(["explain", path, *flags, "--json"])
    out = json.loads(capsys.readouterr().out)
    assert out["exit_code"] == code
    return code, out


def text(capsys, path, *flags) -> str:
    assert cli.main(["explain", path, *flags]) == 0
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
    assert "(of which gpu/cascade3 +5.000), gpu/opaque +4.000; 3 more rows in --json." in out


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
    assert f"{none}, so no single row shows where its extra 35.100 ms went." in out
    assert f"{none}, so no single row shows where its extra 24.000 ms went; 1 more row in --json." in out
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
