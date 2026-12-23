"""A second look at a measure too noisy for its spread (compare --settle).

docs/specs/FLED-0001-run-file-format.md § 4.26. compare's first look
asks for a change above the runs' range, and a range only widens as runs
are added. This one asks how the two sets rank against each other, which
sharpens with every run. It takes the difference between every new run
and every old one, and drops from each end as many as chance alone could
put there: the exact Mann-Whitney count, in integers. What is left holds
the change with 99% confidence, shared over every measure looked at, so
twenty noisy passes do not give twenty chances of a false change.

Values are thousandths, as stats.py's. Imports no other analyser file.
"""

from __future__ import annotations

import math
from fractions import Fraction
from functools import cache
from typing import NamedTuple

ONE_IN = 200  # each end of the range is wrong at most once in this many: 99% for the two
MOST_RUNS = 100  # a set, as many as alternate takes; the counting grows with the cube of the runs
# A range just narrow enough settles a change only half the time, since the
# next runs' change is as often smaller as larger. This many times the runs
# settles it about 4 times in 5: ((2.576 + 0.842) / 2.576)², from the normal
# quantiles of 99.5% and 80%.
MARGIN = Fraction(7, 4)


class Look(NamedTuple):
    """What the second look says of one measure."""
    verdict: str  # one of compare.change_verdict's words
    low: int | None  # the range holding the change; None with too few runs to give one
    high: int | None
    fewest_runs: int  # a set, for the look to give a range at all
    runs_needed: int | None  # a set, to settle it; None when settled, or when it cannot be estimated


@cache
def _tail_counts(old: int, new: int) -> list[int]:
    """For u from 0 to half the (old run, new run) pairs: how many of the
    orders the runs can take, all equally likely when nothing changed,
    have at most u pairs with the new run below the old. These are the
    Gaussian binomial's coefficients, summed."""
    counts = [1] + [0] * (old * new // 2)
    for i in range(1, old + 1):  # times (1 - q^(new + i)) / (1 - q^i)
        for u in range(len(counts) - 1, new + i - 1, -1):
            counts[u] -= counts[u - new - i]
        for u in range(i, len(counts)):
            counts[u] += counts[u - i]
    for u in range(1, len(counts)):
        counts[u] += counts[u - 1]
    return counts


def _rank_kept(old: int, new: int, looks: int) -> int:
    """k, where the range runs from the k-th lowest difference to the k-th
    highest; 0 when there are too few runs for a range."""
    orders = math.comb(old + new, old)
    # Some count always passes: half the pairs hold at least half the orders.
    return next(u for u, count in enumerate(_tail_counts(old, new)) if count * ONE_IN * looks > orders)


def fewest_runs(looks: int) -> int:
    """The fewest runs a set, both sets alike, that give a range: where
    every new run above every old one is rare enough not to be chance."""
    runs = 1
    while math.comb(2 * runs, runs) < ONE_IN * looks:
        runs += 1
    return runs


def second_look(old: list[int], new: list[int], change: Fraction, floor: Fraction, looks: int) -> Look:
    """Judge `change`, the new centre less the old, by rank. `looks` is how
    many measures share the confidence. slower and faster need the whole
    range on one side of 0 and the change at least the floor; unchanged
    needs the whole range inside the floor; anything else is still noisy.
    So is a change outside its own range: a difference of medians can be,
    where the runs fall into groups, and more runs would not mend that."""
    k = _rank_kept(len(old), len(new), looks)
    if not k:
        return Look("noisy", None, None, fewest_runs(looks), None)
    differences = sorted(after - before for before in old for after in new)
    low, high = differences[k - 1], differences[-k]
    needed = None
    if not low <= change <= high:
        verdict = "noisy"
    elif low > 0 and change >= floor:
        verdict = "slower"
    elif high < 0 and -change >= floor:
        verdict = "faster"
    elif -floor < low and high < floor:
        verdict = "unchanged"
    else:
        verdict = "noisy"
        needed = _runs_needed(max(len(old), len(new)), high - low, change, floor)
    return Look(verdict, low, high, fewest_runs(looks), needed)


def _runs_needed(runs: int, width: int, change: Fraction, floor: Fraction) -> int | None:
    """How many runs a set would settle it, were the change and the runs'
    scatter as they look now. Half the range must shrink to the gap: from
    the change to 0, or to the floor for a change under it. It shrinks as
    the square root of the runs. None for no gap: a change of 0 with a
    floor of 0."""
    gap = abs(change) if abs(change) >= floor else floor - abs(change)
    if not gap:
        return None
    return max(runs + 1, math.ceil(runs * (Fraction(width, 2) / gap) ** 2 * MARGIN))
