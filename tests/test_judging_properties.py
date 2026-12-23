"""FLED-0141: what must hold of the judging maths for any runs at all.

Each case is a few sets of runs drawn at random, from few enough values
that ties are common. A case number names the same runs on every Python
version, since every draw comes from Random.random(). A rule that breaks
prints its case number.
"""

import math
import random
import statistics
from decimal import Decimal
from fractions import Fraction

import pytest

import compare
import settling
import stats

CASES = range(400)
OPPOSITE = {"slower": "faster", "faster": "slower", "noisy": "noisy", "unchanged": "unchanged"}


class Case:
    """Two sets of 3 to 12 runs, in thousandths, and a floor."""

    def __init__(self, number):
        self.draw = random.Random(number).random
        width = self.pick([1, 3, 40, 2000])
        apart = self.pick([0, 1, 20, 1000, 4000])
        self.old = [10_000 + self.below(width) for _ in range(3 + self.below(10))]
        self.new = [10_000 + apart + self.below(width) for _ in range(3 + self.below(10))]
        self.floor = Fraction(self.pick([0, 1, 7, 300, 1000]))

    def below(self, n):
        return int(self.draw() * n)

    def pick(self, items):
        return items[self.below(len(items))]


def first_look(old, new, floor):
    return compare.change_verdict(compare.centre(new) - compare.centre(old), compare.spread_of(old, new), floor)


def second_look(old, new, floor, looks=1):
    return settling.second_look(old, new, compare.centre(new) - compare.centre(old), floor, looks)


@pytest.mark.parametrize("percent", [0, 50, 99, 100])
def test_a_percentile_is_the_smallest_value_enough_runs_reach(percent):
    """Nearest rank, stated without a rank: at least that percent of the
    values, and at least one, are at or below it; of no smaller value is
    that true. Over 100 values, the 99th percentile is not the largest."""
    for number in CASES:
        case = Case(number)
        values = case.old + [10_000 + case.below(5000) for _ in range(case.pick([0, 150]))]
        got = stats.percentile(values, percent)
        needed = max(math.ceil(Fraction(percent * len(values), 100)), 1)
        assert got in values and sum(v <= got for v in values) >= needed, number
        assert sum(v < got for v in values) < needed, number


def test_the_centre_is_the_median_and_the_spread_the_wider_range():
    for number in CASES:
        case = Case(number)
        assert compare.centre(case.old) == statistics.median(map(Fraction, case.old)), number
        both = [abs(a - b) for runs in (case.old, case.new) for a in runs for b in runs]
        assert compare.spread_of(case.old, case.new) == max(both), number


def test_the_floor_is_the_larger_part_and_only_a_gpu_timing_has_a_tick():
    # The figures by hand: 0.3 ms, 3% of 20 ms, and a tick of 1 ms.
    for measure, centre, floor in ((("cpu", "sim"), 5000, 300), (("cpu", "sim"), 20_000, 600),
                                   (("gpu", "sky"), 20_000, 1000), (("frame", "gpu_span"), 5000, 1000)):
        assert compare.change_floor(*measure, Fraction(centre), Decimal("0.3"), Decimal(3), Fraction(1000)) == floor
    for number in CASES:
        case = Case(number)
        minimum, percent = Decimal(case.pick(["0", "0.05", "0.3", "2"])), Decimal(case.pick(["0", "3", "12.5"]))
        centre, tick = compare.centre(case.old), Fraction(case.pick([0, 10, 5000]))
        plain = max(Fraction(minimum) * 1000, centre * Fraction(percent) / 100)
        for measure, floor in {("cpu", "sim"): plain, ("frame", "wall"): plain, ("mem", "heap"): plain,
                               ("gpu", "sky"): max(plain, tick), ("frame", "gpu_span"): max(plain, tick)}.items():
            assert compare.change_floor(*measure, centre, minimum, percent, tick) == floor, (number, measure)


@pytest.mark.parametrize("look", [first_look, lambda *sets: second_look(*sets).verdict], ids=["first", "second"])
def test_what_no_verdict_may_depend_on(look):
    """The runs' order, a constant added to every run, and which set is
    called old, but for the word's direction."""
    for number in CASES:
        case = Case(number)
        verdict = look(case.old, case.new, case.floor)
        assert look(case.old[::-1], sorted(case.new), case.floor) == verdict, number
        assert look([v + 777 for v in case.old], [v + 777 for v in case.new], case.floor) == verdict, number
        assert look(case.new, case.old, case.floor) == OPPOSITE[verdict], number


@pytest.mark.parametrize("look", [first_look, lambda *sets: second_look(*sets).verdict], ids=["first", "second"])
def test_a_called_change_is_real_and_a_larger_one_is_called_too(look):
    called = 0
    for number in CASES:
        case = Case(number)
        if look(case.old, case.new, case.floor) != "slower":
            continue
        called += 1
        change = compare.centre(case.new) - compare.centre(case.old)
        assert change > 0 and change >= case.floor, number
        if look is first_look:
            assert change > compare.spread_of(case.old, case.new), number
        assert look(case.old, [v + 50 for v in case.new], case.floor) == "slower", number
    assert called > 20  # or the cases say nothing


def test_unchanged_is_never_said_of_a_change_that_counts():
    said = [0, 0]
    for number in CASES:
        case = Case(number)
        change = abs(compare.centre(case.new) - compare.centre(case.old))
        verdicts = (first_look(case.old, case.new, case.floor), second_look(case.old, case.new, case.floor).verdict)
        for i, verdict in enumerate(verdicts):
            if case.floor and verdict == "unchanged":
                said[i] += 1
                assert change < case.floor, number
    assert min(said) > 20  # or the cases say nothing


def test_sharing_the_confidence_only_widens_the_range():
    ranges = 0
    for number in CASES:
        case = Case(number)
        alone, shared = (second_look(case.old, case.new, case.floor, looks) for looks in (1, 6))
        if shared.low is None:
            continue
        ranges += 1
        assert shared.low <= alone.low <= alone.high <= shared.high, number
    assert ranges > 20  # or the cases say nothing
