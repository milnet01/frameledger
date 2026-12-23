"""`report`'s hitches: the frames much slower than the frames around them
(docs/specs/FLED-0001-run-file-format.md § 4.8, FLED-0058).

A frame is measured against its neighbours as `explain` measures it, so at
the default limits the two commands name the same frames of the same run.
Under --warmup-s they may part: `report` leaves out the warm-up and every
frame with no wall before this runs, so a frame near either can have other
neighbours than `explain` gives it. Kinds of segment
are never added together: a still view and a moving one hitch differently
(UT Ants). It judges nothing.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import NamedTuple

import explain
import ledger
import run_report

DEFAULT_OVER = Decimal("1.5")  # explain.is_slow's limit; a test holds the two alike
NO_MIN_MS = Decimal(0)


class Limits(NamedTuple):
    over: Decimal  # a hitch's wall is more than this many times its neighbours' median
    min_ms: Decimal  # and at least this many ms more than it


class _Kind:
    """One segment kind's tally. Times are integer thousandths of a ms."""

    def __init__(self) -> None:
        self.judged = self.too_few = self.hitches = 0
        self.time = self.hitch_time = 0
        self.worst: explain.Judged | None = None  # the hitch furthest over its median; the first, of equals


def hitches(run: ledger.Run, limits: Limits) -> dict:
    """§ 4.8's `hitches` for one run."""
    segments = {number: ledger.frame_segment(rows) for number, rows in run.frames.items()}
    kinds: dict[str | None, _Kind] = {}
    for number, judged in explain.judged_frames(run, sorted(run.frames), segments):
        kind = kinds.setdefault(run_report.segment_kind(segments[number]), _Kind())
        if judged is None:
            kind.too_few += 1
            continue
        kind.judged += 1
        kind.time += judged.wall
        if _is_hitch(judged, limits):
            kind.hitches += 1
            kind.hitch_time += judged.wall
            if kind.worst is None or _extra(judged) > _extra(kind.worst):
                kind.worst = judged
    return {"over": float(limits.over), "min_ms": float(limits.min_ms),
            "kinds": [_entry(kind, kinds[kind]) for kind in sorted(kinds, key=run_report.kind_order)]}


def _extra(judged: explain.Judged) -> int:
    return judged.wall - judged.median


def _is_hitch(judged: explain.Judged, limits: Limits) -> bool:
    return judged.wall > limits.over * judged.median and _extra(judged) >= limits.min_ms * 1000


def _entry(name: str | None, kind: _Kind) -> dict:
    worst = kind.worst
    return {
        "segment_kind": name, "frames": kind.judged, "too_few_neighbours": kind.too_few, "hitches": kind.hitches,
        "per_1000": _rounded(1000 * kind.hitches, kind.judged, "0.01"),
        "time_pct": _rounded(100 * kind.hitch_time, kind.time, "0.01"),
        "worst": None if worst is None else {
            "frame": worst.frame, "wall_ms": run_report.ms(worst.wall), "median_ms": run_report.ms(worst.median),
            "extra_ms": run_report.ms(_extra(worst)), "times_median": _rounded(worst.wall, worst.median, "0.01")},
    }


def _rounded(part: int, whole: int, places: str) -> float | None:
    """None when nothing was judged, so no share can be given."""
    return float((Decimal(part) / whole).quantize(Decimal(places), ROUND_HALF_UP)) if whole else None
