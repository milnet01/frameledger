"""Bisect verdicts (S17).

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-39 to
INV-51, the rules of § 4.11. Every run is built here. Unless a test says
otherwise, each frame of a run carries the same rows, so a measure's
per-run value is the value written.
"""

import json

import pytest

import bisecting
import cli
import ledger
import render
from bisect_runs import rows, run, run_text

OPAQUE = ["--measure", "gpu/opaque", "--kind", "view"]


def bisect(capsys, tmp_path, tested=(), *flags, good=(), bad=()):
    """Run `bisect --json` on run texts written to files. Returns (exit
    code, parsed result or None); standard error is left in bisect.stderr."""
    args = []
    for label, texts in (("tested", tested), ("good", good), ("bad", bad)):
        paths = []
        for i, text in enumerate(texts, 1):
            path = tmp_path / f"{label}-{i}.csv"
            path.write_text(text, encoding="utf-8")
            paths.append(str(path))
        if paths:
            args += [f"--{label}", *paths]
    bisect.stderr = ""  # never the last call's text, should this one raise
    code = cli.main(["bisect", *args, *flags, "--json"])
    captured = capsys.readouterr()
    bisect.stderr = captured.err  # a stop that prints no JSON says why here
    assert "Traceback" not in captured.err  # a stop is a sentence, never a crash (DOOM Ants)
    return code, json.loads(captured.out) if captured.out else None


def references(capsys, tmp_path, good, bad, *flags, tested=(), measure=OPAQUE):
    """Reference mode with one run per value in `good` and `bad`; a value
    that is a string is a whole run text already."""
    def texts(values):
        return [v if isinstance(v, str) else run(v) for v in values]
    return bisect(capsys, tmp_path, texts(tested), *measure, *flags, good=texts(good), bad=texts(bad))


def code_of(capsys, tmp_path, tested, *flags):
    """bisect()'s exit code; its standard error is in bisect.stderr."""
    return bisect(capsys, tmp_path, [run(v) for v in tested], *OPAQUE, *flags)[0]


# INV-39

def test_threshold_edges(capsys, tmp_path):
    assert code_of(capsys, tmp_path, [10.0], "--bad-above", "10.000") == 0
    assert code_of(capsys, tmp_path, [10.0], "--bad-above", "9.999") == 1


def test_tested_centre(capsys, tmp_path):
    middles = [9.0, 9.0, 11.0, 11.0]  # centre 10.000; the lower middle 9, the upper 11
    assert code_of(capsys, tmp_path, middles, "--bad-above", "9.999") == 1
    assert code_of(capsys, tmp_path, middles, "--bad-above", "10.000") == 0
    # The centre is 10.000; the mean, 11.000, would read bad.
    assert code_of(capsys, tmp_path, [9.0, 9.0, 11.0, 15.0], "--bad-above", "10.000") == 0


def test_equal_sentence(capsys, tmp_path):
    code, result = bisect(capsys, tmp_path, [run(10.0)], *OPAQUE, "--bad-above", "10.000")
    assert result["summary"][-1] == ("gpu/opaque median in view segments is 10.000 ms, at or below the "
                                     "threshold of 10.000 ms: good (exit 0).")


def test_five_place_midpoint(capsys, tmp_path):
    code, result = references(capsys, tmp_path, [10.0, 10.0, 10.001, 10.001], [12.0] * 3, "--dry-run", "11")
    assert code == 0
    assert result["result"]["bad_above"] == 11.00025
    assert "11.00025 ms" in result["summary"][-1]


def test_exact_comparison(capsys, tmp_path):
    code, result = bisect(capsys, tmp_path, [run(10.0), run(10.001)], *OPAQUE, "--bad-above", "10.000")
    assert code == 1
    assert result["result"]["value"] == 10.0005
    assert "10.0005 ms" in result["summary"][-1]


# INV-40

def test_reference_midpoint(capsys, tmp_path):
    good, bad = [10.0] * 3, [12.0] * 3
    assert references(capsys, tmp_path, good, bad, tested=[11.0])[0] == 0
    code, result = references(capsys, tmp_path, good, bad, tested=[11.001])
    assert code == 1
    assert result["result"]["bad_above"] == 11.0
    assert result["result"]["references"] == {"good_centre": 10.0, "bad_centre": 12.0, "spread": 0.0,
                                              "floor": 0.3}
    # The good centre is 10.000; a midpoint of means (11.083) or of the six
    # runs pooled (11.300) would call 11.001 good.
    code, result = references(capsys, tmp_path, [9.9, 10.0, 10.6], bad, tested=[11.001])
    assert code == 1
    assert result["result"]["references"] == {"good_centre": 10.0, "bad_centre": 12.0, "spread": 0.7,
                                              "floor": 0.3}  # all in ms


def test_huge_min_pct_stops(capsys, tmp_path):
    """FLED-0023, Vestige: a --min-pct of 1000000000 or more stops (128)
    with a sentence, not a traceback."""
    for huge in ("1e400", "9" * 5000, "1000000000"):
        assert references(capsys, tmp_path, [10.0] * 3, [20.0] * 3, "--min-pct", huge,
                          tested=[10.0])[0] == 128, huge[:10]
        # An overlong value is cut in the message, so its start and the reason are checked apart.
        assert f"argument --min-pct: '{huge[:20]}" in bisect.stderr, huge[:10]
        assert "' must be below 1000000000" in bisect.stderr, huge[:10]


@pytest.mark.parametrize("bad, code", [
    ([10.2, 10.3, 10.4], 0),     # change 0.300, the floor; spread 0.200
    ([10.2, 10.299, 10.4], 128),  # change under the floor
    ([10.5, 11.0, 11.5], 128),    # change equal to the spread
    ([10.501, 11.0, 11.5], 0),
])
def test_references_separate(capsys, tmp_path, bad, code):
    got, result = references(capsys, tmp_path, [10.0] * 3, bad, "--dry-run", "10.000")
    assert got == code
    if code == 128:
        assert "The references do not separate" in result["summary"][0]


def test_good_range_counts(capsys, tmp_path):
    code, result = references(capsys, tmp_path, [9.5, 10.0, 10.5], [11.0] * 3, "--dry-run", "10.000")
    assert code == 128 and "The references do not separate" in result["summary"][0]
    assert references(capsys, tmp_path, [9.501, 10.0, 10.5], [11.0] * 3, "--dry-run", "10.000")[0] == 0


def test_inverted_and_equal_references(capsys, tmp_path):
    code, result = references(capsys, tmp_path, [12.0] * 3, [10.0] * 3, "--dry-run", "11.000")
    assert code == 128 and "wrong way round" in result["summary"][0]
    code, result = references(capsys, tmp_path, [10.0] * 3, [10.0] * 3, "--dry-run", "11.000")
    assert code == 128 and "do not separate" in result["summary"][0]


# INV-41

@pytest.mark.parametrize("broken", ["dropped", "unclosed", "malformed", "missing"])
def test_skip(capsys, tmp_path, broken):
    text = {"dropped": run_text([("view:1", rows(20.0))] * 120, dropped=1),
            "unclosed": run_text([("view:1", rows(20.0))] * 120, close=False),
            "malformed": run(20.0).replace("20.000", "abc", 1),
            "missing": None}[broken]
    if text is None:
        code = cli.main(["bisect", "--tested", str(tmp_path / "absent.csv"), *OPAQUE, "--bad-above", "10.000",
                         "--json"])
        result = json.loads(capsys.readouterr().out)
    else:
        code, result = bisect(capsys, tmp_path, [text], *OPAQUE, "--bad-above", "10.000")
    reason = {"dropped": "incomplete", "unclosed": "incomplete", "malformed": "unreadable",
              "missing": "unreadable"}[broken]
    assert (code, result["result"]["skip_reason"]) == (125, reason), result["summary"]
    assert result["verdict"] == "skip"
    assert "tested-1" in result["summary"][0]
    why = {"dropped": "the writer dropped 1 row, so the file does not hold the whole run",
           "unclosed": "the file has no close line, so the run did not finish"}.get(broken)
    if why:  # in floor's and budget's words (floor_check.incomplete)
        assert result["summary"][0] == f"tested-1 cannot be judged: {why}."
    else:  # "unreadable" has two causes; the words tell them apart
        cause = {"malformed": "it breaks the run-file format", "missing": "it cannot be read"}[broken]
        assert result["summary"][0].startswith(f"tested-1 cannot be judged: {cause}"), result["summary"]


def test_skip_names_the_kinds(capsys, tmp_path):
    code, result = bisect(capsys, tmp_path, [run(None)], *OPAQUE, "--bad-above", "10.000")
    assert (code, result["result"]["skip_reason"]) == (125, "missing"), result["summary"]
    assert result["summary"][0].endswith("its segment kinds are view."), result["summary"]


# INV-42

def stop_args(tmp_path, *flags):
    path = tmp_path / "t.csv"
    path.write_text(run(10.0), encoding="utf-8")
    return ["bisect", "--tested", str(path), *flags]


# words: the shortest fragment only that refusal prints, on standard error;
# --help and -h print their usage on standard output instead.
@pytest.mark.parametrize("flags, words", [
    (["--help"], "usage:"), (["-h"], "usage:"),
    # bisect takes no --version; the line is otherwise sound, so this is the one thing wrong with it.
    ([*OPAQUE, "--bad-above", "10", "--version"], "unrecognized arguments: --version"),
    ([*OPAQUE, "--bad-above", "abc"], "argument --bad-above: 'abc' is not a number"),
    ([*OPAQUE, "--bad-above", "1.0001"], "argument --bad-above: '1.0001' has more than three decimal places"),
    # The line ends there; the next case's sentence goes on with ", not both".
    ([*OPAQUE], "give --bad-above X, or --good FILE... and --bad FILE...\n"),
    ([*OPAQUE, "--bad-above", "10", "--good", "x.csv"], "and --bad FILE..., not both"),
    ([*OPAQUE, "--bad-above", "10", "--min-ms", "1"], "--min-ms sets the references' floor, so it does nothing"),
    ([*OPAQUE, "--bad-above", "10", "--min-mb", "1"], "--min-mb sets the references' floor, so it does nothing"),
    ([*OPAQUE, "--bad-above", "10", "--min-pct", "1"], "--min-pct sets the references' floor, so it does nothing"),
    (["--measure", "mem/heap", "--kind", "view", "--statistic", "p99", "--bad-above", "10"],
     "--statistic p99 is not for a mem measure"),
    (["--measure", "event/cut", "--kind", "view", "--bad-above", "10"],
     "--measure event/cut must be frame/NAME, cpu/NAME, gpu/NAME or mem/NAME"),
    (["--measure", "frame/fence_wait", "--kind", "view", "--bad-above", "10"],
     "--measure frame/fence_wait is not judged"),
    (["--measure", "gpu/opaque", "--bad-above", "10"],
     "one of the arguments --kind --segment --unsegmented is required"),
    (["--measure", "gpu/opaque", "--kind", "view", "--unsegmented", "--bad-above", "10"],
     "argument --unsegmented: not allowed with argument --kind"),
    ([*OPAQUE, "--dry-run", "1.0001", "--bad-above", "10"],
     "argument --dry-run: '1.0001' has more than three decimal places"),
    ([*OPAQUE, "--bad-above", "1000000000"], "'1000000000' must be below 1000000000 in size"),
    (["--measure", "frame/wall", "--kind", "view", "--depth", "1", "--bad-above", "10"],
     "--depth picks a pass's depth; a frame measure has none"),
    ([*OPAQUE, "--depth", "\u0663", "--bad-above", "10"], "argument --depth: '\u0663' must be a whole number"),
    (["--measure", "gpu/opaque", "--kind", "view:1", "--bad-above", "10"],
     "--kind view:1 is a segment; --segment view:1 judges one segment"),
    (["--measure", "gpu/opaque", "--segment", "view:", "--bad-above", "10"],
     "--segment view: must be KIND:ID, such as view:2"),
    (["--measure", "gpu/opaque", "--segment", ":2", "--bad-above", "10"], "--segment :2 must be KIND:ID"),
    (["--measure", "gpu/opaque", "--segment", "view", "--bad-above", "10"], "--segment view must be KIND:ID"),
    ([*OPAQUE, "--bad-above", "10", "extra.csv"], "unrecognized arguments: extra.csv"),
])
def test_stop_codes(capsys, tmp_path, flags, words):
    assert cli.main(stop_args(tmp_path, *flags)) == 128
    captured = capsys.readouterr()
    assert "Traceback" not in captured.err
    # Only --help prints on standard output: a stop's reason goes to standard error.
    assert captured.err or flags in (["--help"], ["-h"])
    assert words in (captured.out if words == "usage:" else captured.err)


@pytest.mark.parametrize("given", ["--good", "--bad"])
def test_good_and_bad_go_together(capsys, tmp_path, given):
    """§ 4.11: --good without --bad, or --bad without --good, stops, naming
    the pair."""
    assert cli.main(stop_args(tmp_path, *OPAQUE, given, "x.csv")) == 128
    assert "--good and --bad go together" in capsys.readouterr().err


def test_stop_before_the_command(capsys, tmp_path, monkeypatch):
    # A bare bisect stops on its missing arguments, whatever --version says.
    assert cli.main(["--version", "bisect"]) == 128
    assert "the following arguments are required: --measure" in capsys.readouterr().err
    assert cli.main(["--selftest", *stop_args(tmp_path, *OPAQUE, "--bad-above", "10")]) == 128
    assert "not a bisect" in capsys.readouterr().err
    assert cli.main(["bisect", *OPAQUE, "--bad-above", "10"]) == 128
    assert "give --tested FILE..." in capsys.readouterr().err
    # A check of a file named bisect is not a bisect command line: it exits 3, not 128.
    monkeypatch.chdir(tmp_path)
    assert cli.main(["check", "bisect"]) == 3
    # A command line that is otherwise sound still stops on --version.
    assert cli.main(["--version", *stop_args(tmp_path, *OPAQUE, "--bad-above", "10")]) == 128
    assert "--version and --selftest are not a bisect" in capsys.readouterr().err
    assert cli.main(["--json", *stop_args(tmp_path, *OPAQUE, "--bad-above", "abc")]) == 128
    assert "argument --bad-above: 'abc' is not a number" in capsys.readouterr().err


@pytest.mark.fault
def test_stop_on_an_internal_error(capsys, tmp_path, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("a bug")
    monkeypatch.setattr(ledger, "read", broken)  # an error while reading a run, not a file problem
    assert cli.main(stop_args(tmp_path, *OPAQUE, "--bad-above", "10")) == 128
    assert "RuntimeError: a bug" in capsys.readouterr().err
    monkeypatch.undo()
    monkeypatch.setattr(bisecting, "bisect", broken)
    assert cli.main(stop_args(tmp_path, *OPAQUE, "--bad-above", "10")) == 128
    assert "RuntimeError: a bug" in capsys.readouterr().err
    monkeypatch.undo()
    monkeypatch.setattr(render, "to_json", broken)
    assert cli.main(stop_args(tmp_path, *OPAQUE, "--bad-above", "10", "--json")) == 128
    assert "RuntimeError: a bug" in capsys.readouterr().err


def test_a_frame_measure_compare_does_not_judge_is_refused(capsys, tmp_path):
    """bisect judges the frame measures compare judges, and its refusal
    names them: a frame row such as fence_wait stops the bisect."""
    path = tmp_path / "tested.csv"
    path.write_text(run(1.0), encoding="utf-8")
    assert cli.main(["bisect", "--tested", str(path), "--measure", "frame/fence_wait", "--kind", "view",
                     "--bad-above", "1"]) == 128
    assert capsys.readouterr().err == ("frameledger: --measure frame/fence_wait is not judged; the frame measures "
                                       "are frame/cpu_span, frame/gpu_span, frame/wall\n")


def test_reference_refusal(capsys, tmp_path):
    good, bad = [10.0] * 3, [12.0] * 3
    code, result = references(capsys, tmp_path, good[:2], bad, "--dry-run", "11")
    assert code == 128 and "The good references are 2 runs" in result["summary"][0]
    code, result = references(capsys, tmp_path, good, bad[:2], "--dry-run", "11")
    assert code == 128 and "The bad references are 2 runs" in result["summary"][0]
    code, result = references(capsys, tmp_path, good, [run_text([("view:1", rows(12.0))] * 120, dropped=1)] * 3,
                              "--dry-run", "11")
    assert code == 128  # in floor's and budget's words (floor_check.incomplete)
    assert result["summary"][0] == ("bad-1 is a broken reference file: the writer dropped 1 row, so the file "
                                    "does not hold the whole run.")
    code, result = references(capsys, tmp_path, [run_text([("view:1", rows(10.0))] * 120, close=False)] * 3, bad,
                              "--dry-run", "11")
    assert code == 128
    assert result["summary"][0] == ("good-1 is a broken reference file: the file has no close line, so the run "
                                    "did not finish.")
    missing = cli.main(["bisect", "--dry-run", "11", *OPAQUE, "--good", *[str(tmp_path / "no.csv")] * 3,
                        "--bad", *[str(tmp_path / "no.csv")] * 3])
    assert missing == 128
    assert "good-1 is a broken reference file: it cannot be read" in capsys.readouterr().out
    wide = [run(10.0), run(10.0), run(10.0, resolution=[2560, 1440])]
    code, result = references(capsys, tmp_path, wide, bad, "--dry-run", "11")
    assert code == 128
    assert result["result"]["refused"][0]["field"] == "resolution"
    assert "The runs cannot be compared: resolution differs" in result["summary"][0]
    assert references(capsys, tmp_path, wide, bad, "--dry-run", "11",
                      "--override", "resolution=upscaler test")[0] == 0
    elsewhere = [run(11.5, scene="DM-Deck16")]
    code, result = references(capsys, tmp_path, good, bad, tested=elsewhere)
    assert code == 128 and "The runs cannot be compared: scene differs" in result["summary"][0]


# INV-43

def test_dry_run(capsys, tmp_path):
    code = cli.main(["bisect", "--dry-run", "10.001", *OPAQUE, "--bad-above", "10.000", "--json"])
    result = json.loads(capsys.readouterr().out)
    assert code == 1 and result["verdict"] == "bad" and result["result"]["dry_run"] is True
    assert result["summary"][-1].startswith("Dry run:")
    code = cli.main(["bisect", "--dry-run", "10.000", *OPAQUE, "--bad-above", "10.000", "--json"])
    result = json.loads(capsys.readouterr().out)
    assert code == 0 and result["verdict"] == "good"
    assert result["summary"][-1].startswith("Dry run:")
    assert code_of(capsys, tmp_path, [10.0], "--dry-run", "10", "--bad-above", "10") == 128
    assert "--dry-run judges a value instead of run files; give one or the other" in bisect.stderr
    code, result = references(capsys, tmp_path, [12.0] * 3, [10.0] * 3, "--dry-run", "11")
    assert code == 128 and "The references are the wrong way round" in result["summary"][0]


# INV-44

MEM = ["--measure", "mem/gpu_mb", "--kind", "view"]


def mem_run(gpu_mb, **header):
    return run_text([("view:1", rows(10.0, mem__gpu_mb=gpu_mb))] * 120, **header)


def test_mem_measure(capsys, tmp_path):
    frames = [("view:1", rows(10.0, mem__gpu_mb=mb)) for mb in (100.0, 500.0, 900.0)]
    frames += [("load:1", rows(10.0, mem__gpu_mb=9000.0))] * 2
    tested = [run_text(frames)]
    assert bisect(capsys, tmp_path, tested, *MEM, "--bad-above", "500.000")[0] == 0
    code, result = bisect(capsys, tmp_path, tested, *MEM, "--bad-above", "499.999")
    assert code == 1
    assert result["result"]["measure"]["unit"] == "MB"
    good = [mem_run(500.0)] * 3
    code, result = references(capsys, tmp_path, good, [mem_run(500.999)] * 3, "--min-pct", "0",
                              "--dry-run", "500", measure=MEM)
    assert code == 128 and "The references do not separate" in result["summary"][0]
    assert references(capsys, tmp_path, good, [mem_run(501.0)] * 3, "--min-pct", "0",
                      "--dry-run", "500", measure=MEM)[0] == 0
    ticked = [mem_run(500.0, gpu_tick_ns=5000000), *good[1:]]
    assert references(capsys, tmp_path, ticked, [mem_run(501.0)] * 3, "--min-pct", "0",
                      "--dry-run", "500", measure=MEM)[0] == 0
    # A floor in the wrong unit stops, though these references separate without it.
    assert references(capsys, tmp_path, good, [mem_run(501.0)] * 3, "--min-pct", "0", "--min-ms", "5",
                      "--dry-run", "500", measure=MEM)[0] == 128
    assert "--min-ms is in ms; a mem measure's floor is --min-mb" in bisect.stderr
    assert references(capsys, tmp_path, [10.0] * 3, [12.0] * 3, "--min-mb", "1", "--dry-run", "10")[0] == 128
    assert "--min-mb is in MB, for a mem measure; this measure's floor is --min-ms" in bisect.stderr


# INV-45

def test_warning_keeps_code(capsys, tmp_path):
    tested = [run(11.0, build_type="debug"), run(11.0, dirty=True)]
    code, result = bisect(capsys, tmp_path, tested, *OPAQUE, "--bad-above", "10.000",
                          "--override", "build_type=a Debug run on purpose")
    assert code == 1
    messages = {w["code"]: w["message"] for w in result["warnings"]}
    assert messages["debug_build"].startswith("tested-1:")
    assert messages["dirty_build"].startswith("tested-2:")


# INV-46

def test_depth(capsys, tmp_path):
    frames = [("view:1", {**rows(), ("gpu", "blur", 0): 2.0})] * 60
    frames += [("view:1", {**rows(), ("gpu", "blur", 1): 5.0})] * 60
    tested = [run_text(frames)]
    blur = ["--measure", "gpu/blur", "--kind", "view"]
    # FLED-0020: a tested run at two depths skips, naming them and --depth.
    code, result = bisect(capsys, tmp_path, tested, *blur, "--bad-above", "4.000")
    assert (code, result["result"]["skip_reason"]) == (125, "depth")
    assert "gpu/blur is at more than one depth (tested-1 at 0 and 1)" in result["summary"][0]
    assert "--depth" in result["summary"][0]
    assert bisect(capsys, tmp_path, tested, *blur, "--depth", "1", "--bad-above", "4.000")[0] == 1
    code, result = bisect(capsys, tmp_path, tested, *blur, "--depth", "0", "--bad-above", "4.000")
    assert (code, result["result"]["skip_reason"]) == (0, None)
    code, result = bisect(capsys, tmp_path, tested, *blur, "--depth", "2", "--bad-above", "4.000")
    assert (code, result["result"]["skip_reason"]) == (125, "missing")


# INV-47

def test_references_straddle(capsys, tmp_path):
    code, result = references(capsys, tmp_path, [10.0, 10.0, 10.9], [11.0, 11.2, 11.3], "--dry-run", "10")
    assert code == 128
    assert "good-3" in result["summary"][0]
    code, result = references(capsys, tmp_path, [10.0] * 3, [11.0, 12.0, 12.5], "--dry-run", "10")
    assert code == 128
    assert "The references straddle their own midpoint of 11.000 ms: bad-1 at 11.000" in result["summary"][0]
    assert references(capsys, tmp_path, [10.0] * 3, [11.001, 12.0, 12.5], "--dry-run", "10")[0] == 0


# INV-48

def test_frames_chosen(capsys, tmp_path):
    views = [("view:1", rows(10.0))] * 200 + [("view:2", rows(14.0))] * 100
    tested = [run_text(views)]
    assert bisect(capsys, tmp_path, tested, "--measure", "gpu/opaque", "--segment", "view:2",
                  "--bad-above", "12.000")[0] == 1
    assert bisect(capsys, tmp_path, tested, *OPAQUE, "--bad-above", "12.000")[0] == 0
    code, result = bisect(capsys, tmp_path, tested, "--measure", "gpu/opaque", "--segment", "view:3",
                          "--bad-above", "12.000")
    assert (code, result["result"]["skip_reason"]) == (125, "missing"), result["summary"]
    mixed = [run_text([("", rows(8.0))] * 50 + views)]
    assert bisect(capsys, tmp_path, mixed, "--measure", "gpu/opaque", "--unsegmented",
                  "--bad-above", "9.000")[0] == 0
    # Over 1000 walls, as --statistic p99 needs (FLED-0076).
    walls = [("view:1", {**rows(), ("frame", "wall", 0): 16.0})] * 990
    walls += [("view:1", {**rows(), ("frame", "wall", 0): 40.0})] * 11 + [("view:1", rows())]
    wall = ["--measure", "frame/wall", "--kind", "view", "--bad-above", "30.000"]
    assert bisect(capsys, tmp_path, [run_text(walls)], *wall, "--statistic", "p99")[0] == 1
    assert bisect(capsys, tmp_path, [run_text(walls)], *wall)[0] == 0
    # Ten 40.000 in 1001 walls: rank 991 is 16.000, so the p99 is not among the slowest frames.
    one = [("view:1", {**rows(), ("frame", "wall", 0): 16.0})] * 991
    one += [("view:1", {**rows(), ("frame", "wall", 0): 40.0})] * 10 + [("view:1", rows())]
    assert bisect(capsys, tmp_path, [run_text(one)], *wall, "--statistic", "p99")[0] == 0
    # A run's median is report's nearest rank, the lower middle: 10.000, not 11.000.
    halves = [run_text([("view:1", rows(10.0))] * 60 + [("view:1", rows(12.0))] * 60)]
    assert bisect(capsys, tmp_path, halves, *OPAQUE, "--bad-above", "10.000")[0] == 0
    code, result = bisect(capsys, tmp_path, tested, "--measure", "gpu/opaque", "--segment", "view:2",
                          "--bad-above", "12.000")
    assert result["result"]["measure"]["segment_kind"] == "view"
    assert result["result"]["measure"]["segment"] == "view:2"


# INV-49

def test_runs_must_match(capsys, tmp_path):
    tested = [run(11.0), run(11.0, resolution=[2560, 1440]), run(11.0)]
    code, result = bisect(capsys, tmp_path, tested, *OPAQUE, "--bad-above", "10")
    assert code == 128 and "The runs cannot be compared: resolution differs" in result["summary"][0]
    override = ["--override", "resolution=upscaler test"]
    code, result = bisect(capsys, tmp_path, tested, *OPAQUE, "--bad-above", "10", *override)
    assert code == 1
    assert "resolution" in result["summary"][0] and "upscaler test" in result["summary"][0]
    code, result = bisect(capsys, tmp_path, [run(11.0)], *OPAQUE, "--bad-above", "10", *override)
    assert [w["code"] for w in result["warnings"]] == ["override_unused"]
    wide = [run(11.5, resolution=[2560, 1440])]
    code, result = references(capsys, tmp_path, [10.0] * 3, [12.0] * 3, tested=wide)
    assert code == 128 and "The runs cannot be compared: resolution differs" in result["summary"][0]
    assert references(capsys, tmp_path, [10.0] * 3, [12.0] * 3, *override, tested=wide)[0] == 1
    # The references use the override, so it is not unused though the tested run matches them all.
    mixed = [run(10.0), run(10.0), run(10.0, resolution=[2560, 1440])]
    code, result = references(capsys, tmp_path, mixed, [12.0] * 3, *override, tested=[11.5])
    assert code == 1 and "override_unused" not in [w["code"] for w in result["warnings"]]
    # A dry run warns on an override no reference needs (Vestige).
    code, result = references(capsys, tmp_path, [10.0] * 3, [12.0] * 3, *override, "--dry-run", "11")
    assert [w["code"] for w in result["warnings"]] == ["override_unused"]


# INV-50

def test_reference_floor(capsys, tmp_path):
    good, bad = [10.0] * 3, [10.4] * 3
    assert references(capsys, tmp_path, good, bad, "--dry-run", "10")[0] == 0
    floor = "The references do not separate: the bad runs' centre of 10.400 ms against the good runs' 10.000 ms"
    code, result = references(capsys, tmp_path, good, bad, "--min-ms", "0.500", "--dry-run", "10")
    assert code == 128 and floor in result["summary"][0] and "the floor of 0.500 ms" in result["summary"][0]
    ticked = [run(10.4), run(10.4), run(10.4, gpu_tick_ns=500000)]  # the tick in bad-3
    code, result = references(capsys, tmp_path, good, ticked, "--dry-run", "10")
    assert code == 128 and floor in result["summary"][0] and "the floor of 0.500 ms" in result["summary"][0]
    # Two ticks: the largest, 0.500, is the floor; the smaller, 0.200, would pass.
    two = [run(10.0, gpu_tick_ns=200000), run(10.0), run(10.0)]
    code, result = references(capsys, tmp_path, two, ticked, "--dry-run", "10")
    assert code == 128 and floor in result["summary"][0] and "the floor of 0.500 ms" in result["summary"][0]
    assert references(capsys, tmp_path, two, bad, "--dry-run", "10")[0] == 0

    def sim(value, **header):
        return run_text([("view:1", {**rows(), ("cpu", "sim", 0): value})] * 120, **header)
    cpu = ["--measure", "cpu/sim", "--kind", "view"]
    assert references(capsys, tmp_path, [sim(10.0, gpu_tick_ns=500000), sim(10.0), sim(10.0)],
                      [sim(10.4)] * 3, "--dry-run", "10", measure=cpu)[0] == 0


# INV-51

def test_tested_straddle(capsys, tmp_path):
    good, bad = [10.0] * 3, [12.0] * 3
    code, result = references(capsys, tmp_path, good, bad, tested=[10.9, 11.0, 11.1])
    assert code == 0
    straddle = [w["message"] for w in result["warnings"] if w["code"] == "tested_straddle"]
    assert len(straddle) == 1 and all(v in straddle[0] for v in ("10.900", "11.000", "11.100"))
    code, result = references(capsys, tmp_path, good, bad, "--skip-straddle", tested=[10.9, 11.0, 11.1])
    assert (code, result["result"]["skip_reason"]) == (125, "straddle"), result["summary"]
    for flags in ([], ["--skip-straddle"]):
        code, result = references(capsys, tmp_path, good, bad, *flags, tested=[11.001, 11.1, 11.2])
        assert code == 1
        assert "tested_straddle" not in [w["code"] for w in result["warnings"]]
    code, result = bisect(capsys, tmp_path, [run(10.0), run(10.001)], *OPAQUE, "--bad-above", "10.000")
    assert "tested_straddle" in [w["code"] for w in result["warnings"]]
    # Unsorted, the first and last are both above; all at or below never straddle.
    code, result = references(capsys, tmp_path, good, bad, tested=[11.1, 10.9, 11.2])
    assert "tested_straddle" in [w["code"] for w in result["warnings"]]
    code, result = references(capsys, tmp_path, good, bad, tested=[10.9, 10.95, 11.0])
    assert code == 0 and "tested_straddle" not in [w["code"] for w in result["warnings"]]
    code, result = bisect(capsys, tmp_path, [run(10.001)], *OPAQUE, "--bad-above", "10.000")
    assert result["warnings"] == []
    assert cli.main(["bisect", "--dry-run", "10", *OPAQUE, "--bad-above", "10", "--skip-straddle"]) == 128
    assert "--skip-straddle needs tested runs, and a dry run has none" in capsys.readouterr().err


def test_a_straddle_skip_says_its_warnings(capsys, tmp_path):
    """§ 4.11's opening sentences: why it skips, then one per kind of
    warning, so a --skip-straddle skip says the warnings its JSON holds."""
    tested = [run(10.0, dirty=True), run(10.001)]
    code, result = bisect(capsys, tmp_path, tested, *OPAQUE, "--bad-above", "10.000", "--skip-straddle")
    assert (code, result["result"]["skip_reason"]) == (125, "straddle"), result["summary"]
    assert [w["code"] for w in result["warnings"]] == ["dirty_build"]
    said = result["summary"]
    assert said[0].startswith("The tested runs fall on both sides of the line")
    assert said[1].startswith("Warning: tested-1:") and said[-1] == bisecting.SKIP_SENTENCE, said


def test_text_names_the_verdict(capsys, tmp_path):
    path = tmp_path / "t.csv"
    path.write_text(run(12.3), encoding="utf-8")
    assert cli.main(["bisect", "--tested", str(path), *OPAQUE, "--bad-above", "11.000"]) == 1
    out = capsys.readouterr().out
    assert "gpu/opaque median in view segments is 12.300 ms, above the threshold of 11.000 ms: " \
           "bad (exit 1)." in out


def test_runs_table_fits_long_names(capsys, tmp_path):
    """The runs table keeps its columns lined up from tested-10 on, the
    first name wider than the usual 8 characters."""
    paths = []
    for i in range(1, 11):
        path = tmp_path / f"t{i}.csv"
        path.write_text(run(12.3), encoding="utf-8")
        paths.append(str(path))
    assert cli.main(["bisect", "--tested", *paths, *OPAQUE, "--bad-above", "11.000"]) == 1
    lines = capsys.readouterr().out.split("Runs, with their ms:\n")[1].splitlines()
    values = [line.index("12.300") for line in lines if line.startswith("  tested-")]
    assert len(values) == 10 and len(set(values)) == 1, lines


# INV-41: every tested run is checked, and an empty or headerless file skips.

@pytest.mark.parametrize("text", ["", "# frameledger {\"schema\":1}\n",
                                  "\x00\xff binary garbage\n",
                                  run(20.0).replace('"dirty": false, ', "")])
def test_skip_broken_headers(capsys, tmp_path, text):
    code, result = bisect(capsys, tmp_path, [text], *OPAQUE, "--bad-above", "10.000")
    assert (code, result["result"]["skip_reason"]) == (125, "unreadable"), result["summary"]
    assert result["summary"][-1] == "This commit is skipped (exit 125)."


def test_skip_any_tested_run(capsys, tmp_path):
    whole = run(20.0)
    cases = [(run_text([("view:1", rows(20.0))] * 120, dropped=1), "incomplete", "the writer dropped 1 row"),
             (run(20.0).replace("20.000", "abc", 1), "unreadable", "it breaks the run-file format"),
             (run(None), "missing", "has no gpu/opaque")]
    for broken, reason, words in cases:
        code, result = bisect(capsys, tmp_path, [whole, broken, whole], *OPAQUE, "--bad-above", "10.000")
        assert (code, result["result"]["skip_reason"]) == (125, reason), result["summary"]
        assert words in result["summary"][0], result["summary"]
    unclosed = run_text([("view:1", rows(20.0))] * 120, close=False)
    code, result = bisect(capsys, tmp_path, [unclosed, whole, unclosed], *OPAQUE, "--bad-above", "10.000")
    assert (code, result["result"]["skip_reason"]) == (125, "incomplete"), result["summary"]
    assert [s.split(" ")[0] for s in result["summary"][:2]] == ["tested-1", "tested-3"]
    code, result = bisect(capsys, tmp_path, [run(10.0)], "--measure", "gpu/opaque", "--segment", "view:9",
                          "--bad-above", "10.000")
    assert (code, result["result"]["skip_reason"]) == (125, "missing"), result["summary"]
    assert "its segments are view:1" in result["summary"][0]


def test_a_broken_runs_entry_has_every_key(capsys, tmp_path):
    """FLED-0041 § 4.5: a run that breaks the format gives the short entry,
    with every key a readable run's entry has, the rest null."""
    code, result = bisect(capsys, tmp_path, [run(20.0), "not a run\n"], *OPAQUE, "--bad-above", "10.000")
    whole, broken = result["result"]["runs"]
    assert code == 125 and list(broken) == list(whole)
    assert {k for k, v in broken.items() if v is not None} == {"name", "set", "path"}


# INV-42: a broken reference stops, by name and without its path.

def test_broken_references(capsys, tmp_path):
    good, bad = [10.0] * 3, [12.0] * 3
    unclosed = run_text([("view:1", rows(10.0))] * 120, close=False)
    for broken in (unclosed, run(10.0).replace("10.000", "abc", 1), run(None), ""):
        code, result = references(capsys, tmp_path, [broken, *good[1:]], bad, "--dry-run", "11")
        assert code == 128
        assert result["summary"][0].startswith("good-1 ")
    code = cli.main(["bisect", "--dry-run", "11", *OPAQUE, "--good", str(tmp_path / "gone.csv"),
                     *[str(tmp_path / "gone.csv")] * 2, "--bad", *[str(tmp_path / "gone.csv")] * 3, "--json"])
    result = json.loads(capsys.readouterr().out)
    assert code == 128
    assert result["summary"][0].startswith("good-1 is a broken reference file: it cannot be read")
    assert str(tmp_path) not in " ".join(result["summary"])


# INV-46: one depth across runs.

def test_one_depth_across_runs(capsys, tmp_path):
    blur = ["--measure", "gpu/blur", "--kind", "view"]

    def at(depth, value):
        return run_text([("view:1", {**rows(), ("gpu", "blur", depth): value})] * 120)
    shallow, deep = [at(0, 2.0)] * 3, [at(0, 5.0)] * 3
    # FLED-0020: a tested run at another depth from the references skips,
    # naming both; references at two depths still stop.
    code, result = references(capsys, tmp_path, shallow, deep, tested=[at(1, 5.0)], measure=blur)
    assert (code, result["result"]["skip_reason"]) == (125, "depth")
    assert "tested-1 at 1; the references at 0" in result["summary"][0]
    code, result = references(capsys, tmp_path, shallow, deep, tested=[at(0, 5.0), at(1, 5.0)],
                              measure=blur)
    assert (code, result["result"]["skip_reason"]) == (125, "depth")
    code, result = references(capsys, tmp_path, shallow, [at(1, 5.0)] * 3, "--dry-run", "3", measure=blur)
    assert code == 128 and "gpu/blur is at more than one depth" in result["summary"][0]
    assert references(capsys, tmp_path, shallow, deep, tested=[at(0, 5.0)], measure=blur)[0] == 1
    # Threshold mode has no references: one depth is judged, whichever it is (UT Ants).
    assert bisect(capsys, tmp_path, [at(1, 5.0)], *blur, "--bad-above", "4.000")[0] == 1
    # A missing measure is the earlier skip class, beside a run at another depth.
    code, result = references(capsys, tmp_path, shallow, deep, tested=[run(5.0), at(1, 5.0)],
                              measure=blur)
    assert (code, result["result"]["skip_reason"]) == (125, "missing")


# INV-53

def test_file_lists(capsys, tmp_path):
    tested = tmp_path / "t1.csv"
    tested.write_text(run(11.5), encoding="utf-8")
    refs = []
    for name, value in (("g1", 10.0), ("g2", 10.0), ("g3", 10.0), ("b1", 12.0), ("b2", 12.0), ("b3", 12.0)):
        path = tmp_path / f"{name}.csv"
        path.write_text(run(value), encoding="utf-8")
        refs.append(str(path))
    code = cli.main(["bisect", "--tested", str(tested), *OPAQUE, "--good", *refs[:3], "--bad", *refs[3:],
                     str(tested), "--json"])
    result = json.loads(capsys.readouterr().out)
    assert code == 1
    assert [r["name"] for r in result["result"]["runs"]][-2:] == ["bad-4", "tested-1"]
    assert [r["value"] for r in result["result"]["runs"]] == [10, 10, 10, 12, 12, 12, 11.5, 11.5]
    assert cli.main(["bisect", str(tested), *OPAQUE, "--bad-above", "10"]) == 128
    assert f"unrecognized arguments: {tested}" in capsys.readouterr().err
    code, result = bisect(capsys, tmp_path, [""], *OPAQUE, "--bad-above", "10")
    assert str(tmp_path) not in " ".join(result["summary"])


def test_long_path_is_cut_in_the_runs_table(capsys, tmp_path):
    """§ 4.8: in plain text bisect's runs table cuts a line, path included,
    to the width with "..." at its right; --json holds the path whole."""
    deep = tmp_path / ("d" * 120)
    deep.mkdir()
    code, result = bisect(capsys, deep, [run(10.0)], *OPAQUE, "--bad-above", "12")
    path = str(deep / "tested-1.csv")
    assert code == 0 and result["result"]["runs"][0]["path"] == path
    assert cli.main(["bisect", "--tested", path, *OPAQUE, "--bad-above", "12"]) == 0
    line = next(line for line in capsys.readouterr().out.splitlines() if line.startswith("  tested-1 "))
    assert len(line) == render.WIDTH and line.endswith("...") and path not in line
    assert path.startswith(line[:-3].split()[-1])  # the path's start, cut at the right


# The whole-codebase review of 2026-12-23.

def test_a_run_given_twice_stops(capsys, tmp_path):
    """One noisy good run given three times would move the line alone."""
    path = tmp_path / "good.csv"
    path.write_text(run(10.9), encoding="utf-8")
    bads = []
    for i in range(3):
        bads.append(tmp_path / f"bad-{i}.csv")
        bads[-1].write_text(run(12.0), encoding="utf-8")
    code = cli.main(["bisect", *OPAQUE, "--dry-run", "11.2", "--good", *[str(path)] * 3, "--bad", *map(str, bads)])
    assert code == 128 and "--good takes each file once" in capsys.readouterr().err


@pytest.mark.parametrize("command, flag, code", [
    ("bisect", "--tested", 128), ("bisect", "--good", 128), ("bisect", "--bad", 128), ("compare", "--new", 3),
])
def test_a_run_list_given_twice_stops(capsys, command, flag, code):
    """argparse would keep the last list alone, and the first would go
    unjudged, unsaid."""
    assert cli.main([command, flag, "a.csv", flag, "b.csv"]) == code
    assert f"{flag}: is given twice" in capsys.readouterr().err


def test_one_run_is_compared_with_nothing(capsys, tmp_path):
    assert bisect(capsys, tmp_path, [run(9.0, inputs=[])], *OPAQUE, "--bad-above", "10.000")[0] == 0


def test_a_stop_after_the_values_shows_them(capsys, tmp_path):
    code, out = references(capsys, tmp_path, [10.0] * 3, [10.2] * 3, "--dry-run", "10.1")
    assert code == 128 and [r["value"] for r in out["result"]["runs"]] == [10.0] * 3 + [10.2] * 3


def test_a_huge_tick_is_a_sentence(capsys, tmp_path):
    wide = [run(10.0, gpu_tick_ns=1e300)] * 3
    code, out = references(capsys, tmp_path, wide, [12.0] * 3, "--dry-run", "11")
    assert code == 128 and out is not None


def test_an_empty_kind_stops(capsys, tmp_path):
    code, _ = bisect(capsys, tmp_path, [run(9.0)], "--measure", "gpu/opaque", "--kind", "", "--bad-above", "10.000")
    assert code == 128 and "--kind needs a segment kind" in bisect.stderr


def test_no_run_read_leaves_no_warmup_out(capsys, tmp_path):
    code = cli.main(["bisect", "--tested", str(tmp_path / "gone.csv"), *OPAQUE, "--bad-above", "10.000",
                     "--warmup-s", "2"])
    assert code == 125 and "are left out" not in capsys.readouterr().out


def test_a_tested_run_under_load_is_named(capsys, tmp_path):
    """The verdict stands, and the warning gives the peak and its limit."""
    loaded = run(12.0, load={"start": 0.1, "end": 0.1, "peak": 0.95})
    at_the_limits = run(12.0, load={"start": 0.1, "end": 0.1, "peak": 0.25},
                        gpu_busy_pct={"start": 1, "end": 1, "peak": 20})
    code, result = bisect(capsys, tmp_path, [at_the_limits, loaded, run(12.0)], *OPAQUE, "--bad-above", "10")
    assert code == 1
    assert [(w["code"], w["message"]) for w in result["warnings"]] == [
        ("under_load", "tested-2: the run was taken under load, so other work may have slowed it: "
                       "load.peak 0.95, above 0.25")]


def test_one_run_alone_needs_no_comparable_value(capsys, tmp_path):
    odd = run(9.0, must_match=["extra.k"], extra={"k": "HUGE"}).replace('"HUGE"', "1e999")
    assert bisect(capsys, tmp_path, [odd], *OPAQUE, "--bad-above", "10.000")[0] == 0
    code, out = bisect(capsys, tmp_path, [run(9.0)], *OPAQUE, "--bad-above", "10.000", "--override", "device=moved")
    assert code == 0 and [w["code"] for w in out["warnings"]] == ["override_unused"]
