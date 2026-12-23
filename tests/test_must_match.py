"""The header's must_match: extra keys two runs must agree on (FLED-0131).

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-180 and
INV-181, the rules of § 4.2's must_match and § 4.10's refusals.
"""

import json

import pytest

import cli
import run_files
from compare_runs import alike, compare, new, old, run_text, runs

TIMING = ["extra.timing"]


def codes(result):
    return [w["code"] for w in result["warnings"]]


def refused(result):
    return {entry["field"]: entry["values"] for entry in result["result"]["refused"]}


def sets(old_header, new_header):
    return old([10.0] * 3, **old_header), new([10.0] * 3, **new_header)


@pytest.mark.parametrize("old_header, new_header, old_value, new_value", [
    (dict(must_match=TIMING, extra={"timing": 1}), dict(must_match=TIMING, extra={"timing": 2}), 1, 2),
    ({}, dict(must_match=TIMING, extra={"timing": 2}), None, 2),  # older files name nothing (ExperiRays)
    (dict(extra={"timing": 1}), dict(must_match=TIMING, extra={"timing": 2}), 1, 2),
    (dict(must_match=TIMING, extra={"timing": 1}), dict(extra={"dials": 1}), 1, None),
    (dict(must_match=TIMING, extra={"timing": 1}), dict(must_match=TIMING, extra={"timing": True}), 1, True),
    (dict(must_match=TIMING, extra={"timing": 1}), dict(must_match=TIMING, extra={"timing": "1"}), 1, "1"),
    (dict(must_match=TIMING, extra={"timing": 1}), dict(must_match=TIMING, extra={"timing": "n1"}), 1, "n1"),
    (dict(must_match=TIMING, extra={"timing": [0.5]}), dict(must_match=TIMING, extra={"timing": ["1/2"]}),
     [0.5], ["1/2"]),
    # Two whole numbers one float holds as one.
    (dict(must_match=TIMING, extra={"timing": 2**53}), dict(must_match=TIMING, extra={"timing": 2**53 + 1}),
     2**53, 2**53 + 1),
])
def test_a_named_key_that_differs_refuses(capsys, tmp_path, old_header, new_header, old_value, new_value):
    """INV-180: whichever run names it; a key left out matches only one left
    out. The refusal gives both values, and the override lets it through."""
    before, after = sets(old_header, new_header)
    code, result = compare(capsys, tmp_path, before, after)
    assert (code, result["verdict"]) == (3, "error")
    assert refused(result) == {"extra.timing": {"old-1": old_value, "old-2": old_value, "old-3": old_value,
                                                "new-1": new_value, "new-2": new_value, "new-3": new_value}}
    said = ["absent" if v is None else json.dumps(v) for v in (old_value, new_value)]
    assert result["summary"][0] == (
        f"The runs cannot be compared: extra.timing differs: {said[0]} in old-1, old-2, old-3; {said[1]} in new-1, "
        "new-2, new-3 (--override extra.timing=REASON compares anyway).")
    code, result = compare(capsys, tmp_path, before, after, "--override", "extra.timing=same clock")
    assert (code, result["verdict"]) == (0, "pass")
    assert result["summary"][0] == 'Overrides given: extra.timing may differ ("same clock").'


@pytest.mark.parametrize("old_header, new_header", [
    (dict(must_match=TIMING, extra={"timing": 1}), dict(must_match=TIMING, extra={"timing": 1.0})),
    (dict(must_match=TIMING), dict(must_match=TIMING, extra={"timing": None})),  # null is absent
    (dict(extra={"timing": 1}), dict(extra={"timing": 2})),  # no run names it
    (dict(must_match=TIMING, extra={"timing": 1, "seed": 1}), dict(must_match=TIMING, extra={"timing": 1, "seed": 2})),
])
def test_runs_that_agree_or_name_nothing_are_compared(capsys, tmp_path, old_header, new_header):
    """INV-180: only a named key is checked, and numbers match by value."""
    code, result = compare(capsys, tmp_path, *sets(old_header, new_header))
    assert (code, codes(result)) == (0, [])


def test_the_keys_any_run_names_are_all_checked(capsys, tmp_path):
    """INV-180: two runs with different lists are held to both (UT Ants)."""
    code, result = compare(capsys, tmp_path, *sets(
        dict(must_match=["extra.baker"], extra={"baker": "r7"}), dict(must_match=TIMING, extra={"timing": 2})))
    assert code == 3 and sorted(refused(result)) == ["extra.baker", "extra.timing"]


def test_an_override_that_let_nothing_through_is_unused(capsys, tmp_path):
    """INV-180: whether the runs agree or none names the key."""
    for header in (dict(must_match=TIMING, extra={"timing": 1}), dict(extra={"timing": 1})):
        code, result = compare(capsys, tmp_path, *sets(header, header), "--override", "extra.timing=a slip")
        assert (code, codes(result)) == (0, ["override_unused"])
        assert result["warnings"][0]["message"] == ("--override extra.timing was given, but every run has the same "
                                                    "value or no run's must_match names it")
    code, _ = compare(capsys, tmp_path, *sets({}, {}), "--override", "extra.=x")
    assert code == 3 and "or extra.KEY for a key a must_match names" in compare.stderr


def test_every_command_that_compares_refuses(capsys, tmp_path):
    """INV-180: a scene, a variant, a step, and bisect's references."""
    one, two = (run_files.write_runs(tmp_path, f"t{n}", runs([10.0] * 3, n, must_match=TIMING, extra={"timing": n}))
                for n in (1, 2))
    three = run_files.write_runs(tmp_path, "t3", runs([10.0] * 3, 3, must_match=TIMING, extra={"timing": 1}))
    for args in (["compare", "--by-scene", "--old", *one, "--new", *two],
                 ["compare", "--base", *one, "--variant", "fog", *two],
                 ["compare", "--varies", "lights", "--step", "1", *one, "--step", "2", *two, "--step", "3", *three],
                 ["bisect", "--tested", *three, "--good", *one, "--bad", *two, "--measure", "gpu/opaque",
                  "--kind", "view"]):
        assert cli.main([*args, "--json"]) in (3, 128), args[:2]
        assert "extra.timing differs: " in capsys.readouterr().out, args[:2]


def test_a_key_only_the_last_step_or_variant_names_is_checked_in_all(capsys, tmp_path):
    """INV-180: from the first step to the last is one comparison, and so
    are the variants, ranked together; a later file may be the one to name."""
    sets = [run_files.write_runs(tmp_path, f"t{n}", runs([10.0] * 3, n, extra={"timing": timing}, **names))
            for n, timing, names in ((1, 1, {}), (2, 2, {}), (3, 2, dict(must_match=TIMING)))]
    steps = [arg for n, paths in enumerate(sets, 1) for arg in ("--step", str(n), *paths)]
    for args in (["--varies", "lights", *steps], ["--base", *sets[0], "--variant", "a", *sets[1],
                                                  "--variant", "b", *sets[2]]):
        assert cli.main(["compare", *args, "--json"]) == 3
        result = json.loads(capsys.readouterr().out)["result"]
        first = result["steps"][1]["compare"] if "steps" in result else next(
            v["compare"] for v in result["variants"] if v["name"] == "a")
        assert [entry["field"] for entry in first["refused"]] == ["extra.timing"]


@pytest.mark.parametrize("raw", ["1e400", "[-1e400]", *("[" * n + "]" * n for n in (900, 3000))],
                         ids=["large", "within", "deep", "deeper"])
def test_a_named_value_that_cannot_be_compared_says_so(capsys, tmp_path, raw):
    """INV-180: a number past a double, and nesting too deep to walk. The
    Python version decides whether reading the JSON or comparing the value
    finds the nesting."""
    header = dict(must_match=TIMING, extra={"timing": "RAW"})
    before = [text.replace('"RAW"', raw) for text in old([10.0] * 3, **header)]
    code, result = compare(capsys, tmp_path, before, new([10.0] * 3, **header))
    said = compare.stderr + " ".join(result["summary"] if result else [])
    refusals = ["the header's extra.timing holds a number too large"]
    if raw.startswith("[["):
        refusals.append("not valid JSON: it is nested too deep to read")
    assert code == 3 and "Traceback" not in said
    assert any(f"old-1.csv, line 1: {refusal}" in said for refusal in refusals)


@pytest.mark.parametrize("value, bad", [
    ([], False), (["extra.timing", "extra.a-b_c.d"], False), (["extra." + "k" * 64], False),
    ("extra.timing", True), (None, True), ({"extra.timing": 1}, True), ([1], True), (["timing"], True),
    (["extra."], True), (["extra.a b"], True), (["extra.a\n"], True), (["extra." + "k" * 65], True),
    (["scene"], True),
])
def test_a_must_match_of_another_shape_warns(capsys, tmp_path, value, bad):
    """INV-181: never a breach, since releases before FLED-0131 read it."""
    path = tmp_path / "run.csv"
    path.write_text(run_text(alike(10.0), must_match=value), encoding="utf-8")
    assert cli.main(["check", str(path), "--json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert codes(result).count("must_match_shape") == bad


def test_the_good_names_beside_a_bad_one_are_still_checked(capsys, tmp_path):
    """INV-181: one slip does not switch the check off."""
    code, result = compare(capsys, tmp_path, *sets(
        dict(must_match=[{"key": 1}, "scene ", "extra.timing"], extra={"timing": 1}), dict(extra={"timing": 2})))
    assert code == 3 and list(refused(result)) == ["extra.timing"]


@pytest.mark.parametrize("value", [True, False, {"on": True, "dials": [1, False]}])
def test_a_named_key_holding_true_or_false_matches_itself(capsys, tmp_path, value):
    header = dict(must_match=TIMING, extra={"timing": value})
    code, result = compare(capsys, tmp_path, *sets(header, header))
    assert (code, result["verdict"]) == (0, "pass"), result["summary"]
