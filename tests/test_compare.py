"""Comparing labelled sets of runs (S4, S5's refusal half, S16).

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-30 to
INV-37, the rules of § 4.10. Every run is built here: each frame of a
run carries the same rows, so a measure's per-run value is the value
written.
"""

import json

import pytest

import cli
import compare as comparing
import render
import run_files
from compare_runs import HEADER, alike, compare, new, old, run_text, runs
from run_files import write_runs


def verdicts(result):
    return {(m["category"], m["name"], m["statistic"]): m["verdict"]
            for m in result["result"]["measures"]}


def test_same_build_and_known_slowdown(capsys, tmp_path):
    """INV-30: two sets from one build report no difference; a known
    slowdown is reported, and named in the verdict sentence (S4)."""
    code, result = compare(capsys, tmp_path, old([10.0, 10.01, 10.02]), new([10.01, 10.02, 10.03]))
    assert (code, result["verdict"]) == (0, "pass")
    assert set(verdicts(result).values()) == {"unchanged"}
    assert len(verdicts(result)) == 8  # wall median and p99, two spans, sim, opaque, two remainders

    code, result = compare(capsys, tmp_path, old([10.0, 10.01, 10.02]), new([11.0, 11.01, 11.02]))
    assert (code, result["verdict"]) == (1, "fail")
    judged = verdicts(result)
    assert judged.pop(("gpu", "opaque", "median")) == "slower"
    assert judged.pop(("gpu", "gpu_remainder", "median")) == "faster"
    assert set(judged.values()) == {"unchanged"}
    opaque = next(m for m in result["result"]["measures"] if m["name"] == "opaque")
    assert opaque["change"] == 1.0
    assert any("gpu/opaque" in s and "slower" in s for s in result["summary"])


def test_pass_judged_by_own_spread(capsys, tmp_path):
    """INV-31: a pass that moved is found though the frame total is too
    noisy to judge (S16); a noisy total alone is inconclusive, and so is
    one whose only segment kind has under 100 measured frames (FLED-0137)."""
    def sets(old_opaque, new_opaque, frames=120):
        def make(walls, opaques, start):
            return [run_text(alike(o, wall=w, gpu_span=25.0), frames=frames, run_id=f"r{start}{i}",
                             started_utc=f"2026-10-26T12:{start + 2 * i:02d}:00Z")
                    for i, (w, o) in enumerate(zip(walls, opaques, strict=True))]
        return make([24.9, 28.0, 32.6], old_opaque, 0), make([25.9, 29.0, 33.6], new_opaque, 1)

    code, result = compare(capsys, tmp_path, *sets([18.2, 18.25, 18.3], [19.5, 19.55, 19.6]))
    assert (code, result["verdict"]) == (1, "fail")
    assert verdicts(result)[("gpu", "opaque", "median")] == "slower"
    wall = next(m for m in result["result"]["measures"]
                if m["name"] == "wall" and m["statistic"] == "median")
    assert (wall["verdict"], wall["change"], wall["spread"], wall["floor"]) == \
        ("noisy", 1.0, 7.7, 0.84)

    code, result = compare(capsys, tmp_path, *sets([18.2, 18.25, 18.3], [18.2, 18.25, 18.3]))
    assert (code, result["verdict"]) == (2, "inconclusive")

    code, result = compare(capsys, tmp_path, *sets([18.2, 18.25, 18.3], [18.2, 18.25, 18.3], 100))
    assert (code, result["verdict"]) == (2, "inconclusive")
    assert any(s.startswith("Every segment kind is short") and "view" in s for s in result["summary"])


@pytest.mark.parametrize("frames, code", [(100, 2), (99, 0)])
def test_a_kind_of_100_frames_is_judged(capsys, tmp_path, frames, code):
    """A noisy kind beside a long steady one: judged from 100 frame/wall
    values on, passed over below that."""
    def set_of(walls, start):
        return [run_files.run_text(
            {**HEADER, "run_id": f"r{start}{i}", "started_utc": f"2026-10-26T12:{start + 2 * i:02d}:00Z"},
            [("view:1", alike(10.0, wall=wall))] * frames + [("spot:1", alike(10.0))] * 150)
            for i, wall in enumerate(walls)]
    got, _ = compare(capsys, tmp_path, set_of([24.9, 28.0, 32.6], 0), set_of([25.9, 29.0, 33.6], 1))
    assert got == code


def test_floor(capsys, tmp_path):
    """INV-32: a change beyond the spread but under the floor is unchanged;
    gpu_tick_ns raises the floor of gpu passes and frame/gpu_span."""
    code, result = compare(capsys, tmp_path, old([10.0] * 3), new([10.04] * 3))
    assert code == 0 and verdicts(result)[("gpu", "opaque", "median")] == "unchanged"
    flags = ("--min-ms", "0.010", "--min-pct", "0")
    code, result = compare(capsys, tmp_path, old([10.0] * 3), new([10.04] * 3), *flags)
    assert code == 1 and verdicts(result)[("gpu", "opaque", "median")] == "slower"

    ticked = old([10.0] * 3)
    ticked[0] = ticked[0].replace('"schema": 1', '"schema": 1, "gpu_tick_ns": 100000')
    code, result = compare(capsys, tmp_path, ticked, new([10.04] * 3), *flags)
    assert code == 0 and verdicts(result)[("gpu", "opaque", "median")] == "unchanged"

    # The largest tick among all the runs counts, so a new run's does too.
    after = new([10.04] * 3)
    after[0] = after[0].replace('"schema": 1', '"schema": 1, "gpu_tick_ns": 100000')
    code, result = compare(capsys, tmp_path, old([10.0] * 3), after, *flags)
    assert code == 0 and verdicts(result)[("gpu", "opaque", "median")] == "unchanged"

    span = new([alike(10.0, gpu_span=12.04)] * 3)
    code, result = compare(capsys, tmp_path, old([10.0] * 3), span, *flags)
    assert verdicts(result)[("frame", "gpu_span", "median")] == "slower"
    code, result = compare(capsys, tmp_path, ticked, span, *flags)
    assert verdicts(result)[("frame", "gpu_span", "median")] == "unchanged"


@pytest.mark.parametrize("slower, verdict", [(1.049, "unchanged"), (1.05, "slower")])
def test_the_default_floor_on_a_small_pass(capsys, tmp_path, slower, verdict):
    """At a centre of 1 ms the 3% is 0.030, so the default --min-ms, 0.050, is the floor."""
    _, result = compare(capsys, tmp_path, old([1.0] * 3), new([slower] * 3))
    assert verdicts(result)[("gpu", "opaque", "median")] == verdict


def test_huge_min_pct_is_exit_3(capsys, tmp_path):
    """FLED-0023, Vestige: a --min-pct of 1000000000 or more is exit 3
    with a sentence, not a traceback; just below it is judged."""
    for huge in ("1e400", "9" * 5000, "1000000000"):
        code, result = compare(capsys, tmp_path, old([10.0] * 3), new([10.04] * 3), "--min-pct", huge)
        assert (code, result) == (3, None), huge[:10]
        # An overlong value is cut in the message, so its start and the reason are checked apart.
        assert f"argument --min-pct: '{huge[:20]}" in compare.stderr, huge[:10]
        assert "' must be below 1000000000" in compare.stderr, huge[:10]
    code, result = compare(capsys, tmp_path, old([10.0] * 3), new([10.04] * 3),
                           "--min-pct", "999999999.999")
    assert code == 0 and verdicts(result)[("gpu", "opaque", "median")] == "unchanged"


def test_refusal_and_override(capsys, tmp_path):
    """INV-33: a compare-blocking field that differs refuses (exit 3);
    an override with a reason allows it and is named first (S5)."""
    same = [10.0, 10.01, 10.02]
    wide = new(same)
    wide[1] = wide[1].replace('"resolution": [1920, 1080]', '"resolution": [2560, 1440]')
    code, result = compare(capsys, tmp_path, old(same), wide)
    assert (code, result["verdict"]) == (3, "error")
    assert result["result"]["refused"] == [{"field": "resolution", "values": {
        "old-1": [1920, 1080], "old-2": [1920, 1080], "old-3": [1920, 1080],
        "new-1": [1920, 1080], "new-2": [2560, 1440], "new-3": [1920, 1080]}}]
    assert "resolution" in result["summary"][0] and "--override" in result["summary"][0]

    override = ("--override", "resolution=upscaler test")
    code, result = compare(capsys, tmp_path, old(same), wide, *override)
    assert (code, result["overrides"]) == (0, [{"field": "resolution", "reason": "upscaler test"}])
    assert "resolution" in result["summary"][0] and "upscaler test" in result["summary"][0]

    code, result = compare(capsys, tmp_path, old(same), new(same), *override)
    assert code == 0 and "upscaler test" in result["summary"][0]
    assert "override_unused" in {w["code"] for w in result["warnings"]}

    scaled = list(wide)
    scaled[0] = scaled[0].replace('"render_scale": 1.0', '"render_scale": 0.5')
    code, result = compare(capsys, tmp_path, old(same), scaled, *override)
    assert code == 3 and "upscaler test" in result["summary"][0]
    assert "render_scale" in result["summary"][1]

    for field, changed in (("inputs", {"inputs": []}), ("vsync", {"vsync": True}),
                           ("scene", {"scene": "nave"})):
        if field == "inputs":
            sets = old(same, **changed), new(same, **changed)
        else:
            sets = old(same), new(same, **changed)
        code, result = compare(capsys, tmp_path, *sets)
        assert code == 3 and [r["field"] for r in result["result"]["refused"]] == [field]

    for bad, words in (("pipelined=x", "'pipelined' is not a compare-blocking field"),
                       ("resolution=", "--override resolution needs a reason")):
        assert compare(capsys, tmp_path, old(same), new(same), "--override", bad)[0] == 3
        assert words in compare.stderr, bad


def test_incomplete_run(capsys, tmp_path):
    """INV-34: dropped rows or a missing close line make the compare
    inconclusive, whatever the measures say, and the first sentence says so."""
    slow = new([11.0, 11.01, 11.02])
    slow[0] = slow[0].replace('"rows_dropped":0', '"rows_dropped":3')
    code, result = compare(capsys, tmp_path, old([10.0, 10.01, 10.02]), slow)
    assert (code, result["verdict"]) == (2, "inconclusive")
    assert "new-1" in result["summary"][0] and "3 rows" in result["summary"][0]

    unclosed = old([10.0, 10.01, 10.02])
    unclosed[1] = unclosed[1].rsplit("# frameledger-close", 1)[0]
    code, result = compare(capsys, tmp_path, unclosed, new([11.0, 11.01, 11.02]))
    assert (code, result["verdict"]) == (2, "inconclusive")
    assert "old-2" in result["summary"][0]


def test_interleaving(capsys, tmp_path):
    """INV-35: not_interleaved warns when one set ran wholly before the
    other, judged on started_utc, and changes no verdict."""
    same = [10.0, 10.01, 10.02]
    code, result = compare(capsys, tmp_path, old(same), new(same))
    assert code == 0 and "not_interleaved" not in {w["code"] for w in result["warnings"]}

    later = [text.replace("T12:", "T13:") for text in new(same)]
    code, result = compare(capsys, tmp_path, old(same), later)
    assert code == 0 and "not_interleaved" in {w["code"] for w in result["warnings"]}

    # Given in an order that looks sequential, started interleaved: no warning.
    code, result = compare(capsys, tmp_path, old(same)[::-1], new(same)[::-1])
    assert "not_interleaved" not in {w["code"] for w in result["warnings"]}


def test_runs_and_unmatched(capsys, tmp_path):
    """INV-36: a set of two runs exits 3; a measure some runs lack is
    listed in unmatched and judged nowhere."""
    assert compare(capsys, tmp_path, old([10.0, 10.01]), new([10.0, 10.01, 10.02]))[0] == 3
    assert "--old has 2 runs; each set needs at least 3" in compare.stderr

    extra = new([10.0, 10.01, {**alike(10.02), ("gpu", "bloom"): 1.0}])
    code, result = compare(capsys, tmp_path, old([10.0, 10.01, 10.02]), extra)
    assert code == 0
    assert result["result"]["unmatched"] == [{"segment_kind": "view", "category": "gpu",
                                              "name": "bloom", "depth": 0, "statistic": "median",
                                              "unit": "ms", "present_in": ["new-3"]}]
    assert ("gpu", "bloom", "median") not in verdicts(result)


def test_static_diff(capsys, tmp_path):
    """INV-37: the static diff lists each dotted key that differs, with every
    run's exact string, and no key that is the same in all."""
    static = {"pipelines": {"opaque": {"vgprs": "64", "waves": "8"}}, "draws": "120"}
    changed = {"pipelines": {"opaque": {"vgprs": "72", "waves": "8"}}, "draws": "120"}
    sets = old([10.0] * 3, static=static), new([10.0] * 3, static=static)
    sets[1][1] = sets[1][1].replace(json.dumps(static), json.dumps(changed))
    code, result = compare(capsys, tmp_path, *sets)
    values = {f"{s}-{i}": "64" for s in ("old", "new") for i in (1, 2, 3)}
    assert result["result"]["static_diff"] == [{"key": "pipelines.opaque.vgprs",
                                                "values": {**values, "new-2": "72"}}]


def test_static_diff_text(capsys, tmp_path):
    """INV-87: the text lists 20 differing static facts, a key a run lacks
    as "absent", then says how many more the JSON holds."""
    static = {f"k{i:02d}": "a" for i in range(21)}
    changed = {f"k{i:02d}": "b" for i in range(1, 21)}
    sets = old([10.0] * 3, static=static), new([10.0] * 3, static=static)
    sets[1][1] = sets[1][1].replace(json.dumps(static), json.dumps(changed))
    # The helper writes old-1.csv to new-3.csv, which the text run below
    # reads; its JSON is test_static_diff's subject, not this test's.
    code, _ = compare(capsys, tmp_path, *sets)
    runs = [f"{s}-{i}" for s in ("old", "new") for i in (1, 2, 3)]
    assert cli.main(["compare", "--old", *(str(tmp_path / f"{r}.csv") for r in runs[:3]),
                     "--new", *(str(tmp_path / f"{r}.csv") for r in runs[3:])]) == code == 0
    text = capsys.readouterr().out
    shown = ["Static facts that differ between runs:",
             "  k00: old-1 a, old-2 a, old-3 a, new-1 a, new-2 absent, new-3 a",
             *(f"  k{i:02d}: old-1 a, old-2 a, old-3 a, new-1 a, new-2 b, new-3 a" for i in range(1, 20)),
             "  1 more: see --json."]
    assert text.endswith("\n".join(shown) + "\n"), text


def test_long_path_is_cut_in_the_runs_table(capsys, tmp_path):
    """§ 4.8: in plain text a runs table's line, path included, is cut to
    the width with "..." at its right; --json holds the path whole."""
    deep = tmp_path / ("d" * 120)
    deep.mkdir()
    same = [10.0, 10.01, 10.02]
    code, result = compare(capsys, deep, old(same), new(same))
    assert code == 0 and result["result"]["runs"][0]["path"] == str(deep / "old-1.csv")
    paths = [str(deep / f"{s}-{i}.csv") for s in ("old", "new") for i in (1, 2, 3)]
    assert cli.main(["compare", "--old", *paths[:3], "--new", *paths[3:]]) == 0
    line = next(line for line in capsys.readouterr().out.splitlines() if line.startswith("  old-1 "))
    assert len(line) == render.WIDTH and line.endswith("...") and paths[0] not in line
    assert paths[0].startswith(line[:-3].split()[-1])  # the path's start, cut at the right


@pytest.mark.parametrize("opaque", [[10.01, 10.02, 10.03], [11.0, 11.01, 11.02]])
def test_text_matches_json(capsys, tmp_path, opaque):
    """INV-13 for compare: the text opens with the JSON summary, and no
    table line is wider than 100 columns."""
    sets = old([10.0, 10.01, 10.02]), new(opaque)
    code, result = compare(capsys, tmp_path, *sets)
    paths = sorted(str(p) for p in tmp_path.glob("*.csv"))
    args = ["compare", "--old", *[p for p in paths if "old-" in p],
            "--new", *[p for p in paths if "new-" in p]]
    assert cli.main(args) == code
    text = capsys.readouterr().out.splitlines()
    assert text[: len(result["summary"])] == result["summary"]
    body = text[len(result["summary"]):]
    assert body and all(len(line) <= 100 for line in body), max(body, key=len)


def test_short_kind_missing_from_the_first_run(capsys, tmp_path):
    """A segment kind absent from one run has 0 frames there, so it is named
    as short even when the run lacking it comes first (UT Ants' review)."""
    same = [10.0, 10.01, 10.02]
    first = old(same)[:1] + old(same, spots=150)[1:]
    code, result = compare(capsys, tmp_path, first, new(same, spots=150))
    assert result["verdict"] == "pass"
    assert any("spot" in s and "fewer than 100" in s for s in result["summary"])


# DOOM Ants' review found rules whose removal no test above noticed; each
# test below pins one at its edge.

def opaque_verdict(result):
    return verdicts(result)[("gpu", "opaque", "median")]


def test_spread_is_the_wider_set(capsys, tmp_path):
    """INV-31's rule, asymmetric: the spread is the larger range, whichever
    set holds it. A change of 1.000 within a range of 1.600 is noisy."""
    code, result = compare(capsys, tmp_path, old([10.0] * 3), new([10.4, 11.0, 12.0]))
    assert opaque_verdict(result) == "noisy"
    code, result = compare(capsys, tmp_path, old([9.0, 10.0, 10.6]), new([11.0] * 3))
    assert opaque_verdict(result) == "noisy"


def test_verdict_edges(capsys, tmp_path):
    """§ 4.10's table at its edges, with a floor of 0.100: a change equal to
    the spread is not slower; a change equal to the floor is; a spread
    equal to the floor is noisy."""
    flags = ("--min-ms", "0.100", "--min-pct", "0")
    _, result = compare(capsys, tmp_path, old([10.0, 10.0, 10.2]), new([10.2] * 3), *flags)
    assert opaque_verdict(result) == "noisy"
    _, result = compare(capsys, tmp_path, old([10.0] * 3), new([10.1] * 3), *flags)
    assert opaque_verdict(result) == "slower"
    _, result = compare(capsys, tmp_path, old([10.0, 10.0, 10.1]), new([10.0] * 3), *flags)
    assert opaque_verdict(result) == "noisy"


def _measure(result, name, statistic="median"):
    return next(m for m in result["result"]["measures"] if (m["name"], m["statistic"]) == (name, statistic))


@pytest.mark.parametrize("old_opaque, smallest, missed, called", [
    ([10.0, 10.0, 10.0], 0.3, 10.299, 10.3),  # the floor, 3% of 10 ms: a change equal to it counts
    ([9.6, 10.0, 10.4], 0.8, 10.8, 10.801),  # the spread: only a change above it counts
])
def test_smallest_change(capsys, tmp_path, old_opaque, smallest, missed, called):
    """INV-168: `smallest_change` is the larger of the spread and the floor,
    where § 4.10's table starts to call a change."""
    for value, verdicts_allowed in ((missed, {"unchanged", "noisy"}), (called, {"slower"})):
        _, result = compare(capsys, tmp_path, old(old_opaque), new([value] * 3))
        assert _measure(result, "opaque")["smallest_change"] == smallest
        assert opaque_verdict(result) in verdicts_allowed


def test_smallest_change_of_an_unjudged_p99(capsys, tmp_path):
    """INV-168: a too_few entry is not judged, so it has none."""
    _, result = compare(capsys, tmp_path, old([10.0] * 3), new([10.0] * 3), "--measure", "gpu/opaque:p99")
    entry = _measure(result, "opaque", "p99")
    assert (entry["verdict"], entry["smallest_change"]) == ("too_few", None)


def _text(capsys, tmp_path, *flags) -> list[str]:
    """The text of the runs the last compare() wrote."""
    paths = sorted(str(p) for p in tmp_path.glob("*.csv"))
    cli.main(["compare", "--old", *[p for p in paths if "old-" in p], "--new", *[p for p in paths if "new-" in p],
              *flags])
    return capsys.readouterr().out.splitlines()


@pytest.mark.parametrize("walls, said", [
    ([16.0, 16.0, 16.0], "(unchanged); a change above 0.480 ms would have been called."),
    ([15.0, 16.0, 17.0], "(noisy); a change above 2.000 ms would have been called."),
    ([17.0, 17.0, 17.0], "(slower)."),
])
def test_wall_sentence_gives_the_smallest_change(capsys, tmp_path, walls, said):
    """INV-168: the frame/wall sentence says it where no change was called."""
    _, result = compare(capsys, tmp_path, old([10.0] * 3), new([alike(10.0, wall=wall) for wall in walls]))
    assert [s for s in result["summary"] if "the median frame/wall went" in s][0].endswith(said)


def test_a_smallest_change_of_zero_is_not_said(capsys, tmp_path):
    """INV-168: with no floor and no spread every change shows."""
    _, result = compare(capsys, tmp_path, old([10.0] * 3), new([10.0] * 3), "--min-ms", "0", "--min-pct", "0")
    assert _measure(result, "wall")["smallest_change"] == 0
    assert not any("would have been called" in s for s in result["summary"])


def test_smallest_change_is_shown_rounded_up(capsys, tmp_path):
    """INV-168: 3% of 12.345 is 0.37035; shown as 0.370, a change of 0.370
    left uncalled would read as large enough (review-code, 2026-12-23)."""
    _, result = compare(capsys, tmp_path, old([alike(10.0, wall=12.345)] * 3),
                        new([alike(10.0, wall=12.715)] * 3))
    assert _measure(result, "wall")["verdict"] == "unchanged"
    assert any("a change above 0.371 ms" in s for s in result["summary"])
    row = next(line for line in _text(capsys, tmp_path) if line.split()[:2] == ["view:", "frame/wall"])
    assert row.split()[2:] == ["12.345", "+0.370", "0.000", "0.371"]


def test_unchanged_measures_table(capsys, tmp_path):
    """INV-168: the text lists the unchanged measures with their smallest
    change, a mem one in MB, and says how many of more than 20 are left out."""
    rows = {**alike(10.0), ("mem", "heap"): 100.0, **{("cpu", f"p{i:02d}"): 0.1 for i in range(20)}}
    compare(capsys, tmp_path, old([rows] * 3), new([{**rows, ("gpu", "opaque"): 11.0}] * 3))
    text = _text(capsys, tmp_path)
    title = "measures, with the runs' spread and the smallest change that would be called:"
    start = text.index(f"Unchanged {title}")
    assert text[start + 1].split() == ["measure", "old", "ms", "change", "spread", "smallest"]
    assert ["view:", "frame/wall", "16.000", "+0.000", "0.000", "0.480"] in [line.split() for line in text[start:]]
    assert len([line for line in text[start + 2:] if line.startswith("  view: ")]) == 20 + 1  # and the mem one
    memory = text.index(f"Unchanged memory {title}")
    assert text[memory - 2:memory] == ["  6 more: see --json.", ""]
    assert text[memory + 2].split() == ["view:", "mem/heap", "100.000", "+0.000", "0.000", "3.000"]
    assert not any("gpu/opaque" in line for line in text[start:])
    assert all(len(line) <= render.WIDTH for line in text[start:])


def test_even_sets_and_rounding(capsys, tmp_path):
    """An even set's centre is the mean of its two middle runs, and JSON
    rounds half away from zero: a change of -0.0005 ms on 10.000 ms is
    -0.005%, which is -0.01, not 0."""
    _, result = compare(capsys, tmp_path, old([10.0] * 4), new([9.999, 10.0, 9.999, 10.0]))
    opaque = next(m for m in result["result"]["measures"] if m["name"] == "opaque")
    assert (opaque["new_centre"], opaque["change"], opaque["change_pct"]) == (9.9995, -0.0005, -0.01)


def test_largest_slower_measure_is_named(capsys, tmp_path):
    """The verdict sentence names the slower measure with the largest change
    in ms, ties by percent."""
    def with_sim(opaque, sim):
        return {**alike(opaque), ("cpu", "sim"): sim}
    tie = new([with_sim(11.0, 6.0)] * 3)  # both 1.000 ms: sim is 20%, opaque 10%
    _, result = compare(capsys, tmp_path, old([10.0] * 3), tie)
    assert "the largest is cpu/sim median" in " ".join(result["summary"])
    ms_first = new([with_sim(12.0, 6.5)] * 3)  # opaque 2.000 ms at 20%, sim 1.500 at 30%
    _, result = compare(capsys, tmp_path, old([10.0] * 3), ms_first)
    assert "the largest is gpu/opaque median" in " ".join(result["summary"])


def test_header_matching(capsys, tmp_path):
    """Inputs match in any order; an absent optional field matches only
    another absent one."""
    same = [10.0, 10.01, 10.02]
    two = [{"name": "a", "hash": "md5:" + "1" * 32, "bytes": 1},
           {"name": "b", "hash": "md5:" + "2" * 32, "bytes": 2}]
    code, _ = compare(capsys, tmp_path, old(same, inputs=two), new(same, inputs=two[::-1]))
    assert code == 0
    for other in ({"hash": "md5:" + "3" * 32}, {"name": "c"}):  # the name and the hash each tell
        code, result = compare(capsys, tmp_path, old(same, inputs=two), new(same, inputs=[two[0], two[1] | other]))
        assert code == 3 and [r["field"] for r in result["result"]["refused"]] == ["inputs"], other
    tiered = new(same)
    tiered[1] = tiered[1].replace('"schema": 1', '"schema": 1, "tier": "high"')
    code, result = compare(capsys, tmp_path, old(same), tiered)
    assert code == 3 and [r["field"] for r in result["result"]["refused"]] == ["tier"]


def test_set_warnings(capsys, tmp_path):
    """not_interleaved fires whichever set ran first; mixed_build fires when
    a set's runs differ in commit."""
    same = [10.0, 10.01, 10.02]
    earlier = [text.replace("T12:", "T11:") for text in new(same)]
    _, result = compare(capsys, tmp_path, old(same), earlier)
    assert "not_interleaved" in {w["code"] for w in result["warnings"]}
    mixed = old(same)
    mixed[1] = mixed[1].replace('"commit": "abc123"', '"commit": "def456"')
    _, result = compare(capsys, tmp_path, mixed, new(same))
    assert "mixed_build" in {w["code"] for w in result["warnings"]}


def test_overrides_stay_first(capsys, tmp_path):
    """S5: the overrides sentence opens the report beside an incomplete run,
    a refusal and an unreadable file; a repeated override exits 3."""
    override = ("--override", "resolution=upscaler test")
    slow = new([11.0, 11.01, 11.02])
    slow[0] = slow[0].replace('"rows_dropped":0', '"rows_dropped":3')
    code, result = compare(capsys, tmp_path, old([10.0, 10.01, 10.02]), slow, *override)
    assert code == 2 and "upscaler test" in result["summary"][0] and "new-1" in result["summary"][1]

    same = [10.0, 10.01, 10.02]
    _, result = compare(capsys, tmp_path, old(same), new(same, vsync=True), *override)
    assert "upscaler test" in result["summary"][0] and "vsync" in result["summary"][1]
    assert any("override_unused" not in s and "resolution was given" in s for s in result["summary"][2:])

    paths = [str(tmp_path / "missing.csv")] * 3
    code = cli.main(["compare", "--old", *paths, "--new", *paths, *override, "--json"])
    result = json.loads(capsys.readouterr().out)
    assert code == 3 and "upscaler test" in result["summary"][0]
    assert result["overrides"] == [{"field": "resolution", "reason": "upscaler test"}]

    twice = (*override, "--override", "resolution=again")
    assert compare(capsys, tmp_path, old(same), new(same), *twice)[0] == 3
    assert "--override resolution is given twice" in compare.stderr


# Vestige's review.

def test_equal_numbers_match(capsys, tmp_path):
    """A header number matches by value: render_scale 1 and 1.0 are one
    scale, not a refusal."""
    same = [10.0, 10.01, 10.02]
    whole = [text.replace('"render_scale": 1.0', '"render_scale": 1') for text in new(same)]
    code, result = compare(capsys, tmp_path, old(same), whole)
    assert code == 0, result["summary"]


def test_zero_floor(capsys, tmp_path):
    """With a floor of 0, runs that do not vary are unchanged, not noisy, so
    identical sets pass; any change beyond a spread of 0 is slower."""
    flags = ("--min-ms", "0", "--min-pct", "0")
    code, result = compare(capsys, tmp_path, old([10.0] * 3), new([10.0] * 3), *flags)
    assert code == 0 and set(verdicts(result).values()) == {"unchanged"}
    code, result = compare(capsys, tmp_path, old([10.0] * 3), new([10.001] * 3), *flags)
    assert code == 1 and opaque_verdict(result) == "slower"


def test_faster_at_the_floor(capsys, tmp_path):
    """A faster change equal to the floor is faster, as a slower one is slower."""
    code, result = compare(capsys, tmp_path, old([10.0] * 3), new([9.7] * 3))
    assert opaque_verdict(result) == "faster"


def test_outlier_run(capsys, tmp_path):
    """INV-109: where the frame/wall median is noisy, the one run that
    stands apart in a set is named: its highest or lowest, when the set's
    range is at least the floor and under half as wide without it."""
    def outliers(old_walls, new_walls, opaque=(10.0, 10.0, 10.0, 10.0)):
        def make(walls, side):
            return side([alike(o, wall=w) for w, o in zip(walls, opaque, strict=False)])
        code, result = compare(capsys, tmp_path, make(old_walls, old), make(new_walls, new))
        return code, result, [w["message"] for w in result["warnings"] if w["code"] == "outlier_run"]

    # The old runs' range, 0.2 ms, is under the floor of 3% of 16 ms, so
    # old-3 is not named though it too stands apart.
    code, result, found = outliers([16.0, 16.0, 16.2], [16.0, 16.1, 20.0])
    assert (code, result["verdict"]) == (2, "inconclusive")
    assert found == ["new-3 stands apart from the other new runs: its frame/wall median in view segments "
                     "is 20.000 ms and theirs lie from 16.000 to 16.100 ms; re-run it"]
    assert any(s.startswith("Warning: new-3 stands apart") for s in result["summary"])

    code, _, found = outliers([16.0, 16.0, 16.2], [12.0, 16.0, 16.1])
    assert code == 2 and [m.split()[0] for m in found] == ["new-1"]  # the lowest run as well as the highest
    code, result, found = outliers([16.0, 16.1, 20.0], [16.0, 19.9, 20.0])
    assert code == 2 and [m.split()[0] for m in found] == ["old-3", "new-1"]  # one in each set
    # Each is told to be re-run, so each has its sentence: none is "1 more like it" (DOOM Ants).
    assert [s.split()[1] for s in result["summary"] if "stands apart" in s] == ["old-3", "new-1"]
    # A range exactly at the floor, 3% of the old centre of 16 ms, is wide enough (DOOM Ants).
    code, _, found = outliers([16.0, 16.0, 16.2], [16.0, 16.0, 16.48])
    assert code == 2 and [m.split()[0] for m in found] == ["new-3"]

    for new_walls in ([16.0, 18.0, 20.0],  # without either end the range is half, not under half
                      [16.0, 16.0, 20.0, 20.0]):  # each end is shared by two runs
        code, _, found = outliers([16.0, 16.0, 16.2], new_walls)
        assert (code, found) == (2, [])

    # A frame/wall that moved is not noisy, so its far run is not named;
    # nor is a run that stands apart in another measure.
    code, _, found = outliers([16.0, 16.1, 16.2], [26.0, 26.1, 30.0])
    assert (code, found) == (1, [])
    code, result, found = outliers([16.0] * 3, [16.0] * 3, opaque=(10.0, 10.0, 14.0))
    assert verdicts(result)[("gpu", "opaque", "median")] == "noisy" and (code, found) == (0, [])

    # Two runs cannot say which of them stands apart (Vestige). No command
    # judges a set of two, so the function is asked directly.
    assert comparing._outlier([("new-1", 16000), ("new-2", 20000)], 480) is None
    assert comparing._outlier([("new-1", 16000), ("new-2", 16100), ("new-3", 20000)], 480).name == "new-3"

    # Each segment kind is judged apart, and named in kind order (DOOM Ants).
    code, result = compare(capsys, tmp_path, old([alike(10.0, wall=w) for w in (16.0, 16.0, 16.2)], spots=120),
                           new([alike(10.0, wall=w) for w in (16.0, 16.1, 20.0)], spots=120))
    assert [w["message"].split(" is ")[0] for w in result["warnings"] if w["code"] == "outlier_run"] == [
        f"new-3 stands apart from the other new runs: its frame/wall median in {kind} segments"
        for kind in ("spot", "view")]


# The whole-codebase review of 2026-12-23.

@pytest.mark.parametrize("sign", (1, -1))
def test_a_negative_centre_has_the_same_floor(capsys, tmp_path, sign):
    """Passes that overlap can sum past their span, so gpu/gpu_remainder
    can be below 0. The percent floor is of the centre's size: 0.1 ms on
    10 ms is under 3% either way."""
    def set_of(remainder, start):
        return runs([alike(12.0 - remainder)] * 3, start)
    code, result = compare(capsys, tmp_path, set_of(sign * 10.0, 0), set_of(sign * 10.1, 1),
                           "--measure", "gpu/gpu_remainder")
    entry = result["result"]["measures"][0]
    assert (code, entry["verdict"], entry["floor"]) == (0, "unchanged", 0.3)
    assert (entry["change"], entry["change_pct"]) == (sign * 0.1, sign * 1.0)


def test_a_file_given_twice_in_one_set_is_refused(capsys, tmp_path):
    """One run counted three times has a spread of 0, so any change past
    the floor would be a slowdown."""
    olds = write_runs(tmp_path, "old", old([10.0, 10.01, 10.02]))
    news = write_runs(tmp_path, "new", new([12.0, 12.01, 12.02]))
    link = tmp_path / "link.csv"
    link.symlink_to(news[0])
    base = ["--base", *olds, "--variant", "a"]
    steps = ["--varies", "render_scale", "--step", "1", *olds, "--step", "3", *olds, "--step", "2"]
    for args, said in ((["--old", olds[0], *olds, "--new", *news], "--old takes each file once"),
                       (["--old", *olds, "--new", *news, str(link)], "--new takes each file once"),
                       (["--by-scene", "--old", *olds, "--new", *news, str(link)], "--new takes each file once"),
                       ([*base, *news, news[1]], "--variant a takes each file once"),
                       ([*steps, *news, news[1]], "--step 2 takes each file once")):
        assert cli.main(["compare", *args]) == 3
        assert said in capsys.readouterr().err
    assert cli.main(["compare", "--old", *olds, "--new", *olds]) == 0  # a set against itself is a fair check


def test_a_set_given_twice_is_refused(capsys, tmp_path):
    """argparse would keep the last list alone and drop the first unsaid."""
    olds = write_runs(tmp_path, "old", old([10.0, 10.01, 10.02]))
    news = write_runs(tmp_path, "new", new([12.0, 12.01, 12.02]))
    assert cli.main(["compare", "--old", *news, "--old", *olds, "--new", *news]) == 3
    assert "--old: is given twice" in capsys.readouterr().err


def test_a_steady_negative_min_is_not_far_below_its_median(capsys, tmp_path):
    code, result = compare(capsys, tmp_path, runs([alike(14.0)] * 3, 0), runs([alike(14.0)] * 3, 1),
                           "--measure", "gpu/gpu_remainder:min")
    assert code == 0 and "min_far_below_median" not in {w["code"] for w in result["warnings"]}


def test_static_diff_tells_a_dotted_name_from_a_nested_one(capsys, tmp_path):
    """Review finding A52: the fact "a.b" does not hide b inside a."""
    static = {"a": {"b": "1"}, "a.b": "9"}
    sets = old([10.0] * 3, static=static), new([10.0] * 3, static=static)
    sets = sets[0], [run.replace(json.dumps(static), json.dumps({"a": {"b": "2"}, "a.b": "9"})) for run in sets[1]]
    _, result = compare(capsys, tmp_path, *sets)
    assert [(d["key"], d["values"]["old-1"], d["values"]["new-1"])
            for d in result["result"]["static_diff"]] == [("a.b", "1", "2")]
