"""Numbers in, numbers out. Imports no other analyser file.

Values are exact integers (thousandths, as ledger.py keeps them), so no
statistic here rounds.
"""

from __future__ import annotations


# The percentile rank each statistic a command can judge stands for. The
# nearest rank 0 is the smallest value, the best of N repeats (FLED-0137).
RANKS = {"median": 50, "p99": 99, "min": 0}


def percentile(values: list[int], p: int) -> int:
    """The p-th percentile by nearest rank (docs/specs/FLED-0001-run-file-format.md
    § 4.8): of n sorted values, the one at rank ceil(p * n / 100), and at
    least rank 1, so p = 0 is the smallest value (RANKS' min)."""
    return percentiles(values, p)[0]


def percentiles(values: list[int], *ps: int) -> tuple[int, ...]:
    """Several nearest-rank percentiles of one list, sorting it once."""
    if not values:
        raise ValueError("a percentile needs at least one value")
    ordered = sorted(values)
    return tuple(nearest_rank(ordered, p, 100) for p in ps)


def nearest_rank(ordered: list[int], part: int, whole: int) -> int:
    """Of sorted values, the one at rank ceil(part * n / whole): the 99.9th
    percentile is part 999 of 1000. Counted in integers, since in floating
    point ceil(99.9 * n / 100) is one rank high at n = 41000 (UT Ants)."""
    return ordered[max(-(-part * len(ordered) // whole), 1) - 1]


def median(values: list[int]) -> int:
    """The nearest-rank 50th percentile: the lower middle of an even count."""
    return percentile(values, 50)
