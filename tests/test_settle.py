"""compare --settle: a second look, by rank, at a measure too noisy for its
spread (FLED-0054).

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-176 to
INV-179, the rules of § 4.26.
"""

import json
from fractions import Fraction
from itertools import combinations
from math import comb

import pytest

import cli
import compare as comparing
import ledger
import render
import run_files
import settling
from compare_runs import HEADER, alike, compare, new, old, runs

WALL = ("--measure", "frame/wall:median")  # one noisy measure, so the confidence is not shared
STRAY_16 = [16.0] * 9 + [18.0]  # ten runs, one of them slow: a range of 2 ms


def walls(values):
    return [alike(10.0, wall=value) for value in values]


def entry(result, name="wall", statistic="median"):
    return next(m for m in result["result"]["measures"] if (m["name"], m["statistic"]) == (name, statistic))


def text_of(capsys, tmp_path, *flags):
    paths = sorted(str(p) for p in tmp_path.glob("*.csv"))
    cli.main(["compare", "--old", *[p for p in paths if "old-" in p], "--new", *[p for p in paths if "new-" in p],
              *flags])
    return capsys.readouterr().out.splitlines()


def test_more_runs_are_never_advised_without_settle(capsys, tmp_path):
    """INV-176: a range only widens with more runs, so the reason says
    steadier runs, and --settle, are what may settle it."""
    code, result = compare(capsys, tmp_path, old(walls([15.0, 16.0, 17.0])), new(walls([15.5, 16.5, 17.5])))
    assert (code, result["verdict"]) == (2, "inconclusive")
    said = next(s for s in result["summary"] if s.startswith("The compare is inconclusive"))
    assert said.endswith("; more runs will not settle it, but steadier runs or --settle may.")
    assert "second_look" not in entry(result)


@pytest.mark.parametrize("new_walls, first, settled, code", [
    ([17.0] * 10, "noisy", "slower", 1),
    ([15.0] * 10, "noisy", "faster", 0),
    (STRAY_16, "noisy", "unchanged", 0),
    ([16.4] * 10, "noisy", "unchanged", 0),  # a change under the 0.480 ms floor
    ([15.0 + i / 4 for i in range(10)], "noisy", "noisy", 2),
])
def test_the_second_look_judges_a_noisy_measure(capsys, tmp_path, new_walls, first, settled, code):
    """INV-177: one stray run of ten hides the change from the first look
    and not from the second."""
    _, result = compare(capsys, tmp_path, old(walls(STRAY_16)), new(walls(new_walls)), *WALL)
    assert entry(result)["verdict"] == first
    found, result = compare(capsys, tmp_path, old(walls(STRAY_16)), new(walls(new_walls)), *WALL, "--settle")
    assert (entry(result)["verdict"], found) == (settled, code)
    assert entry(result)["second_look"]["looks"] == 1
    assert (entry(result)["second_look"]["runs_needed"] is None) == (settled != "noisy")


def test_a_change_under_the_floor_is_never_called(capsys, tmp_path):
    """INV-177: every new run is above every old but one, by 0.4 ms: sure
    to be a change, and too small to count."""
    _, result = compare(capsys, tmp_path, old(walls(STRAY_16)), new(walls([16.4] * 10)), *WALL, "--settle")
    assert (entry(result)["second_look"]["low"], entry(result)["verdict"]) == (0.4, "unchanged")
    _, result = compare(capsys, tmp_path, old(walls(STRAY_16)), new(walls([16.4] * 10)), *WALL, "--settle",
                        "--min-pct", "2.5")
    assert entry(result)["verdict"] == "slower"  # a floor of 0.400 ms: a change equal to it counts


def test_only_a_noisy_measure_is_looked_at_again(capsys, tmp_path):
    """INV-177: a verdict the first look reached stays, with no second_look."""
    _, result = compare(capsys, tmp_path, old([alike(10.0, wall=w) for w in STRAY_16]),
                        new([alike(12.0, wall=17.0)] * 10), "--settle")
    assert {name: (entry(result, name)["verdict"], "second_look" in entry(result, name))
            for name in ("opaque", "sim", "wall")} == {
        "opaque": ("slower", False), "sim": ("unchanged", False), "wall": ("slower", True)}


def test_memory_is_larger_or_smaller(capsys, tmp_path):
    """INV-177: a mem measure's words are its own."""
    def heap(values):
        return [{**alike(10.0), ("mem", "heap"): value} for value in values]
    stray = [100.0] * 9 + [140.0]
    for value, verdict in ((120.0, "larger"), (80.0, "smaller")):
        _, result = compare(capsys, tmp_path, old(heap(stray)), new(heap([value] * 10)), "--settle")
        assert entry(result, "heap")["verdict"] == verdict


def test_the_confidence_is_shared_over_the_noisy_measures(capsys, tmp_path):
    """INV-177: five runs a set decide one noisy measure, and not two."""
    before, after = old(walls([16.0, 16.0, 16.0, 16.0, 17.0])), new(walls([17.5] * 5))
    # The floor is raised past the change's distance from the stray run, so the first look calls it noisy.
    flags = ("--settle", "--min-pct", "5")
    before[4] = before[4].replace(",17.000", ",17.400")
    after = new(walls([17.5, 17.5, 17.5, 17.5, 19.0]))
    _, result = compare(capsys, tmp_path, before, after, *WALL, *flags)
    assert (entry(result)["verdict"], entry(result)["second_look"]["low"]) == ("slower", 0.1)
    _, result = compare(capsys, tmp_path, before, after, "--measure", "frame/wall", *flags)
    for statistic in ("median", "p99"):
        assert entry(result, statistic=statistic)["second_look"] == {
            "low": None, "high": None, "looks": 2, "fewest_runs": 6, "runs_needed": None}


@pytest.mark.parametrize("ends, change, verdict", [
    ((0, 5), 3, "noisy"),  # a range that touches 0 may be no change
    ((-5, 0), -3, "noisy"),
    ((1, 5), 2, "slower"), ((-5, -1), -2, "faster"),  # a change equal to the floor counts
    ((1, 1), 1, "unchanged"), ((-1, -1), -1, "unchanged"),  # surely changed, and too little
    ((-5, 1), -1, "noisy"), ((-1, 5), 1, "noisy"),  # past the floor on one side
    ((-2, 1), 0, "noisy"), ((-1, 2), 0, "noisy"),  # as far as the floor
    ((0, 0), 5, "noisy"), ((3, 4), 5, "noisy"), ((3, 4), 2, "noisy"),  # a change outside its range
])
def test_the_edges_of_the_table(ends, change, verdict):
    """INV-177: § 4.26's table with a floor of 2. At five runs a set the
    range is every difference, so the new runs' ends are its ends."""
    low, high = ends
    look = settling.second_look([0] * 5, [low, low, low, low, high], Fraction(change), Fraction(2), 1)
    assert (look.low, look.high, look.verdict) == (low, high, verdict)


def test_the_runs_needed_count_from_the_larger_set():
    """INV-178: five old runs and eight new, half the range 4 and the gap 1."""
    look = settling.second_look([0] * 5, [-4, -4, -4, -4, 4, 4, 4, 4], Fraction(1), Fraction(1), 1)
    assert look.runs_needed == 8 * 4 ** 2 * 7 // 4


def test_runs_in_two_groups_are_never_settled(capsys, tmp_path):
    """INV-177: runs at two speeds put the median in one group or the
    other, so it can move 1 ms while most pairs of runs do not differ."""
    started = {"started_utc": "2026-10-26T12:00:00Z"}  # runs() dates 30 runs at most
    sets = old(walls([16.0] * 16 + [17.0] * 15), **started), new(walls([16.0] * 15 + [17.0] * 16), **started)
    code, result = compare(capsys, tmp_path, *sets, *WALL, "--settle")
    wall = entry(result)
    assert (code, wall["change"], wall["verdict"]) == (2, 1.0, "noisy")
    assert (wall["second_look"]["low"], wall["second_look"]["high"]) == (0.0, 0.0)
    assert wall["second_look"]["runs_needed"] is None
    assert any(s.endswith("; the runs fall into groups, which more runs would not settle, so steady the runs instead.")
               for s in result["summary"])


@pytest.mark.parametrize("old_runs, new_runs", [(1, 1), (3, 4), (5, 3), (5, 5)])
def test_the_counts_are_exact(old_runs, new_runs):
    """INV-177: against every order the runs can take, listed out."""
    pairs = []
    for places in combinations(range(old_runs + new_runs), old_runs):
        others = [p for p in range(old_runs + new_runs) if p not in places]
        pairs.append(sum(later < before for before in places for later in others))
    counts = settling._tail_counts(old_runs, new_runs)
    assert counts == [sum(u <= most for u in pairs) for most in range(old_runs * new_runs // 2 + 1)]


def test_the_ends_dropped_are_the_published_ones():
    """INV-177: the Mann-Whitney table's critical values at 1% two-sided
    (0 at 5 and 5 runs, 7 at 8 and 8, 16 at 10 and 10, 27 at 12 and 12),
    each one less than the rank kept."""
    assert [settling._rank_kept(n, n, 1) for n in (4, 5, 8, 10, 12)] == [0, 1, 8, 17, 28]
    assert [settling.fewest_runs(looks) for looks in (1, 2, 5, 20)] == [5, 6, 7, 8]
    assert all(comb(2 * n, n) >= 200 * looks > comb(2 * n - 2, n - 1) for looks in (1, 2, 5, 20)
               for n in [settling.fewest_runs(looks)])


def test_a_slowdown_the_second_look_finds_is_worded_by_it(capsys, tmp_path):
    """INV-178: "beyond the runs' spread" would be false of it."""
    _, result = compare(capsys, tmp_path, old(walls(STRAY_16)), new(walls([17.0] * 10)), *WALL, "--settle")
    said = next(s for s in result["summary"] if s.startswith("The new runs are slower"))
    assert said.endswith("up 1.000 ms (+6.2%), which the second look puts between 1.000 and 1.000 ms.")
    assert not any("beyond the runs' spread" in s for s in result["summary"])


@pytest.mark.parametrize("sets, flags, said", [
    (([15.0, 16.0, 17.0], [15.5, 16.5, 17.5]), (),
     "the second look needs at least 5 runs in each set to judge 1 noisy measure"),
    ((STRAY_16, [15.0 + i / 4 for i in range(10)]), (),
     "it would take more than 100 runs a set to settle, so steady the runs instead"),
    (([15.0, 15.5, 16.0, 16.5, 17.0], [16.0, 16.5, 17.0, 17.5, 18.0]), (),
     "fresh sets of about 35 runs each may settle it"),
    (([15.0, 15.5, 16.0, 16.5, 17.0],) * 2, ("--min-ms", "0", "--min-pct", "0"),
     "with no change seen and no smallest change set, no number of runs would settle it"),
])
def test_a_measure_still_noisy_says_what_would_settle_it(capsys, tmp_path, sets, flags, said):
    """INV-178: in the reason, one clause for each case."""
    code, result = compare(capsys, tmp_path, old(walls(sets[0])), new(walls(sets[1])), *WALL, "--settle", *flags)
    reason = next(s for s in result["summary"] if s.startswith("The compare is inconclusive"))
    assert code == 2 and reason.endswith(f"; {said}.")


def test_a_run_that_stands_apart_comes_before_the_runs_needed(capsys, tmp_path):
    """INV-178: "fresh sets of about N runs" reads as a plan, so a stray
    run is said first (DOOM Ants, FLED-0162)."""
    def reason(old_walls, new_walls, *flags):
        _, result = compare(capsys, tmp_path, old(walls(old_walls)), new(walls(new_walls)), *WALL, *flags)
        return next(s for s in result["summary"] if s.startswith("The compare is inconclusive")).split("; ", 1)[1]

    steady, stray = [16.0, 16.1, 16.2, 16.3, 16.4], [16.3, 17.0, 17.1, 17.2, 20.0]
    said = reason(steady, stray, "--settle")
    assert said.startswith("new-5 stands apart from the other new runs, so find out why; fresh sets of about ")
    assert "stands apart" not in reason(steady, stray)  # without --settle the warning alone says it
    both = reason([12.0, *steady[1:]], stray, "--settle")
    assert both.startswith("old-1 stands apart from the other old runs and new-5 stands apart from the other new runs, "
                           "so find out why; ")
    assert reason([15.0, 15.5, 16.0, 16.5, 17.0], [16.0, 16.5, 17.0, 17.5, 18.0], "--settle").startswith("fresh sets")


def test_a_run_that_stands_apart_is_said_of_its_own_kind(capsys, tmp_path):
    """INV-178: the reason names one segment kind, so a run that stands
    apart only in another kind is left to its warning."""
    def texts(spots, views, start):
        return [run_files.run_text({**HEADER, "run_id": f"r{start}{i}",
                                    "started_utc": f"2026-10-26T12:{start + 2 * i:02d}:00Z"},
                                   [("view:1", alike(10.0, wall=view))] * 120
                                   + [("spot:1", alike(10.0, wall=spot))] * 120)
                for i, (spot, view) in enumerate(zip(spots, views, strict=True))]
    wide, stray = [15.0, 15.5, 16.0, 16.5, 17.0], [16.0, 16.1, 16.2, 16.3, 20.0]
    _, result = compare(capsys, tmp_path, texts(wide, wide, 0), texts(wide, stray, 1), *WALL, "--settle")
    noisy = {m["segment_kind"] for m in result["result"]["measures"] if m["verdict"] == "noisy"}
    assert noisy == {"spot", "view"}
    [warned] = [w["message"] for w in result["warnings"] if w["code"] == "outlier_run"]
    assert "in view segments" in warned
    said = next(s for s in result["summary"] if s.startswith("The compare is inconclusive"))
    assert "in spot segments" in said and "stands apart" not in said


def test_the_runs_needed():
    """INV-178: the range must shrink to the gap, as the square root of the
    runs, with a margin of 7/4; the gap is to 0 for a change that counts,
    and to the floor for one that does not."""
    def needed(change, floor):
        return settling._runs_needed(8, 400, Fraction(change), Fraction(floor))
    assert needed(100, 50) == 56  # 8 * (200/100)^2 * 7/4
    assert needed(-100, 50) == 56
    assert needed(100, 100) == 56  # equal to the floor: it counts
    assert needed(20, 60) == 350  # 8 * (200/40)^2 * 7/4
    assert needed(1000, 50) == 9  # never fewer than one more than it had
    assert needed(0, 0) is None


def test_too_few_runs_for_several_measures_says_name_fewer(capsys, tmp_path):
    """INV-178: with several noisy measures, naming fewer is the other way."""
    before, after = ([{**alike(10.0, wall=w + s), ("cpu", "sim"): w} for w in (5.0, 6.0, 7.0)] for s in (10.0, 10.5))
    _, result = compare(capsys, tmp_path, old(before), new(after), *WALL, "--measure", "cpu/sim", "--settle")
    assert entry(result)["second_look"]["looks"] == 2
    assert any(s.endswith("the second look needs at least 6 runs in each set to judge 2 noisy measures, or name fewer "
                          "with --measure.") for s in result["summary"])


def test_what_the_first_look_says_is_not_said_of_the_second(capsys, tmp_path):
    """INV-178: the first look's smallest change, and its advice to re-run
    one run, are not said of a measure the second look judged."""
    sets = old(walls(STRAY_16)), new(walls(STRAY_16))
    _, result = compare(capsys, tmp_path, *sets, *WALL)
    assert any("would have been called" in s for s in result["summary"])
    assert any(w["message"].endswith("; re-run it") for w in result["warnings"])
    _, result = compare(capsys, tmp_path, *sets, *WALL, "--settle")
    assert not any("would have been called" in s or "re-run it" in s for s in result["summary"])
    assert any(w["code"] == "outlier_run" and w["message"].endswith("; steady the runs before a fresh set")
               for w in result["warnings"])
    text = text_of(capsys, tmp_path, *WALL, "--settle")
    start = next(i for i, line in enumerate(text) if line.startswith("Unchanged measures"))
    assert text[start + 2].split()[-1] == "-"


@pytest.mark.parametrize("sets, runs_cell", [
    (([15.0, 16.0, 17.0], [15.5, 16.5, 17.5]), "5+"),
    ((STRAY_16, [15.0 + i / 4 for i in range(10)]), f"{settling.MOST_RUNS}+"),
])
def test_the_table_says_what_a_noisy_measure_needs(capsys, tmp_path, sets, runs_cell):
    """INV-178: too few runs for a range, and more than anyone would take."""
    compare(capsys, tmp_path, old(walls(sets[0])), new(walls(sets[1])))
    text = text_of(capsys, tmp_path, *WALL, "--settle")
    start = next(i for i, line in enumerate(text) if line.startswith("The second look at 1 noisy measure,"))
    assert text[start + 2].split()[-2:] == [runs_cell, "noisy"]


def test_the_text_tables_the_second_look(capsys, tmp_path):
    """INV-178: one row a measure looked at, within the text's width."""
    rows = [{**alike(10.0), ("mem", "heap"): v} for v in [100.0] * 9 + [140.0]]
    compare(capsys, tmp_path, old(rows), new([{**r, ("cpu", "sim"): 5.0 + i / 5} for i, r in enumerate(rows)]))
    assert not any("second look" in line for line in text_of(capsys, tmp_path))
    text = text_of(capsys, tmp_path, "--settle")
    table = {}
    for title, count in (("The second look at 2 noisy measures, in ms", 2),
                         ("The second look at 1 noisy measure, in MB", 1)):
        start = next(i for i, line in enumerate(text) if line.startswith(title))
        assert text[start + 1].split() == ["measure", "change", "low", "high", "runs", "verdict"]
        table |= {line.split()[1]: line.split()[2:] for line in text[start + 2:start + 2 + count]}
        assert all(len(line) <= render.WIDTH for line in text[start:start + 2 + count])
    assert table["mem/heap"] == ["+0.000", "+0.000", "+0.000", "-", "unchanged"]
    assert table["cpu/sim"] == ["+0.900", "+0.200", "+1.600", "-", "slower"]

def test_the_opening_says_what_settle_does(capsys, tmp_path):
    """INV-179: once, after the overrides; and never without the flag."""
    said = "Under --settle a noisy measure is judged again"
    _, result = compare(capsys, tmp_path, old([10.0] * 3), new([10.0] * 3), "--settle", "--override", "tier=same")
    assert result["summary"][0].startswith("Overrides given") and result["summary"][1].startswith(said)
    assert sum(s.startswith(said) for s in result["summary"]) == 1
    _, result = compare(capsys, tmp_path, old([10.0] * 3), new([10.0] * 3))
    assert not any("--settle" in s for s in result["summary"])


def test_scenes_and_variants_are_looked_at_again(capsys, tmp_path):
    """INV-179: each scene's and each variant's own compare."""
    before = run_files.write_runs(tmp_path, "old", old(walls(STRAY_16)))
    after = run_files.write_runs(tmp_path, "new", new(walls([17.0] * 10)))
    for args in (["--by-scene", "--old", *before, "--new", *after], ["--base", *before, "--variant", "fog", *after]):
        for flag, code in (((), 2), (("--settle",), 1)):
            assert cli.main(["compare", *args, *WALL, *flag, "--json"]) == code
            json.loads(capsys.readouterr().out)


def test_a_steps_noise_is_settled_or_says_what_would(capsys, tmp_path):
    """INV-179: --varies too; a step's own compare holds the second look."""
    sets = {value: run_files.write_runs(tmp_path, f"at{value}", runs(opaques, value))
            for value, opaques in ((1, [10.0] * 9 + [12.0]), (2, [11.0] * 10), (3, [10.0 + i / 4 for i in range(10)]))}
    steps = [arg for value, paths in sets.items() for arg in ("--step", str(value), *paths)]
    assert cli.main(["compare", "--varies", "lights", *steps, "--measure", "gpu/opaque", "--settle", "--json"]) == 2
    result = json.loads(capsys.readouterr().out)["result"]
    cells = result["stepped_measures"][0]["steps"]
    assert cells[1]["from_previous"]["verdict"] == "slower"
    [opaque] = result["steps"][1]["compare"]["measures"]
    assert opaque["second_look"]["low"] == 1.0
    assert result["steps"][1]["reason"] is None
    assert result["steps"][2]["reason"] == (
        "gpu/opaque median in view (it would take more than 100 runs a set to settle, so steady the runs instead) "
        "is too noisy to judge")


def test_a_failing_steps_noise_names_the_run_that_stands_apart(capsys, tmp_path):
    """INV-178: a step whose compare fails on another measure words its
    own reason, and says the stray run there too, of frame/wall alone."""
    def rows(opaque, *walls):  # cpu/sim is as noisy in every step, with no run that stands apart
        return [{**alike(opaque, wall=wall), ("cpu", "sim"): sim}
                for wall, sim in zip(walls, (4.0, 4.5, 5.0, 5.5, 6.0), strict=True)]
    steady, stray = (16.0, 16.1, 16.2, 16.3, 16.4), (16.3, 17.0, 17.1, 17.2, 20.0)
    steps = []
    for value, values in ((1, rows(10.0, *steady)), (2, rows(14.0, *stray)), (3, rows(18.0, *stray))):
        steps += ["--step", str(value), *run_files.write_runs(tmp_path, f"at{value}", runs(values, value))]
    named = [arg for name in ("frame/wall:median", "gpu/opaque", "cpu/sim") for arg in ("--measure", name)]
    assert cli.main(["compare", "--varies", "lights", *steps, *named, "--settle", "--json"]) == 2
    reason = json.loads(capsys.readouterr().out)["result"]["steps"][1]["reason"]
    wall, sim = (reason[reason.index(name):].split(")")[0] for name in ("frame/wall median", "cpu/sim median"))
    assert "-5 stands apart from the other " in wall and "so find out why; " in wall
    assert "stands apart" not in sim


def test_a_set_past_the_most_runs_is_refused(tmp_path):
    """INV-179: the counting grows with the cube of the runs."""
    [path] = run_files.write_runs(tmp_path, "one", old([10.0]))
    run = ledger.read(path)
    floors = comparing.DEFAULT_FLOORS._replace(settle=True)
    comparing.compare([run] * 100, [run] * 3, {}, floors)
    with pytest.raises(ledger.LedgerError, match="--settle takes at most 100 runs a set"):
        comparing.compare([run] * 101, [run] * 3, {}, floors)
    with pytest.raises(ledger.LedgerError, match="--settle takes at most 100 runs a set"):
        comparing.compare([run] * 3, [run] * 101, {}, floors)


def test_a_baseline_past_the_most_runs_is_refused_before_any_run(capsys, tmp_path):
    """INV-179: alternate says so before its commands take hours."""
    paths = run_files.write_runs(tmp_path, "old", old([10.0] * 101, started_utc="2026-10-26T12:00:00Z"))
    (tmp_path / "ab").mkdir()
    kept, ran = tmp_path / "kept.json", tmp_path / "ran"
    kept.write_text("\n".join(['# frameledger-baseline {"schema":1}', *map(str, paths)]) + "\n", encoding="utf-8")
    code = cli.main(["alternate", "--baseline", str(kept), "--new", f"touch {ran} {{run}}", "--runs", "3",
                     "--out", str(tmp_path / "ab"), "--settle"])
    said = capsys.readouterr()
    assert "--settle takes at most 100 runs a set" in said.out + said.err
    assert code == 3 and not ran.exists()


def test_the_help_reads_as_written(capsys):
    """The flag's own words, whole."""
    cli.main(["compare", "--help"])
    assert ("it needs 5 runs or more in each set, taken in turn. Pick the number of runs first" in
            " ".join(capsys.readouterr().out.split()))
