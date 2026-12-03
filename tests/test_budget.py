"""Pass budgets (S12).

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-54 to
INV-63, the rules of § 4.12. Every run and budget file is built here.
"""

import json

import pytest

import cli
import floor_check
import ledger

HEADER = {
    "schema": 1, "run_id": "r", "engine": "doom-ants", "tool": {"name": "bench", "version": "1.0"},
    "build_type": "release", "commit": "c80d41d", "dirty": False,
    "device": "AMD Radeon RX 9070 XT", "renderer": "AMD Radeon RX 9070 XT (radeonsi)",
    "driver": "Mesa 26.2", "api": "vulkan-1.3", "resolution": [1920, 1080], "render_scale": 1.0,
    "vsync": False, "pipelined": True, "display": "headless", "scene": "e1m1",
    "inputs": [{"name": "e1m1", "hash": "sha256:" + "ab" * 32, "bytes": 48213}],
    "started_utc": "2026-10-29T12:00:00Z",
}
COLUMNS = "category,name,kind,depth,statistic,limit_ms"


def frame(segment="view:1", wall=10.0, gpu_span=True, **gpu):
    """One frame: (segment, {(category, name, depth): value}). Each keyword
    is a gpu pass at depth 0, or at depth D when given as (value, D)."""
    rows = {("frame", "wall", 0): wall, ("frame", "cpu_span", 0): 8.0}
    if gpu_span:
        rows[("frame", "gpu_span", 0)] = 12.0
    for name, value in gpu.items():
        value, depth = value if isinstance(value, tuple) else (value, 0)
        rows[("gpu", name, depth)] = value
    return segment, rows


def run_text(frames, close=True, dropped=0, **header):
    """A run of `frames`; a None leaves that frame number out, a hole. The
    last frame has no frame/wall, as in a real run."""
    fields = {**HEADER, **header}
    lines = [f"# frameledger {json.dumps(fields)}", "run_id,segment,frame,category,name,depth,value"]
    for number, entry in enumerate(frames):
        if entry is None:
            continue
        segment, rows = entry
        for (category, name, depth), value in rows.items():
            if (category, name) == ("frame", "wall") and number == len(frames) - 1:
                continue
            lines.append(f"r,{segment},{number},{category},{name},{depth},{value:.3f}")
    if close:
        lines.append(f'# frameledger-close {{"rows_dropped":{dropped},"frames":{len(frames)}}}')
    return "\n".join(lines) + "\n"


def budget_text(*lines, header='{"schema":1}'):
    return "\n".join([f"# frameledger-budget {header}", COLUMNS, *lines]) + "\n"


def budget(capsys, tmp_path, run, budgets, *flags):
    """Run `budget --json` on a run text and a budget text. Returns (exit
    code, parsed result)."""
    run_path, budget_path = tmp_path / "run.csv", tmp_path / "budgets.csv"
    run_path.write_text(run, encoding="utf-8")
    budget_path.write_text(budgets, encoding="utf-8")
    code = cli.main(["budget", str(run_path), "--budgets", str(budget_path), *flags, "--json"])
    out = json.loads(capsys.readouterr().out)
    assert out["exit_code"] == code
    return code, out


def entry(entries, **match):
    found = [e for e in entries if all(e[k] == v for k, v in match.items())]
    assert len(found) == 1, (match, entries)
    return found[0]


def test_value_is_reports(capsys, tmp_path):
    """INV-54: at the default warm-up, a budget's value is report's figure,
    compared exactly. Three frames with no gpu_span carry a 50 ms ssao row;
    counted, they would make the p99 50.000."""
    frames = [frame(ssao=1.5)] * 98 + [frame(ssao=2.31)] * 2 + [frame(gpu_span=False, ssao=50.0)] * 3
    frames.append(frame(ssao=1.5))
    run = run_text(frames)
    code, out = budget(capsys, tmp_path, run, budget_text("gpu,ssao,view,0,median,1.500",
                                                          "gpu,ssao,view,0,p99,2.309"))
    assert (code, out["verdict"]) == (1, "fail")
    median, p99 = out["result"]["budgets"]
    assert (median["value_ms"], median["over"], median["over_ms"]) == (1.5, False, 0.0)
    assert (p99["value_ms"], p99["over"], p99["over_ms"]) == (2.31, True, 0.001)

    (tmp_path / "run.csv").write_text(run, encoding="utf-8")
    cli.main(["report", "--json", str(tmp_path / "run.csv")])
    passes = json.loads(capsys.readouterr().out)["result"]["passes"]
    reported = entry(passes, category="gpu", name="ssao", segment_kind="view")
    assert (reported["median_ms"], reported["p99_ms"]) == (median["value_ms"], p99["value_ms"])


def test_every_breach_named(capsys, tmp_path):
    """INV-55: every pass over budget is named, most over first."""
    run = run_text([frame(a=2.5, b=3.0, c=1.0)] * 101)
    code, out = budget(capsys, tmp_path, run, budget_text("gpu,a,view,,median,2.000",
                                                          "gpu,b,view,,median,2.000",
                                                          "gpu,c,view,,median,2.000"))
    assert (code, out["verdict"]) == (1, "fail")
    over = [s for s in out["summary"] if "over its" in s]
    assert over == ["gpu/b median in view segments is 3.000 ms, over its 2.000 ms budget.",
                    "gpu/a median in view segments is 2.500 ms, over its 2.000 ms budget."]
    assert [e["name"] for e in out["result"]["budgets"]] == ["a", "b", "c"]


def test_each_kind_apart(capsys, tmp_path):
    """INV-56: `*` judges each kind apart, and takes a warm-up kind too."""
    frames = [frame("view:1", x=1.0)] * 60 + [frame("move:1-2", x=3.0)] * 40
    code, out = budget(capsys, tmp_path, run_text(frames), budget_text("gpu,x,*,,median,2.000"))
    assert (code, out["verdict"]) == (1, "fail")  # pooled, the median is 1.000 and would hold
    budgets = out["result"]["budgets"]
    assert [(e["segment_kind"], e["over"]) for e in budgets] == [("move", True), ("view", False)]

    frames = [frame("warmup:0", x=5.0)] * 10 + frames
    code, out = budget(capsys, tmp_path, run_text(frames), budget_text("gpu,x,*,,median,2.000"))
    assert [e["segment_kind"] for e in out["result"]["budgets"] if e["over"]] == ["move", "warmup"]
    code, out = budget(capsys, tmp_path, run_text(frames), budget_text("gpu,x,view,,median,2.000",
                                                                       "gpu,x,move,,median,4.000"))
    assert (code, [e["segment_kind"] for e in out["result"]["budgets"]]) == (0, ["view", "move"])


def test_unmatched(capsys, tmp_path):
    """INV-57: a budget nothing matches is never a pass."""
    run = run_text([frame(x=1.0)] * 101)
    code, out = budget(capsys, tmp_path, run, budget_text("gpu,x,view,,median,2.000",
                                                          "gpu,renamed,view,,median,2.000",
                                                          "gpu,x,move,,median,2.000",
                                                          "gpu,gone,*,,p99,2.000"))
    assert (code, out["verdict"]) == (2, "inconclusive")
    unmatched = out["result"]["unmatched"]
    assert [(u["line"], u["name"], u["segment_kind"]) for u in unmatched] == [
        (4, "renamed", "view"), (5, "x", "move"), (6, "gone", "*")]
    assert sum("fix the budget file or the engine" in s for s in out["summary"]) == 3

    code, out = budget(capsys, tmp_path, run, budget_text("gpu,x,view,,median,0.500",
                                                          "gpu,renamed,view,,median,2.000"))
    assert (code, out["verdict"]) == (1, "fail")
    assert [u["name"] for u in out["result"]["unmatched"]] == ["renamed"]
    assert any("gpu/renamed" in s for s in out["summary"])


@pytest.mark.parametrize("incomplete", [{"dropped": 3}, {"close": False}])
def test_dropped_and_unfinished(capsys, tmp_path, incomplete):
    """INV-58: dropped rows or no close line: holding budgets are
    inconclusive, and a breach still fails."""
    run = run_text([frame(x=1.0)] * 101, **incomplete)
    code, out = budget(capsys, tmp_path, run, budget_text("gpu,x,view,,median,2.000"))
    assert (code, out["verdict"]) == (2, "inconclusive")
    code, out = budget(capsys, tmp_path, run, budget_text("gpu,x,view,,median,0.500"))
    assert (code, out["verdict"]) == (1, "fail")


GOOD = "gpu,x,view,,median,2.000"


WHOLE = [frame(x=1.0)] * 201  # frames 49 to 200 end at 0.5 s or later
HOLED = WHOLE[:100] + [None] + WHOLE[101:]


def test_table_names_a_measure_as_compare_does(capsys, tmp_path):
    """The budget table's row: the kind, the depth as an indent, and p99
    where it is one; a median goes unsaid (render._row_name)."""
    run_path, budget_path = tmp_path / "run.csv", tmp_path / "budgets.csv"
    run_path.write_text(run_text([frame(x=(1.0, 1))] * 201), encoding="utf-8")
    budget_path.write_text(budget_text("gpu,x,view,1,median,2.000", "gpu,x,view,1,p99,2.000"), encoding="utf-8")
    assert cli.main(["budget", str(run_path), "--budgets", str(budget_path)]) == 0
    names = [line[2:42].rstrip() for line in capsys.readouterr().out.splitlines() if line.startswith("  view:")]
    assert names == ["view:   gpu/x", "view:   gpu/x p99"]  # the budget column is 40 wide


@pytest.mark.parametrize(("frames", "incomplete", "says", "warning"), [
    (WHOLE, {"dropped": 3}, "the writer dropped 3 rows, so the file does not hold the whole run", "rows_dropped"),
    (WHOLE, {"close": False}, "the file has no close line, so the run did not finish", "unfinished"),
    (HOLED, {}, "frame 100 is missing, so the frames after it cannot be placed in time", "frame_missing"),
], ids=["dropped", "unfinished", "a hole"])
def test_incomplete_in_floors_words(capsys, tmp_path, frames, incomplete, says, warning):
    """INV-58 and INV-63: budget says why a run is inconclusive in the
    words floor's frame check uses (floor_check.incomplete), once: the
    warning saying the same is left out of its sentences."""
    text = run_text(frames, **incomplete)
    code, out = budget(capsys, tmp_path, text, budget_text(GOOD), "--warmup-s", "0.5")
    assert (code, out["summary"][-1]) == (2, f"No budget is over, but the verdict is inconclusive: {says}.")
    given = [w["message"] for w in out["warnings"] if w["code"] == warning]
    assert given and not any(message in s for message in given for s in out["summary"])  # listed, not said
    check = floor_check.frame_check(ledger.read_bytes(text.encode(), "run.csv"), 500_000, 1_000_000, 0)
    assert check.reasons == [f"{says[0].upper()}{says[1:]}."]




@pytest.mark.parametrize(("text", "line", "says"), [
    (f"{COLUMNS}\n{GOOD}\n", 1, "frameledger-budget"),
    (budget_text(GOOD, header='{"schema":2}'), 1, "schema"),
    ("# frameledger-budget {\"schema\":1}\ncategory,name,kind,statistic,limit_ms\n", 2, "column line"),
    (budget_text("gpu,x,view,,p95,2.000"), 3, "p95"),
    (budget_text("gpu,x,view,,median,2.0005"), 3, "2.0005"),
    (budget_text("frame,wall,view,,median,2.000"), 3, "frame"),
    (budget_text(GOOD, GOOD), 4, "line 3"),
    (budget_text("gpu,y,view,,median,2.000"), 3, "gpu/y is at depths 0 and 1"),
    (budget_text(GOOD, header='{"schema":1,"match":{"fps":60}}'), 1, "fps"),
    (budget_text("gpu,x,view,," + "median," + "9" * 5000), 3, "limit_ms"),
    (budget_text("gpu,x,view," + "9" * 5000 + ",median,2.000"), 3, "depth"),
    (budget_text(GOOD, header='{"schema":' + "9" * 5000 + "}"), 1, "JSON object"),
    pytest.param(budget_text(GOOD, header='{"schema":' + "[" * 200_000), 1, "JSON object",
                 id="nested too deep"),  # FLED-0069, UT Ants
    pytest.param(budget_text('"' + "x" * 140_000 + '",x,view,,median,2.000'), 3, "CSV",
                 id="a field past csv's limit"),  # FLED-0089
    pytest.param(budget_text("gpu,x\0,view,,median,2.000"), 3, "",
                 id="a NUL"),  # Python 3.10's csv refuses it, a later one reads it (FLED-0089)
    (budget_text(GOOD, header='{"schema":1,"match":{"inputs":"abc"}}'), 1, "inputs"),
    (budget_text(GOOD, header='{"schema":1,"match":{"inputs":[1,2]}}'), 1, "inputs"),
    (budget_text(GOOD, header='{"schema":1,"match":{"tier":["a"]}}'), 1, "tier"),
    ('# frameledger-budget {"schema":1}\n\n', 2, f"the file has no column line '{COLUMNS}'"),
    (budget_text("gpu,x,view,median,2.000"), 3, f"the line has 5 fields; a budget has 6: {COLUMNS}"),
])
def test_bad_budget_files(capsys, tmp_path, text, line, says):
    """INV-59: a bad budget file exits 3 and names its line."""
    run = run_text([frame(x=1.0, y=1.0)] * 50 + [frame(x=1.0, y=(1.0, 1))] * 51)
    code, out = budget(capsys, tmp_path, run, text)
    assert (code, out["verdict"]) == (3, "error")
    sentence = out["summary"][-1]
    assert f"budgets.csv, line {line}:" in sentence and says in sentence, sentence

    code, out = budget(capsys, tmp_path, run, budget_text(GOOD, "", "gpu,x,view,,p99,2.000"))
    assert (code, len(out["result"]["budgets"])) == (0, 2)  # a blank line is skipped


EMPTY = ": the file is empty; its first line must be '# frameledger-budget {\"schema\":1}'"


@pytest.mark.parametrize(("data", "says"), [
    (b"", EMPTY),
    (b"\xef\xbb\xbf", EMPTY),  # a byte-order mark alone
    (budget_text(GOOD).encode().replace(b"gpu,x", b"gpu,x\xff"), ", line 3: the line is not UTF-8 text"),
], ids=["empty", "a byte-order mark alone", "not UTF-8"])
def test_unreadable_budget_files(capsys, tmp_path, data, says):
    """INV-59: a budget file that is empty, or holds a line that is not
    UTF-8, exits 3 and says which, after the path as given."""
    run_path, budget_path = tmp_path / "run.csv", tmp_path / "budgets.csv"
    run_path.write_text(run_text([frame(x=1.0)] * 101), encoding="utf-8")
    budget_path.write_bytes(data)
    assert cli.main(["budget", str(run_path), "--budgets", str(budget_path), "--json"]) == 3
    assert json.loads(capsys.readouterr().out)["summary"][-1].endswith(f"{budget_path}{says}.")


def test_few_frames_warns(capsys, tmp_path):
    """INV-60: a p99 budget over fewer than 100 frames warns, and keeps its
    verdict and exit code."""
    lines = budget_text("gpu,x,view,,p99,2.000", "gpu,y,view,,p99,0.500")
    run = run_text([frame(x=1.0, y=1.0)] * 99 + [frame(y=1.0)] * 2)
    code, out = budget(capsys, tmp_path, run, lines)
    assert code == 1  # y is over; x holds
    assert [w["code"] for w in out["warnings"]] == ["budget_few_frames"]
    assert "gpu/x" in out["warnings"][0]["message"]

    run = run_text([frame(x=1.0, y=1.0)] * 100 + [frame(y=1.0)])
    code, out = budget(capsys, tmp_path, run, lines)
    assert (code, out["warnings"]) == (1, [])


def test_match(capsys, tmp_path):
    """INV-61: a budget file holds only for the settings it names."""
    budgets = budget_text(GOOD, header='{"schema":1,"match":{"tier":"high","render_scale":1}}')
    frames = [frame(x=1.0)] * 101
    code, out = budget(capsys, tmp_path, run_text(frames, tier="high"), budgets)
    assert code == 0  # render_scale 1.0 matches 1
    for header in ({"tier": "low"}, {}):
        code, out = budget(capsys, tmp_path, run_text(frames, **header), budgets)
        assert (code, out["verdict"]) == (3, "error")
        sentence = out["summary"][-1]
        shown = "absent" if not header else '"low"'
        assert 'tier is "high" in the budget file and ' + shown + " in the run" in sentence, sentence


def test_named_kind_replaces_star(capsys, tmp_path):
    """INV-62: a named kind replaces `*` for that kind."""
    run = run_text([frame("view:1", ssao=2.5)] * 101 + [frame("move:1-2", ssao=1.5)] * 101)
    code, out = budget(capsys, tmp_path, run, budget_text("gpu,ssao,*,,p99,2.000",
                                                          "gpu,ssao,view,,p99,3.000"))
    assert code == 0
    budgets = out["result"]["budgets"]
    assert [(e["segment_kind"], e["limit_ms"]) for e in budgets] == [("move", 2.0), ("view", 3.0)]

    code, out = budget(capsys, tmp_path, run, budget_text("gpu,ssao,*,,p99,2.000"))
    assert code == 1
    assert [e["segment_kind"] for e in out["result"]["budgets"] if e["over"]] == ["view"]

    # Depths compare once resolved: an empty depth is the pass's one depth.
    code, out = budget(capsys, tmp_path, run, budget_text("gpu,ssao,*,,p99,2.000",
                                                          "gpu,ssao,view,0,p99,3.000"))
    assert code == 0
    assert [(e["segment_kind"], e["limit_ms"]) for e in out["result"]["budgets"]] == [("move", 2.0), ("view", 3.0)]

    # A kind a named line takes is not the `*` line's: its second depth stops nothing.
    two = run_text([frame("view:1", x=1.0)] * 101 + [frame("view:2", x=(1.0, 1))] * 101
                   + [frame("move:1-2", x=1.0)] * 101)
    code, out = budget(capsys, tmp_path, two, budget_text("gpu,x,*,,median,2.000", "gpu,x,view,1,median,2.000"))
    assert code == 0
    assert [(e["segment_kind"], e["depth"]) for e in out["result"]["budgets"]] == [("move", 0), ("view", 1)]

    # Two named lines at two depths: each takes its own depth from `*` (DOOM Ants).
    blur = run_text([frame("view:1", blur=2.5)] * 101 + [frame("view:2", blur=(1.0, 1))] * 101)
    code, out = budget(capsys, tmp_path, blur, budget_text("gpu,blur,*,0,p99,2.000", "gpu,blur,view,0,p99,3.000",
                                                           "gpu,blur,view,1,p99,4.000"))
    assert code == 0
    assert [(e["line"], e["depth"]) for e in out["result"]["budgets"]] == [(4, 0), (5, 1)]
    # In the other order, the `*` line at depth 1 would slip through (UT Ants).
    code, out = budget(capsys, tmp_path, blur, budget_text("gpu,blur,view,0,p99,3.000", "gpu,blur,view,1,p99,4.000",
                                                           "gpu,blur,*,1,p99,0.500"))
    assert (code, [e["line"] for e in out["result"]["budgets"]]) == (0, [3, 4])

    # Two lines that resolve to one pass, kind and depth are exit 3, naming both.
    code, out = budget(capsys, tmp_path, run, budget_text("gpu,ssao,view,,p99,2.000",
                                                          "gpu,ssao,view,0,p99,3.000"))
    assert code == 3
    assert "line 4:" in out["summary"][-1] and "as line 3 does" in out["summary"][-1], out["summary"]


def test_warmup(capsys, tmp_path):
    """INV-63: --warmup-s leaves out the frames floor leaves out."""
    frames = [frame(x=5.0)] * 20 + [frame(x=1.0)] * 181  # 200 frames with a wall
    budgets = budget_text("gpu,x,view,,p99,2.000")
    code, out = budget(capsys, tmp_path, run_text(frames), budgets)
    assert (code, out["result"]["warmup_s"]) == (1, 0)
    code, out = budget(capsys, tmp_path, run_text(frames), budgets, "--warmup-s", "0.5")
    assert (code, out["result"]["warmup_s"]) == (0, 0.5)
    assert out["result"]["budgets"][0]["frames"] == 151  # frames 49 to 199 end at 0.5 s or later

    holed = frames[:100] + [None] + frames[101:]
    code, out = budget(capsys, tmp_path, run_text(holed), budgets, "--warmup-s", "0.5")
    assert (code, out["verdict"]) == (2, "inconclusive")
    assert any("frame 100 is missing" in s for s in out["summary"])
    code, out = budget(capsys, tmp_path, run_text(holed), budgets)
    assert code == 1
    # Past the hole the ends come too early, so a frame placed after the
    # warm-up truly ended after it: a breach there is real, as floor's.
    slow_later = holed[:150] + [frame(x=5.0)] * 51
    code, out = budget(capsys, tmp_path, run_text(slow_later), budgets, "--warmup-s", "0.5")
    assert (code, out["verdict"]) == (1, "fail")

    code, out = budget(capsys, tmp_path, run_text(frames), budgets, "--warmup-s", "3")
    assert (code, [u["name"] for u in out["result"]["unmatched"]]) == (2, ["x"])
    # One sentence for the run, not a broken budget file per line.
    assert any("No frame ends after the 3 s warm-up" in s for s in out["summary"])
    assert not any("fix the budget file" in s for s in out["summary"])
    # FLED-0024: a long warm-up is shown as given, not as 1e+09.
    code, out = budget(capsys, tmp_path, run_text(frames), budgets, "--warmup-s", "999999999")
    assert any("No frame ends after the 999999999 s warm-up" in s for s in out["summary"])


def test_huge_warmup_is_exit_3(capsys, tmp_path):
    """FLED-0023: a --warmup-s of 1000000000 s or more is exit 3 with a
    sentence, not a traceback, with a valid budget file; just below it is
    judged."""
    run_path, budget_path = tmp_path / "run.csv", tmp_path / "budgets.csv"
    run_path.write_text(run_text([frame(x=1.0)] * 101), encoding="utf-8")
    budget_path.write_text(budget_text(GOOD), encoding="utf-8")
    for huge in ("1e400", "9" * 5000, "1000000000"):
        assert cli.main(["budget", str(run_path), "--budgets", str(budget_path),
                         "--warmup-s", huge]) == 3, huge[:10]
        err = capsys.readouterr().err
        assert "--warmup-s: '" in err and "' must be below 1000000000" in err, huge[:10]
    code, out = budget(capsys, tmp_path, run_text([frame(x=1.0)] * 101), budget_text(GOOD),
                       "--warmup-s", "999999999.999")
    assert (code, out["result"]["warmup_s"]) == (2, 999999999.999)


def test_text_and_errors(capsys, tmp_path):
    """The text form gives the table; a missing budget file and a negative
    --warmup-s are exit 3."""
    run_path, budget_path = tmp_path / "run.csv", tmp_path / "budgets.csv"
    run_path.write_text(run_text([frame(x=1.0)] * 101), encoding="utf-8")
    budget_path.write_text(budget_text(GOOD), encoding="utf-8")
    assert cli.main(["budget", str(run_path), "--budgets", str(budget_path)]) == 0
    text = capsys.readouterr().out
    assert "Every budget holds" in text and "view: gpu/x " in text
    assert "median" not in text  # a median goes unsaid, as in compare's table (render._measure)
    assert all(len(line) <= 100 for line in text.splitlines())

    assert cli.main(["budget", str(run_path), "--budgets", str(tmp_path / "none.csv")]) == 3
    assert "none.csv: No such file or directory" in capsys.readouterr().out
    assert cli.main(["budget", str(run_path), "--budgets", str(budget_path), "--warmup-s", "-1"]) == 3
    assert "argument --warmup-s: '-1' must be 0 or more" in capsys.readouterr().err
    budget_path.write_text(budget_text(), encoding="utf-8")
    assert cli.main(["budget", str(run_path), "--budgets", str(budget_path)]) == 3
    assert "the file holds no budget, so there is nothing to judge" in capsys.readouterr().out
