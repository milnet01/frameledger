"""compare --pair-by: one old run against one new run over many scenes,
judged by counting signs (FLED-0161).

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-183 to
INV-188, the rules of § 4.27.
"""

import json
from itertools import product

import pytest

import cli
import pairing
import run_files
from compare_runs import HEADER, alike


def started(minute):
    return f"2026-12-23T{12 + minute // 60}:{minute % 60:02d}:00Z"


def run_text(scene, minute, rows, frames=120, segments=("view:1",), **header):
    every = [(segment, rows) for segment in segments for _ in range(frames)]
    return run_files.run_text({**HEADER, "scene": scene, "run_id": f"{scene}{minute}", "started_utc": started(minute),
                               **header}, every)


def rows_of(value):
    return value if isinstance(value, dict) else alike(10.0, wall=value)


def write(tmp_path, pairs, swap=True):
    """Each (old wall, new wall), a scene each; None writes no run. The
    build that runs first swaps from scene to scene."""
    sides = {"old": [], "new": []}
    for i, pair in enumerate(pairs):
        for label, value in zip(("old", "new"), pair, strict=True):
            if value is None:
                continue
            second = (label == "new") != (swap and i % 2 == 1)
            text = value if isinstance(value, str) else run_text(f"map{i:02d}", 2 * i + second, rows_of(value))
            path = tmp_path / f"{label}-{i:02d}.csv"
            path.write_text(text, encoding="utf-8")
            sides[label].append(str(path))
    return sides["old"], sides["new"]


def compare(capsys, old, new, *flags, by="scene"):
    code = cli.main(["compare", "--pair-by", by, "--old", *old, "--new", *new, *flags, "--json"])
    captured = capsys.readouterr()
    compare.stderr = captured.err
    out = json.loads(captured.out) if captured.out else None
    assert out is None or out["exit_code"] == code
    return code, out


def judged(capsys, tmp_path, pairs, *flags, **kw):
    code, out = compare(capsys, *write(tmp_path, pairs), *flags, **kw)
    [measure] = out["result"]["pair_measures"]
    return code, out, measure


def said(out):
    return " ".join(out["summary"])


STEADY = [(2.0 * (i + 1), 2.0 * (i + 1)) for i in range(8)]  # scenes of 2 to 16 ms, unchanged


def moved(*percents):
    """A scene a percent, of 2, 4, 6 ms and so on."""
    return [(2.0 * (i + 1), round(2.0 * (i + 1) * (1 + p / 100), 3)) for i, p in enumerate(percents)]


# -------------------------------------------------------------- the counting

def test_the_range_drops_what_chance_could_put_there():
    """INV-183: at 8, 20 and 68 pairs, 0, 3 and 22 may go the other way,
    and seven pairs can never say."""
    assert [pairing._rank_kept(n, 1) - 1 for n in (8, 20, 68)] == [0, 3, 22]
    assert pairing._rank_kept(7, 1) == 0
    assert [pairing.fewest_pairs(looks) for looks in (1, 2, 3, 5)] == [8, 9, 10, 10]


@pytest.mark.parametrize("n, looks", [(8, 1), (9, 2), (11, 1), (12, 3)])
def test_a_false_call_is_as_rare_as_said(n, looks):
    """INV-183: over every way the pairs can go when nothing changed, all
    alike, the range leaves 0 out no more than 1 time in 100 over the
    looks, and one more dropped pair would pass that."""
    k = pairing._rank_kept(n, looks)
    ways = [sum(way) for way in product((0, 1), repeat=n)]

    def called(rank):
        return sum(rose < rank or n - rose < rank for rose in ways) * 100 * looks
    assert called(k) <= 2**n < called(k + 1)


# --------------------------------------------------------------- the verdict

@pytest.mark.parametrize("pairs, verdict, code", [
    (moved(5, 6, 7, 8, 5, 6, 7, 8), "slower", 1),
    (moved(-5, -6, -7, -8, -5, -6, -7, -8), "faster", 0),
    (STEADY, "unchanged", 0),
    (moved(1, 1, -1, 1, 2, 1, -2, 1), "unchanged", 0),
    (moved(20, 20, 20, 20, 20, 20, 20, -20), "noisy", 2),
    (moved(20, 20, 20, 20, 20, 20, 20), "too_few", 2),
])
def test_the_verdict(capsys, tmp_path, pairs, verdict, code):
    """INV-184: the range against 0 and against the floor."""
    got, out, measure = judged(capsys, tmp_path, pairs)
    assert (got, measure["verdict"]) == (code, verdict)
    assert out["verdict"] == {0: "pass", 1: "fail", 2: "inconclusive"}[code]
    assert (measure["low"] is None) == (verdict == "too_few")
    assert "not any one scene" in said(out)


def test_a_change_must_reach_both_floors(capsys, tmp_path):
    """INV-184: the middle change in ms and the middle of the scenes' own
    percents, each against its own flag."""
    pairs = moved(4, 4, 4, 4, 4, 4, 4, 4)  # 0.08 to 0.64 ms: middle 0.36 ms
    for flags, verdict in (((), "slower"), (("--min-ms", "0.3"), "slower"), (("--min-pct", "4.5"), "unchanged"),
                           (("--min-ms", "0.4"), "noisy"), (("--min-ms", "0.7"), "unchanged")):
        _, out, measure = judged(capsys, tmp_path, pairs, *flags)
        assert measure["verdict"] == verdict, flags
    assert "A change counts from 0.700 ms and 3%." in said(out)


def test_the_percent_is_the_middle_of_each_scenes_own(capsys, tmp_path):
    """INV-184: not the middle ms over some middle frame time, which the
    heavy scenes would set (DOOM Ants, Vestige)."""
    pairs = [(2.0, 2.2)] * 5 + [(20.0, 20.4)] * 4  # 10% on five light scenes, 2% on four heavy ones
    _, out, measure = judged(capsys, tmp_path, pairs)
    assert (measure["change"], measure["change_pct"]) == (0.2, 10.0)
    assert (measure["low_pct"], measure["high_pct"]) == (2.0, 10.0)
    assert "+0.200 ms (99% range +0.200 to +0.400), +10.00% (+2.00% to +10.00%)" in said(out)


def test_an_equal_pair_goes_neither_way(capsys, tmp_path):
    """INV-184: it stays among the pairs, so one is enough to hold back
    eight, and the text counts it (DOOM Ants, Vestige)."""
    code, out, measure = judged(capsys, tmp_path, [*moved(9, 9, 9, 9, 9, 9, 9), (20.0, 20.0)])
    assert (code, measure["verdict"]) == (2, "noisy")
    assert (measure["pairs"], measure["rose"], measure["fell"], measure["equal"]) == (8, 7, 0, 1)
    assert "7 slower, 0 faster, 1 equal" in said(out)


def test_a_gpu_change_is_no_finer_than_the_clock(capsys, tmp_path):
    """INV-184: the largest gpu_tick_ns of any pair is a floor too."""
    pairs = [(alike(10.0), alike(10.5))] * 7
    ticking = tuple(run_text("map07", 14 + i, alike(10.0 + i / 2), gpu_tick_ns=1000000.0) for i in (0, 1))
    _, _, measure = judged(capsys, tmp_path, [*pairs, ticking], "--measure", "gpu/opaque")
    assert (measure["floor"], measure["verdict"]) == (1.0, "unchanged")


def test_memory_is_larger_not_slower(capsys, tmp_path):
    """INV-184: a mem measure has --min-mb and its own words."""
    pairs = [({**alike(10.0), ("mem", "heap"): 100.0}, {**alike(10.0), ("mem", "heap"): 110.0})] * 8
    code, out, measure = judged(capsys, tmp_path, pairs, "--measure", "mem/heap")
    assert (code, measure["verdict"], measure["unit"]) == (1, "larger", "MB")
    assert "the new build uses more memory" in said(out) and "8 larger, 0 smaller" in said(out)
    assert judged(capsys, tmp_path, pairs, "--measure", "mem/heap", "--min-mb", "11")[2]["verdict"] == "unchanged"


def test_a_pass_that_was_free_has_no_percent(capsys, tmp_path):
    """INV-184: from 0 to something is past any percent, and JSON has no
    word for that."""
    code, out, measure = judged(capsys, tmp_path, [(alike(0.0), alike(1.0))] * 8, "--measure", "gpu/opaque")
    assert (code, measure["verdict"], measure["change_pct"], measure["high_pct"]) == (1, "slower", None, None)
    assert "with no percent, since the old value is 0 in too many of the scenes" in said(out)


def test_percents_with_no_end_both_ways(capsys, tmp_path):
    """INV-184: half the scenes from 0 up and half from 0 down have no
    middle percent, and are no crash."""
    pairs = [(alike(0.0), alike(1.0 if i % 2 else -1.0)) for i in range(8)]
    code, _, measure = judged(capsys, tmp_path, pairs, "--measure", "gpu/opaque")
    assert (code, measure["verdict"], measure["change"], measure["change_pct"]) == (2, "noisy", 0.0, None)


def test_a_change_too_small_to_count_is_not_called_disagreement(capsys, tmp_path):
    """INV-184: all eight slower, by less than the floor in the middle and
    more at the end."""
    code, out, measure = judged(capsys, tmp_path, moved(4, 4, 4, 4, 4, 4, 4, 9), "--min-ms", "0.5")
    assert (code, measure["verdict"], measure["rose"]) == (2, "noisy", 8)
    assert "changed, but not clearly by enough to count" in said(out)
    assert "the new build is slower, but not clearly by enough to count" in said(out)
    assert "disagree" not in said(out)


def test_a_change_just_under_the_floor_is_shown_as_under_it(capsys, tmp_path):
    """INV-184: 0.0495 ms is not printed as the 0.050 it misses."""
    pairs = [(1.0, 1.049)] * 4 + [(1.0, 1.05)] * 4
    assert "is +0.0495 ms" in said(judged(capsys, tmp_path, pairs)[1])
    _, out, measure = judged(capsys, tmp_path, [(16.689, 17.189)] * 8)  # 2.996%, under 3
    assert (measure["verdict"], measure["change_pct"]) == ("unchanged", 2.99) and "+2.99%" in said(out)


# --------------------------------------------------------------- the pairing

def test_scenes_pair_by_name_in_any_order(capsys, tmp_path):
    """INV-185: the order given does not matter under scene."""
    old, new = write(tmp_path, moved(5, 6, 7, 8, 5, 6, 7, 8))
    _, plain = compare(capsys, old, new)
    _, turned = compare(capsys, old, new[::-1])
    assert plain["result"]["pair_measures"] == turned["result"]["pair_measures"]
    assert [p["name"] for p in turned["result"]["pairs"]] == [f"map{i:02d}" for i in range(8)]


def test_a_scene_run_twice_on_a_side_is_refused(capsys, tmp_path):
    """INV-185: which of the two to pair is not ours to pick."""
    old, new = write(tmp_path, STEADY)
    assert compare(capsys, [*old, old[0]], new) == (3, None)
    assert "scene 'map00' has two old runs" in compare.stderr and "--pair-by order" in compare.stderr
    assert compare(capsys, old, old) == (3, None)  # a build against itself is a slip, not a pass
    assert "takes each file once" in compare.stderr


def test_order_pairs_the_runs_as_given(capsys, tmp_path):
    """INV-185: for repeats of one scene; the sides must be as long."""
    texts = [(run_text("map", 2 * i, rows_of(10.0)), run_text("map", 2 * i + 1, rows_of(10.5 + i / 10)))
             for i in range(8)]
    old, new = write(tmp_path, texts)
    code, out = compare(capsys, old, new, by="order")
    [measure] = out["result"]["pair_measures"]
    assert (code, measure["verdict"], measure["pairs"]) == (1, "slower", 8)
    assert [d["pair"] for d in measure["differences"]][:2] == ["pair 1", "pair 2"]
    assert "Over 8 pairs the new build is slower" in said(out)
    assert compare(capsys, old, new[1:], by="order") == (3, None)
    assert "8 old and 7 new" in compare.stderr
    assert compare(capsys, [*old[1:], old[1]], new, by="order") == (3, None)  # one measurement is not two pairs
    assert "takes each file once" in compare.stderr and "is given twice" in compare.stderr
    gone = str(tmp_path / "gone.csv")
    assert compare(capsys, [*old, gone, gone], [*new, *new[:2]], by="order") == (3, None)
    assert "gone.csv is given twice" in compare.stderr


# --------------------------------------------------------------- left out

GOOD = moved(9, 9, 9, 9, 9, 9, 9, 9)


@pytest.mark.parametrize("odd, reason", [
    ((16.0, None), "no new run"),
    ((None, 16.0), "no old run"),
    ((16.0, run_text("map08", 17, rows_of(16.0), resolution=[1, 1])), "resolution differs"),
    ((16.0, run_text("map08", 17, rows_of(16.0)).rsplit("# frameledger-close", 1)[0]), "new has no close line"),
    ((16.0, run_text("map08", 17, rows_of(16.0), load={"start": 0.1, "end": 0.1, "peak": 0.9})), "under load"),
    ((16.0, run_text("map08", 17, rows_of(16.0)) + "junk\n"), "the new run is unread"),
    ((16.0, run_text("map08", 17, rows_of(16.0), frames=0)), "the new run has no frame/wall to judge"),
    ((run_text("map08", 16, rows_of(16.0), frames=0), run_text("map08", 17, rows_of(16.0), frames=0)),
     "the old run has no frame/wall to judge"),
    ((16.0, "not a run\n"), "no new run"),  # its scene cannot be told, so it is unread beside the pair
])
def test_a_pair_left_out_makes_it_inconclusive(capsys, tmp_path, odd, reason):
    """INV-186: a broken scene must not vanish into a verdict, not even a
    failing one; the other scenes' figures are still given, marked."""
    code, out, measure = judged(capsys, tmp_path, [*GOOD, odd])
    assert (code, out["verdict"]) == (2, "inconclusive")
    assert (measure["verdict"], measure["pairs"]) == ("slower", 8)
    left = [p for p in out["result"]["pairs"] if p["reason"]]
    assert [p["name"] for p in left] == ["map08"] and reason in left[0]["reason"]
    assert "are not the verdict" in said(out) and f"Left out: map08 ({left[0]['reason']})." in out["summary"]
    unread = odd[1] == "not a run\n"
    assert len(out["result"]["unread"]) == unread
    assert f"1 of 9 scenes{' and 1 file' * unread} could not be judged" in said(out)


def test_a_file_of_no_scene_makes_it_inconclusive(capsys, tmp_path):
    """INV-186: alone, beside eight good pairs."""
    old, new = write(tmp_path, GOOD)
    junk = tmp_path / "junk.csv"
    junk.write_text("not a run\n", encoding="utf-8")
    code, out = compare(capsys, old, [*new, str(junk)])
    assert (code, out["result"]["pair_measures"][0]["verdict"]) == (2, "slower")
    assert "The compare is inconclusive: 1 file could not be judged" in said(out)


def test_a_file_that_changes_scene_is_left_out(capsys, tmp_path, monkeypatch):
    """INV-186: its header named another scene when the pairs were made."""
    old, new = write(tmp_path, [(16.0, 16.0)])
    monkeypatch.setattr(pairing.scenes, "scene_of", lambda *_: ("map99", None))
    _, out = compare(capsys, old, new)
    assert out["result"]["pairs"][0]["reason"] == "the old run changed since it was first read"


def test_a_key_one_pair_names_is_held_to_in_all(capsys, tmp_path):
    """INV-186: must_match, as for the steps and variants of one compare (FLED-0131)."""
    naming = {"extra": {"timing": 1}, "must_match": ["extra.timing"]}
    first = tuple(run_text("map08", 16 + i, rows_of(16.0), **naming) for i in (0, 1))
    odd = tuple(run_text("map09", 18 + i, rows_of(16.0), extra={"timing": i}) for i in (0, 1))
    _, out = compare(capsys, *write(tmp_path, [*GOOD, first, odd]))
    [left] = [p for p in out["result"]["pairs"] if p["reason"] and p["name"] == "map09"]
    assert "extra.timing differs" in left["reason"]


def test_a_key_that_cannot_be_compared_leaves_its_pair_out(capsys, tmp_path):
    """INV-186: a value past what can be compared loses one pair, not the answer."""
    odd = tuple(run_text("map08", 16 + i, rows_of(16.0), extra={"timing": "HUGE"}, must_match=["extra.timing"])
                .replace('"HUGE"', "1e999") for i in (0, 1))
    code, out = compare(capsys, *write(tmp_path, [*GOOD, odd]))
    assert (code, out["result"]["pair_measures"][0]["pairs"]) == (2, 8)
    assert "extra.timing" in out["result"]["pairs"][8]["reason"]


def test_an_override_lets_a_pair_in(capsys, tmp_path):
    """INV-186: as under a plain compare, and one no pair needed is unused."""
    old, new = write(tmp_path, [*GOOD, (16.0, run_text("map08", 17, rows_of(17.6), resolution=[1, 1]))])
    code, out = compare(capsys, old, new, "--override", "resolution=scaled", "--override", "tier=none")
    assert (code, out["result"]["pair_measures"][0]["pairs"]) == (1, 9)
    assert out["summary"][0].startswith("Overrides given: resolution may differ")
    assert [w["message"].split()[1] for w in out["warnings"] if w["code"] == "override_unused"] == ["tier"]
    assert "but it differs in no pair" in said(out)


def test_no_pair_compared_is_an_error(capsys, tmp_path):
    """INV-186: a wrong folder is not a pass, nor merely unclear."""
    code, out = compare(capsys, *write(tmp_path, [(16.0, None), (None, 16.0)]))
    assert (code, out["verdict"], out["result"]["pair_measures"]) == (3, "error", [])
    assert "No scene could be compared: map00 (no new run), map01 (no old run)." in out["summary"]


# --------------------------------------------------------------- the measures

def test_a_name_no_run_has_is_an_error(capsys, tmp_path):
    """INV-187: a misspelt name must not pass by judging nothing."""
    code, out = compare(capsys, *write(tmp_path, STEADY), "--measure", "gpu/opaqe")
    assert (code, set(out["result"])) == (3, {"named_measures", "baseline", "warmup_s"})
    assert "No run has gpu/opaqe" in said(out)
    broken = run_text("map08", 17, rows_of(16.0)) + "junk\n"
    _, out = compare(capsys, *write(tmp_path, [*STEADY, (16.0, broken)]), "--measure", "gpu/opaqe")
    assert "No run read has gpu/opaqe" in said(out)  # the broken one may


def test_measures_share_the_99_percent(capsys, tmp_path):
    """INV-187: two measures need nine pairs, not eight."""
    flags = ("--measure", "frame/wall:median", "--measure", "gpu/opaque")
    code, out = compare(capsys, *write(tmp_path, GOOD), *flags)
    assert code == 2 and {m["fewest_pairs"] for m in out["result"]["pair_measures"]} == {9}
    assert "it needs at least 9" in said(out)
    code, out = compare(capsys, *write(tmp_path, [*GOOD, (18.0, 20.0)]), *flags)
    assert code == 1 and "2 measures share the 99%" in said(out)


def test_a_kind_few_scenes_have_is_passed_over(capsys, tmp_path):
    """INV-187: beside a kind that was judged, and it takes no share of
    the 99%; a measure with no kind judged leaves the answer open."""
    both = [run_text("map08", 16 + i, rows_of(16.0 + i), segments=("view:1", "spot:1")) for i in (0, 1)]
    code, out = compare(capsys, *write(tmp_path, [*GOOD, tuple(both)]))
    kinds = {m["segment_kind"]: m for m in out["result"]["pair_measures"]}
    assert (code, kinds["spot"]["verdict"], kinds["view"]["verdict"]) == (1, "too_few", "slower")
    assert kinds["view"]["fewest_pairs"] == 8
    assert ("frame/wall median in spot is not judged: 1 scene holds it in both runs, and it needs at least 8"
            in said(out))


def test_a_pass_only_one_run_has_is_counted(capsys, tmp_path):
    """INV-187: such a pair has no difference, so it is no pair of that
    measure; the text says how many there were."""
    without = {key: value for key, value in alike(10.0).items() if key != ("gpu", "opaque")}
    pairs = [(alike(10.0), alike(11.0))] * 8 + [(without, alike(11.0))]
    code, out, measure = judged(capsys, tmp_path, pairs, "--measure", "gpu/opaque")
    assert (code, measure["pairs"], measure["one_sided"]) == (1, 8, 1)
    assert "1 scene had it in one run only" in said(out)


def test_a_kind_one_build_renamed_is_not_passed(capsys, tmp_path):
    """INV-187: view is unchanged, and fight became combat: neither is
    judged, both are named, and enough scenes hold them to have been."""
    def runs(i, only=False):
        return tuple(run_text(f"map{i:02d}", 2 * i + side, rows_of(16.0), segments=("view:1", kind) if not only or side
                              else ("view:1",)) for side, kind in enumerate(("fight:1", "combat:1")))
    code, out = compare(capsys, *write(tmp_path, [runs(i) for i in range(8)]))
    assert (code, [m["verdict"] for m in out["result"]["pair_measures"]]) == (2, ["unchanged"])
    assert [(m["segment_kind"], m["old"], m["new"]) for m in out["result"]["one_run_only"]] == [
        ("combat", 0, 8), ("fight", 8, 0)]
    assert "is in one run only of too many scenes" in said(out)
    # In one scene alone it is named and passed over, as a kind few scenes have is.
    code, out = compare(capsys, *write(tmp_path, [*STEADY[:7], runs(7)]))
    assert code == 0 and "combat is not judged: no scene holds it in both runs" in said(out)


def test_a_kind_mostly_in_one_run_is_not_passed(capsys, tmp_path):
    """INV-187: one scene holds it in both runs, and seven in one."""
    def runs(i):
        return tuple(run_text(f"map{i:02d}", 2 * i + side, rows_of(16.0),
                              segments=("view:1", "spot:1") if side or not i else ("view:1",)) for side in (0, 1))
    assert compare(capsys, *write(tmp_path, [runs(i) for i in range(8)]))[0] == 2
    # A second kind judged raises the pairs a verdict needs to nine, not the scenes that make this one matter.
    flags = ("--measure", "frame/wall:median", "--measure", "cpu/sim")
    code, out = compare(capsys, *write(tmp_path, [*(runs(i) for i in range(8)), (16.0, 16.0)]), *flags)
    assert (code, "is in one run only of too many scenes" in said(out)) == (2, True)


def test_a_min_far_below_the_median_warns(capsys, tmp_path):
    """INV-188: a run's own warning, named by its scene, as a plain compare gives it."""
    text = run_text("map08", 17, alike(10.0))
    skipped = text.replace("gpu,opaque,0,10.000", "gpu,opaque,0,1.000", 1)
    assert skipped != text
    _, out = compare(capsys, *write(tmp_path, [*[(alike(10.0), alike(10.0))] * 8, (alike(10.0), skipped)]),
                     "--measure", "gpu/opaque:min")
    [warned] = [w["message"] for w in out["warnings"] if w["code"] == "min_far_below_median"]
    assert warned.startswith("map08: the new run has a gpu/opaque min")


# --------------------------------------------------------------- the order

def test_the_order_of_the_runs_warns(capsys, tmp_path):
    """INV-188: all of one build first, or one build first in every pair,
    can each read as a change (DOOM Ants)."""
    def codes(old, new):
        return {w["code"] for w in compare(capsys, old, new)[1]["warnings"]}
    assert not codes(*write(tmp_path, STEADY))
    assert codes(*write(tmp_path, STEADY, swap=False)) == {"same_side_first"}
    blocks = [(run_text(f"map{i:02d}", i, rows_of(16.0)), run_text(f"map{i:02d}", 30 + i, rows_of(16.0)))
              for i in range(8)]
    assert codes(*write(tmp_path, blocks)) == {"not_interleaved"}


def test_warnings_name_their_scene_and_builds_are_checked_over_all(capsys, tmp_path):
    """INV-188: a pair's own warnings open with its name; a set of two
    builds is seen though each pair holds one run a side."""
    odd = (run_text("map08", 16, rows_of(16.0), commit="zzz", turbo=True),
           run_text("map08", 17, rows_of(16.0), turbo=False))
    _, out = compare(capsys, *write(tmp_path, [*STEADY, odd]))
    warned = {w["code"]: w["message"] for w in out["warnings"]}
    assert warned["turbo_differs"].startswith("map08: the old runs' turbo is true")
    assert warned["mixed_build"].startswith("the old runs differ in commit")


# --------------------------------------------------------------- the flags

@pytest.mark.parametrize("flags, named", [
    (("--by-scene",), "--by-scene"), (("--settle",), "--settle"), (("--baseline", "b"), "--baseline"),
])
def test_flags_that_judge_sets_are_refused(capsys, tmp_path, flags, named):
    old, new = write(tmp_path, STEADY[:1])
    assert compare(capsys, old, new, *flags) == (3, None)
    assert f"{named} cannot be given with it" in compare.stderr


def test_other_shapes_of_compare_refuse_it(capsys, tmp_path):
    old, new = write(tmp_path, STEADY)
    for args in (["--base", *old, "--variant", "fog", *new], ["--varies", "lights", "--step", "1", *old]):
        assert cli.main(["compare", "--pair-by", "scene", *args]) == 3
        assert "--pair-by cannot be given with them" in capsys.readouterr().err


def test_the_text_lists_what_moved_most(capsys, tmp_path):
    """INV-184: by percent, ten at most, within 100 columns, and never as a verdict."""
    old, new = write(tmp_path, moved(*range(1, 13)))
    cli.main(["compare", "--pair-by", "scene", "--old", *old, "--new", *new])
    lines = capsys.readouterr().out.splitlines()
    top = next(i for i, line in enumerate(lines) if "the scenes that moved most, not judged one by one:" in line)
    assert [line.split()[0] for line in lines[top + 2:top + 12]] == [f"map{i:02d}" for i in range(11, 1, -1)]
    assert lines[top + 2].split() == ["map11", "24.000", "26.880", "+2.880", "+12.00%"]
    assert lines[top + 12].strip() == "2 more: see --json."
    assert max(len(line) for line in lines[top:]) <= 100


def test_a_warmup_is_left_out_of_every_run(capsys, tmp_path):
    old, new = write(tmp_path, GOOD)
    _, out = compare(capsys, old, new, "--warmup-s", "0.01")
    assert out["result"]["warmup_s"] == 0.01 and "0.01" in said(out)
    junk = [tmp_path / name for name in ("a.csv", "b.csv")]
    for path in junk:
        path.write_text("not a run\n", encoding="utf-8")
    _, out = compare(capsys, [str(junk[0])], [str(junk[1])], "--warmup-s", "0.01", by="order")
    assert "0.01" not in said(out)  # no run was read, so nothing was left out of one
