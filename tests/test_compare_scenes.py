"""`compare --by-scene`: each scene's old runs against its new (S15).

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-73 to
INV-77, the rules of § 4.14. Every frame of a run carries the same rows
within a segment, so a measure's per-run value is the value written.
"""

import json
import weakref
from pathlib import Path

import pytest

import cli
import scenes
from compare_runs import alike
from scene_files import FRAMES, Files, by_scene, run_text, scene


def interleave(*lists: list) -> list:
    return [item for group in zip(*lists, strict=True) for item in group]


def test_scene_is_one_compare(capsys, tmp_path):
    """INV-73: runs of two scenes given in one list are judged apart, each
    exactly as a compare of its own files, not_interleaved included; the
    scenes differing in `scene` refuses nothing."""
    files = Files(tmp_path)
    a_old = [files.run("a", {"view:1": alike(10.0)}, minute=m) for m in (0, 1, 2)]
    a_new = [files.run("a", {"view:1": alike(10.0)}, minute=m) for m in (10, 11, 12)]
    b_old = [files.run("b", {"view:1": alike(10.0)}, minute=m) for m in (3, 5, 7)]
    b_new = [files.run("b", {"view:1": alike(10.0)}, minute=m) for m in (4, 6, 8)]

    code, out = by_scene(capsys, interleave(a_old, b_old), interleave(a_new, b_new))
    assert (code, out["verdict"]) == (0, "pass")
    for name, old, new in (("a", a_old, a_new), ("b", b_old, b_new)):
        alone = cli.main(["compare", "--old", *old, "--new", *new, "--json"])
        expected = json.loads(capsys.readouterr().out)
        assert alone == 0 and expected["result"].pop("baseline") is None  # the command's own key, § 4.17
        assert expected["result"].pop("warmup_s") == 0  # likewise, § 4.24
        assert scene(out, name)["compare"] == expected["result"], name
        assert scene(out, name)["verdict"] == "pass", name
    warned = {w["code"]: w["message"] for w in out["warnings"]}
    assert warned["not_interleaved"].startswith("a: ")
    assert not any(w["message"].startswith("b: ") for w in out["warnings"])
    assert all(s["compare"]["refused"] == [] for s in out["result"]["scenes"])

    # Two scenes with the same warning each get their own sentence (UT Ants).
    b_old = [files.run("b", {"view:1": alike(10.0)}, minute=m) for m in (20, 21, 22)]
    b_new = [files.run("b", {"view:1": alike(10.0)}, minute=m) for m in (30, 31, 32)]
    code, out = by_scene(capsys, [*a_old, *b_old], [*a_new, *b_new])
    warned = [s for s in out["summary"] if s.startswith("Warning:")]
    assert any(s.startswith("Warning: a: every run of one set") for s in warned), warned
    assert any(s.startswith("Warning: b: every run of one set") for s in warned), warned


def unjudged_fixture(files: Files, a_new_opaque: float = 10.0) -> tuple[list, list]:
    """INV-74's sets: `a` clean at three a side; `b` with no new runs; `c`
    with two old runs; `d` whose new runs differ in device; an empty file."""
    empty = files.write("")
    old = [*files.runs("a", [10.0] * 3), *files.runs("b", [10.0] * 3), *files.runs("c", [10.0] * 2),
           *files.runs("d", [10.0] * 3), empty]
    new = [*files.runs("a", [a_new_opaque] * 3), *files.runs("c", [10.0] * 3),
           *files.runs("d", [10.0] * 3, device="NVIDIA GeForce RTX 5080")]
    return old, new


def test_unjudged_scenes(capsys, tmp_path, monkeypatch):
    """INV-74: an unjudged scene or unread file never hides the others, and
    never lets the command exit 0. An empty `scene` makes the file unread."""
    old, new = unjudged_fixture(Files(tmp_path))
    code, out = by_scene(capsys, old, new)
    assert (code, out["verdict"]) == (2, "inconclusive")
    assert scene(out, "a")["verdict"] == "pass"
    verdicts = {s["scene"]: s["verdict"] for s in out["result"]["scenes"]}
    assert verdicts == {"a": "pass", "b": "unjudged", "c": "unjudged", "d": "unjudged"}
    assert "no new runs" in scene(out, "b")["reason"]
    assert scene(out, "c")["reason"].startswith("the old side has 2 runs")
    assert "device" in scene(out, "d")["reason"]
    assert scene(out, "b")["compare"] is None and scene(out, "c")["compare"] is None
    assert scene(out, "d")["compare"]["refused"][0]["field"] == "device"
    [unread] = out["result"]["unread"]
    assert (unread["path"], unread["set"]) == (old[-1], "old")
    assert any(old[-1] in s for s in out["summary"])

    slower, blank_scene = tmp_path / "slower", tmp_path / "blank-scene"
    slower.mkdir()
    blank_scene.mkdir()
    code, out = by_scene(capsys, *unjudged_fixture(Files(slower), a_new_opaque=11.0))
    assert (code, out["verdict"], scene(out, "a")["verdict"]) == (1, "fail", "fail")

    files = Files(blank_scene)
    blank = files.run("", {"view:1": alike(10.0)})
    code, out = by_scene(capsys, [*files.runs("a", [10.0] * 3), blank], files.runs("a", [10.0] * 3))
    assert code == 2
    assert [u["path"] for u in out["result"]["unread"]] == [blank]
    assert "scene" in out["result"]["unread"][0]["reason"]
    assert [s["scene"] for s in out["result"]["scenes"]] == ["a"]

    # A file whose scene changed after the first read leaves its scene unjudged, never judged under the old name.
    moved = files.run("z", {"view:1": alike(10.0)})
    first_read = scenes.scene_of
    monkeypatch.setattr(scenes, "scene_of",
                        lambda path, *rest: ("a", None) if path == moved else first_read(path, *rest))
    code, out = by_scene(capsys, [*files.runs("a", [10.0] * 2), moved], files.runs("a", [10.0] * 3))
    assert (code, scene(out, "a")["verdict"], scene(out, "a")["compare"]) == (3, "unjudged", None)
    assert scene(out, "a")["reason"] == f"{moved} changed since it was first read: its scene is now 'z'"

    # A file broken after its header line named the scene (here, emptied) is
    # unread, as any broken file is, and its scene is judged without it.
    emptied = tmp_path / "emptied.csv"
    emptied.write_text("")
    monkeypatch.setattr(scenes, "scene_of",
                        lambda path, *rest: ("a", None) if path == str(emptied) else first_read(path, *rest))
    code, out = by_scene(capsys, [*files.runs("a", [10.0] * 3), str(emptied)], files.runs("a", [10.0] * 3))
    assert (code, scene(out, "a")["verdict"]) == (2, "pass")
    [unread] = out["result"]["unread"]
    assert (unread["path"], unread["set"]) == (str(emptied), "old")
    assert unread["reason"].startswith("the file is empty;")


def test_each_file_is_read_whole_once(capsys, tmp_path, monkeypatch):
    """FLED-0099: the scenes are found from the header lines, so each file
    is read whole once, when its scene is judged. A file whose header names
    a scene but whose rows break the format is unread all the same, listed
    in the order the files were given, whichever scene each is in; a scene
    whose every file is unread is not listed."""
    files = Files(tmp_path)

    def broken(scene: str) -> str:
        """A run of `scene` with a short row after its column line."""
        lines = run_text(scene, "rx", "2026-11-04T13:00:00Z", {"view:1": alike(10.0)}).split("\n")
        return files.write("\n".join([*lines[:2], "rx,view:1,0,cpu", *lines[2:]]))

    late_b, early_a, only_z = broken("b"), broken("a"), broken("z")
    old = [late_b, *files.runs("a", [10.0] * 3), *files.runs("b", [10.0] * 3), early_a, only_z]
    new = [*files.runs("a", [10.0] * 3), *files.runs("b", [10.0] * 3)]
    reads = []  # (path, bytes): every read of a file's contents, whole or its header line
    read_bytes = scenes.ledger.read_bytes

    def counted(data: bytes, path: str):
        reads.append((path, len(data)))
        return read_bytes(data, path)

    monkeypatch.setattr(scenes.ledger, "read_bytes", counted)

    code, out = by_scene(capsys, old, new)
    whole = sorted(path for path, size in reads if size == Path(path).stat().st_size)
    assert whole == sorted(old + new)
    first_line = {path: len(Path(path).read_bytes().split(b"\n")[0]) + 1 for path in old + new}
    assert all(size == first_line[path] for path, size in reads if size != Path(path).stat().st_size)
    assert (code, [(s["scene"], s["verdict"]) for s in out["result"]["scenes"]]) == (2, [("a", "pass"), ("b", "pass")])
    assert [u["path"] for u in out["result"]["unread"]] == [late_b, early_a, only_z]
    assert all(u["reason"].startswith("a row has 7 fields; this line has 4;") for u in out["result"]["unread"])


def test_a_scenes_runs_are_let_go_before_the_next(capsys, tmp_path, monkeypatch):
    """§ 4.14: a scene's runs are let go once it is judged, so memory
    grows with the largest scene: no run of scene a is alive when scene
    b's files are read."""
    files = Files(tmp_path)
    old = [*files.runs("a", [10.0] * 3), *files.runs("b", [10.0] * 3)]
    new = [*files.runs("a", [10.0] * 3), *files.runs("b", [10.0] * 3)]
    read_scene, earlier, alive = scenes._read_scene, [], []

    def watched(placed, label, all_frames, warmup_us):
        alive.extend(ref for ref in earlier if ref() is not None)
        runs, unread = read_scene(placed, label, all_frames, warmup_us)
        if label == "new":  # a scene's two sides are read, then it is judged
            earlier.extend(weakref.ref(run) for run in [*held, *runs])
        held[:] = runs if label == "old" else []
        return runs, unread

    held = []
    monkeypatch.setattr(scenes, "_read_scene", watched)
    code, _ = by_scene(capsys, old, new)
    assert code == 0
    assert len(earlier) == 12 and alive == []


def test_nothing_judged(capsys, tmp_path):
    """INV-75: no scene judged is exit 3, opening "No scene could be
    judged:" with each reason; so is a set of only unread files."""
    files = Files(tmp_path)
    old = [*files.runs("b", [10.0] * 3), *files.runs("c", [10.0] * 2), *files.runs("d", [10.0] * 3)]
    new = [*files.runs("c", [10.0] * 3), *files.runs("d", [10.0] * 3, device="NVIDIA GeForce RTX 5080")]
    code, out = by_scene(capsys, old, new)
    assert (code, out["verdict"]) == (3, "error")
    opening = out["summary"][0]
    assert opening.startswith("No scene could be judged:")
    assert "b (no new runs)" in opening and "d (device differs" in opening
    assert "c (the old side has 2 runs;" in opening

    code, out = by_scene(capsys, [files.write("") for _ in range(3)], [files.write("not a run\n") for _ in range(3)])
    assert (code, out["verdict"]) == (3, "error")
    assert out["summary"][0].startswith("No scene could be judged:")

    code, out = by_scene(capsys, old, new, "--override", "api=same driver")
    assert code == 3
    assert out["summary"][0].startswith("Overrides given:")
    assert out["summary"][1].startswith("No scene could be judged:")


def test_a_refused_scenes_runs_count_as_read(capsys, tmp_path):
    """§ 4.14 step 2: --measure is refused only when a named measure is in
    no scene's runs, and a refused scene's runs were read, as § 4.16 says
    of a refused variant's. Here gpu/water is only in `d`, refused for its
    device, so `c`, judged on gpu/fog, gives the command its verdict."""
    files = Files(tmp_path)
    water, fog = {**alike(10.0), ("gpu", "water"): 1.0}, {**alike(10.0), ("gpu", "fog"): 1.0}
    slower_fog = {**alike(10.0), ("gpu", "fog"): 2.0}
    old = [*(files.run("c", {"view:1": fog}) for _ in range(3)), *(files.run("d", {"view:1": water}) for _ in range(3))]
    new = [*(files.run("c", {"view:1": slower_fog}) for _ in range(3)),
           *(files.run("d", {"view:1": water}, device="NVIDIA GeForce RTX 5080") for _ in range(3))]
    code, out = by_scene(capsys, old, new, "--measure", "gpu/water", "--measure", "gpu/fog")
    assert (code, out["verdict"]) == (1, "fail"), out["summary"]
    assert (scene(out, "c")["verdict"], scene(out, "d")["verdict"]) == ("fail", "unjudged")


def three_segments(view_1: float, view_2: float, view_3: float) -> dict:
    """A view kind whose gpu/opaque median is view:3's, which holds most frames."""
    return {"view:1": (alike(view_1), 50), "view:2": (alike(view_2), 50), "view:3": (alike(view_3), 150)}


def test_rank_and_segment(capsys, tmp_path):
    """INV-76: failing scenes rank by their slower measure's change; the
    segment named is the one whose centre changed most; a scene with only
    a larger mem measure ranks after both. `a` rises less than `b` but by a
    larger percent, so ranking by percent would put it first."""
    files = Files(tmp_path)
    old = [*files.runs("a", [0.5] * 3),
           *[files.run("b", three_segments(2.0, 2.0, 2.0)) for _ in range(3)],
           *[files.run("c", {"view:1": {**alike(2.0), ("mem", "gpu_mb"): 500.0}}) for _ in range(3)]]
    new = [*files.runs("a", [0.9] * 3),
           *[files.run("b", three_segments(2.1, 3.7, 2.9)) for _ in range(3)],
           *[files.run("c", {"view:1": {**alike(2.0), ("mem", "gpu_mb"): 600.0}}) for _ in range(3)]]
    code, out = by_scene(capsys, old, new)
    assert (code, out["verdict"]) == (1, "fail")
    assert [(s["scene"], s["rank"]) for s in out["result"]["scenes"]] == [("b", 1), ("a", 2), ("c", 3)]
    b = scene(out, "b")
    assert (b["measure"]["category"], b["measure"]["name"], b["measure"]["change"]) == ("gpu", "opaque", 0.9)
    assert b["segment"] == "view:2"
    assert scene(out, "a")["segment"] == "view:1"
    c = scene(out, "c")
    assert (c["measure"]["name"], c["measure"]["verdict"], c["measure"]["change"]) == ("gpu_mb", "larger", 100.0)
    assert out["summary"][0] == ("b is slower: the gpu/opaque median in view rose from 2.000 to 2.900 ms, "
                                 "most in view:2.")
    cli.main(["compare", "--by-scene", "--old", *old, "--new", *new])
    row = next(line.split() for line in capsys.readouterr().out.splitlines() if line.split()[:2] == ["1", "b"])
    assert row[2] == "fail" and row[-3:] == ["+0.900", "ms", "view:2"]

    # Two segments rising alike: the one first as text is named, wherever it lies in the file.
    tie = tmp_path / "tie"
    tie.mkdir()
    files = Files(tie)

    def tied(view_1_and_2: float, view_3: float) -> dict:
        """view:2 written first, so the first found is not the first as text."""
        return {"view:2": (alike(view_1_and_2), 50), "view:1": (alike(view_1_and_2), 50),
                "view:3": (alike(view_3), 150)}

    code, out = by_scene(capsys, [files.run("t", tied(2.0, 2.0)) for _ in range(3)],
                         [files.run("t", tied(3.0, 2.9)) for _ in range(3)])
    assert (code, scene(out, "t")["segment"]) == (1, "view:1")


def test_a_slower_scene_fails_beside_an_inconclusive_one(capsys, tmp_path):
    """§ 4.14 step 3: fail comes before inconclusive."""
    files = Files(tmp_path)
    unclosed = files.runs("e", [10.0] * 3)
    text = Path(unclosed[0]).read_text(encoding="utf-8")
    Path(unclosed[0]).write_text(text.rsplit("# frameledger-close", 1)[0], encoding="utf-8")
    code, out = by_scene(capsys, [*files.runs("a", [10.0] * 3), *unclosed],
                         [*files.runs("a", [11.0] * 3), *files.runs("e", [10.0] * 3)])
    assert [scene(out, name)["verdict"] for name in ("a", "e")] == ["fail", "inconclusive"]
    assert (code, out["verdict"]) == (1, "fail")


@pytest.mark.parametrize("field, peak, flags", [("load", 0.2, ("--max-load", "0.1")),
                                                ("gpu_busy_pct", 15, ("--max-gpu-busy", "10"))])
def test_a_load_limit_given_reaches_each_scene(capsys, tmp_path, field, peak, flags):
    files = Files(tmp_path)
    loaded = files.runs("a", [10.0], **{field: {"start": 0, "end": 0, "peak": peak}})
    old, new = files.runs("a", [10.0] * 3), [*files.runs("a", [10.0] * 2), *loaded]
    assert by_scene(capsys, old, new)[0] == 0
    code, out = by_scene(capsys, old, new, *flags)
    assert (code, scene(out, "a")["verdict"]) == (2, "inconclusive")


def test_judged_count(capsys, tmp_path):
    """INV-77: the scenes and measures judged are counted, unjudged ones
    left out, in the result and in the text."""
    files = Files(tmp_path)
    old, new = unjudged_fixture(files)
    # `e` is inconclusive under § 4.10, an old run lacking its close line, so it is judged; `f` has no old runs.
    e_old = files.runs("e", [10.0] * 3)
    unclosed = Path(e_old[0])
    unclosed.write_text(unclosed.read_text().rsplit("# frameledger-close", 1)[0], encoding="utf-8")
    old += e_old
    new += [*files.runs("e", [10.0] * 3), *files.runs("f", [10.0] * 3)]
    code, out = by_scene(capsys, old, new)
    assert scene(out, "e")["verdict"] == "inconclusive"
    assert any(s.startswith("e is inconclusive: ") for s in out["summary"])
    assert scene(out, "f")["reason"] == "no old runs"
    measures = sum(len(scene(out, name)["compare"]["measures"]) for name in ("a", "e"))
    assert out["result"]["judged"] == {"scenes": 2, "measures": measures}

    cli.main(["compare", "--by-scene", "--old", *old, "--new", *new])
    text = capsys.readouterr().out
    assert f"Judged 2 scenes and {measures} measures" in text
    table = text.split("Scenes, the largest slowdown first:\n")[1].splitlines()
    assert len(table) == 7  # the column names, then a to f
    assert all(len(line) <= 100 for line in table)


def test_a_scenes_warnings_keep_their_count_and_rule(capsys, tmp_path):
    """FLED-0105: compare --by-scene lists each run's warnings under the
    scene's name, and keeps a counted warning's `count` and a
    forgiven_breach's `rule` (FLED-0001 § 4.8)."""
    files = Files(tmp_path)

    def run(minute: int) -> str:
        text = run_text("a", f"r{minute}", f"2026-11-04T12:{minute:02d}:00Z",
                        {"view:1": {**alike(10.0), ("frame", "swap"): 1.0}})
        quoted = "".join(f'r{minute},vi"ew:1,{frame},event,cut,0,1.000\n' for frame in (0, 1))
        return files.write(text.replace("# frameledger-close", quoted + "# frameledger-close"))

    _, out = by_scene(capsys, [run(m) for m in (0, 2, 4)], [run(m) for m in (1, 3, 5)])
    counted = [(w["code"], w.get("count"), w.get("rule")) for w in out["warnings"]
               if w["message"].startswith("a: old-1: ") and w["code"] != "cut_in_stretch"]
    assert counted == [("unknown_frame_name", FRAMES, None), ("forgiven_breach", 2, "row_quoting")]


# The whole-codebase review of 2026-12-23.

def water(opaque: float, passes: float | None = 3.0) -> dict:
    rows = alike(opaque)
    return rows if passes is None else {**rows, ("gpu", "water"): passes}


def test_an_unjudged_scene_keeps_the_names_it_has(capsys, tmp_path):
    """Only b's runs have gpu/water, and b has no new runs. a's slowdown
    is still the answer: "No run read has gpu/water" is false."""
    files = Files(tmp_path)
    a_old = [files.run("a", {"view:1": water(10.0, None)}) for _ in range(3)]
    a_new = [files.run("a", {"view:1": water(15.0, None)}) for _ in range(3)]
    b_old = [files.run("b", {"view:1": water(10.0)}) for _ in range(3)]
    named = ("--measure", "gpu/opaque", "--measure", "gpu/water")
    for more in ([], b_old[:2]):  # no new runs, and then too few
        code, out = by_scene(capsys, a_old + b_old, a_new + more, *named) if not more else \
            by_scene(capsys, a_old + more, a_new + b_old[2:], *named)
        assert (code, scene(out, "a")["verdict"], scene(out, "b")["verdict"]) == (1, "fail", "unjudged")


def test_one_scene_that_cannot_be_compared_hides_no_other(capsys, tmp_path):
    files = Files(tmp_path)
    huge = {"must_match": ["extra.k"], "extra": {"k": float("inf")}}
    old = files.runs("a", [10.0] * 3) + files.runs("b", [10.0] * 3)
    new = files.runs("a", [15.0] * 3) + files.runs("b", [10.0] * 2) + files.runs("b", [10.0], **huge)
    text = Path(new[-1]).read_text(encoding="utf-8")
    Path(new[-1]).write_text(text.replace("Infinity", "1e999"), encoding="utf-8")
    code, out = by_scene(capsys, old, new)
    assert (code, scene(out, "a")["verdict"], scene(out, "b")["verdict"]) == (1, "fail", "unjudged")
    assert "extra.k holds a number too large" in scene(out, "b")["reason"]


def test_a_name_in_no_scene_is_said_when_none_is_judged(capsys, tmp_path):
    files = Files(tmp_path)
    code, out = by_scene(capsys, files.runs("a", [10.0] * 3), files.runs("a", [10.0] * 3, device="another"),
                         "--measure", "gpu/typo")
    assert code == 3 and out["summary"][0].startswith("No run has gpu/typo")


def test_what_a_scene_says_of_its_runs(capsys, tmp_path):
    """A scene lacking the named measure keeps its runs' warnings; one with a
    run under load names the run; and an override no scene needed says so
    of the scenes, whose runs do differ from each other's."""
    files = Files(tmp_path)
    other = {"inputs": [{"name": "b", "hash": "sha256:" + "cd" * 32, "bytes": 1}]}
    a_old = [files.run("a", {"view:1": water(10.0)}) for _ in range(3)]
    a_new = [files.run("a", {"view:1": water(10.0)}, load={"start": 0.0, "end": 0.0, "peak": 0.9}) for _ in range(3)]
    b_old, b_new = (files.runs("b", [10.0] * 3, build_type="debug", **other) for _ in range(2))
    code, out = by_scene(capsys, a_old + b_old, a_new + b_new, "--measure", "gpu/water", "--override", "inputs=why")
    assert code == 2
    assert any(w["code"] == "debug_build" and w["message"].startswith("b: ") for w in out["warnings"])
    assert any(s.startswith("a: new-1 was taken under load: load.peak 0.9") for s in out["summary"])
    assert any("--override inputs was given, but it differs in no scene" in w["message"] for w in out["warnings"])
