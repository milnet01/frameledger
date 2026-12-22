"""`explain`: which rows grew on a run's slow frames
(docs/specs/FLED-0001-run-file-format.md § 4.23).

Each frame with a frame/wall is measured against its neighbours: the
frames around it in its segment. A frame whose wall is over 1.5 times
their median is slow, and its rows are set against the neighbours'
medians, so the rows that grew name where the time went. It judges
nothing: the command exits 0 whatever it finds.

Values stay exact integers in thousandths, as ledger.py keeps them; a
median is stats.median, the lower middle of an even count.
"""

from __future__ import annotations

from decimal import Decimal
from typing import NamedTuple

import ledger
import run_report
import stats

DEFAULT_TOP = 10  # --top's default: the slow frames explained
REACH = 30  # neighbours come from up to this many frames before, and as many after
FEWEST_NEIGHBOURS = 10  # with fewer, a frame is not explained
LISTED_MS = 100  # thousandths: an ms row is listed once it grew by 0.100 ms
TEXT_ROWS = 5  # depth-0 rows the text names per frame; --json lists every one
WALL = ("frame", "wall")
CUT = ("event", "cut")
WAITS = ("fence_wait", "present_wait")
SPAN, REMAINDER = run_report.SPAN, run_report.REMAINDER


class FrameRefused(ledger.LedgerError):
    """--frame names a frame that cannot be explained: a bad flag, so
    exit 3 with nothing on standard output, never a result."""


class Judged(NamedTuple):
    frame: int
    wall: int  # thousandths
    median: int  # the neighbours' median wall, thousandths
    neighbours: list[int]  # their frame numbers, in frame order


def explain(run: ledger.Run, top: int | None, frame: int | None) -> dict:
    """{"summary", "warnings", "result"} for one run: with `frame`, that
    frame explained whatever its time; otherwise the `top` slow frames
    furthest over their neighbours' median. Raises LedgerError on a run
    breaking the format, and FrameRefused when `frame` has no wall."""
    run_report.refuse_breaches(run)
    if frame is not None:
        _refuse_frame(run, frame)
    order = sorted(run.frames)
    segments = {number: ledger.frame_segment(rows) for number, rows in run.frames.items()}
    every = [_judged(run, order, place, segments) for place, number in enumerate(order)
             if WALL in run.frames[number]]
    judged = [j for j in every if j is not None]
    slow = sorted((j for j in judged if is_slow(j.wall, j.median)), key=lambda j: (-(j.wall - j.median), j.frame))
    too_few = len(every) - len(judged)
    if frame is None:
        chosen = slow[:top]
    else:
        wanted = _judged(run, order, order.index(frame), segments)
        chosen = [wanted] if wanted is not None else []
    explained = [_explained(run, judged_frame, segments) for judged_frame in chosen]
    result = {"path": run.path, "top": top if frame is None else None, "frame": frame,
              "slow_frames": len(slow), "too_few_neighbours": too_few, "frames": [e for e, _ in explained]}
    summary = _opening(len(slow), len(judged), too_few, top if frame is None else None, len(chosen))
    if frame is not None and not chosen:
        count = len(neighbours(run, order, order.index(frame), segments))
        summary.append(f"Frame {frame} has {run_report.counted(count, 'neighbour')}, fewer than "
                       f"{FEWEST_NEIGHBOURS}, so it is not explained.")
    summary += [line for _, line in explained]
    return {"summary": summary, "warnings": [], "result": result}


def neighbours(run: ledger.Run, order: list[int], place: int, segments: dict[int, str]) -> list[int]:
    """The frames among the REACH before and the REACH after order[place]
    that have a wall, are in its segment and hold no event/cut."""
    segment = segments[order[place]]
    around = order[max(place - REACH, 0):place] + order[place + 1:place + 1 + REACH]
    return [n for n in around
            if WALL in run.frames[n] and CUT not in run.frames[n] and segments[n] == segment]


def _judged(run: ledger.Run, order: list[int], place: int, segments: dict[int, str]) -> Judged | None:
    """order[place] measured against its neighbours, or None when it has
    too few. The frame has a wall."""
    near = neighbours(run, order, place, segments)
    if len(near) < FEWEST_NEIGHBOURS:
        return None
    number = order[place]
    return Judged(number, _wall(run, number), stats.median([_wall(run, n) for n in near]), near)


def is_slow(wall: int, median: int) -> bool:
    """Slow: a wall strictly over 1.5 times the median, in integers."""
    return 2 * wall > 3 * median


def _wall(run: ledger.Run, number: int) -> int:
    return run.frames[number][WALL].thousandths


def _refuse_frame(run: ledger.Run, frame: int) -> None:
    if frame in run.left_out:
        raise FrameRefused(f"--frame {frame} names a generated frame, which is left out; --all-frames "
                           "reads it", run.path)
    if frame not in run.frames:
        raise FrameRefused(f"--frame {frame} names a frame the file does not hold", run.path)
    if WALL not in run.frames[frame]:
        if run.left_out:  # § 4.20's reading drops a wall it cannot know
            raise FrameRefused(f"--frame {frame} names a frame whose wall is unknown as generated frames are "
                               "read: a generated frame after it has no frame/wall, or a frame number is "
                               "missing; --all-frames reads each frame as written", run.path)
        raise FrameRefused(f"--frame {frame} names a frame with no frame/wall row, so it has no time to "
                           "explain", run.path)


def compared(rows: dict) -> dict[tuple[str, str], int]:
    """One frame's values that `explain` compares, in thousandths, by
    (category, name): its cpu and gpu rows at any depth, where it has that
    category's span (INV-5); the remainders (§ 4.4); frame/fence_wait and
    frame/present_wait; and its ext rows."""
    values = {}
    for (category, name), row in rows.items():
        if (category in SPAN and ("frame", SPAN[category]) in rows) or category.startswith("ext.") \
                or (category == "frame" and name in WAITS):
            values[(category, name)] = row.thousandths
    for category, span_name in SPAN.items():
        span = rows.get(("frame", span_name))
        if span is not None:
            depth_0 = sum(row.thousandths for (c, _), row in rows.items() if c == category and row.depth == 0)
            values[(category, REMAINDER[category])] = span.thousandths - depth_0
    return values


class Grown(NamedTuple):
    category: str
    name: str
    depth: int
    parent: str | None  # the parent row's name; it has the same category
    value: int  # thousandths, as all three below
    median: int
    growth: int

    def entry(self) -> dict:
        return {"category": self.category, "name": self.name, "depth": self.depth, "parent": self.parent,
                "value": run_report.ms(self.value), "median": run_report.ms(self.median),
                "growth": run_report.ms(self.growth)}

    def label(self) -> str:
        return f"{self.category}/{self.name} +{run_report.ms(self.growth):.3f}"


def growths(run: ledger.Run, frame: int, near: list[int]) -> list[Grown]:
    """Each compared value of `frame` less its median over `near`, a
    neighbour lacking the row counting 0. A cpu or gpu row's median is
    over the neighbours with that category's span; with none, the row is
    left out. Largest growth first, ties by category and name."""
    rows = run.frames[frame]
    parents = _parents(rows)
    theirs = [(compared(run.frames[n]), run.frames[n]) for n in near]
    grown = []
    for key, value in compared(rows).items():
        category, name = key
        pool = [values for values, their_rows in theirs
                if category not in SPAN or ("frame", SPAN[category]) in their_rows]
        if not pool:
            continue
        median = stats.median([values.get(key, 0) for values in pool])
        row = rows.get(key)  # None for a remainder
        if row is None or category == "frame":  # remainders and waits are at depth 0, with no parent (§ 4.23)
            depth, parent = 0, None
        else:
            depth, parent = row.depth, parents.get(key)
        grown.append(Grown(category, name, depth, parent, value, median, value - median))
    grown.sort(key=lambda g: (-g.growth, g.category, g.name))
    return grown


def _parents(rows: dict) -> dict[tuple[str, str], str]:
    """Each row's parent: the nearest earlier row in the file, of the same
    category, at a depth one less. A depth-0 row, and one with no such
    row before it, has none."""
    parents, latest = {}, {}  # latest: (category, depth) -> the name last seen there
    for row in sorted(rows.values(), key=lambda r: r.line):
        parent = latest.get((row.category, row.depth - 1))
        if row.depth > 0 and parent is not None:
            parents[(row.category, row.name)] = parent
        latest[(row.category, row.depth)] = row.name
    return parents


def listed(grown: Grown) -> bool:
    """An ext row is listed when it grew at all, in its own unit; any other
    once it grew by 0.100 ms."""
    return grown.growth > 0 if grown.category.startswith("ext.") else grown.growth >= LISTED_MS


def of_which(top: Grown, grown: list[Grown]) -> Grown | None:
    """The deepest row under `top` holding more than half its growth:
    from `top`, step each time to the child that grew most, while that
    child grew by more than half of `top`. None when no child did."""
    by_parent: dict[str, list[Grown]] = {}
    for g in grown:  # already largest growth first, ties by name
        if g.category == top.category and g.parent is not None:
            by_parent.setdefault(g.parent, []).append(g)
    current = top
    while by_parent.get(current.name) and 2 * by_parent[current.name][0].growth > top.growth:
        current = by_parent[current.name][0]
    return None if current is top else current


def _explained(run: ledger.Run, judged: Judged, segments: dict[int, str]) -> tuple[dict, str]:
    """One frame's JSON entry and its line of text."""
    grown = growths(run, judged.frame, judged.neighbours)
    rows = [g for g in grown if listed(g) and not g.category.startswith("ext.")]
    ext_rows = [g for g in grown if listed(g) and g.category.startswith("ext.")]
    events = _events(run.frames[judged.frame])
    before = _events(run.frames.get(judged.frame - 1, {}))  # frame F-1 as read; none when it is not there
    segment = segments[judged.frame]
    entry = {"frame": judged.frame, "segment": segment, "wall_ms": run_report.ms(judged.wall),
             "median_ms": run_report.ms(judged.median), "neighbours": len(judged.neighbours),
             "excess_ms": run_report.ms(judged.wall - judged.median),
             "rows": [g.entry() for g in rows], "ext_rows": [g.entry() for g in ext_rows],
             "events": [_event_entry(row) for row in events],
             "events_before": [_event_entry(row) for row in before]}
    line = (f"Frame {judged.frame} in {segment or 'no segment'} took {run_report.ms(judged.wall):.3f} ms, "
            f"against a median of {run_report.ms(judged.median):.3f} ms over "
            f"{run_report.counted(len(judged.neighbours), 'neighbour')}")
    named, shown = [], set()
    for top in [g for g in rows if g.depth == 0][:TEXT_ROWS]:
        deepest = of_which(top, grown)
        named.append(top.label() + (f" (of which {deepest.label()})" if deepest else ""))
        shown |= {(top.category, top.name)} | ({(deepest.category, deepest.name)} if deepest else set())
    if named:
        line += f": {', '.join(named)}"
    else:
        line += f": no depth-0 row compared grew by {run_report.ms(LISTED_MS):.3f} ms or more"
        excess = judged.wall - judged.median
        if excess >= LISTED_MS:
            line += f", so no single row shows where its extra {run_report.ms(excess):.3f} ms went"
    if events:
        line += f"; events: {_events_text(events)}"
    if before:
        line += f"; on the frame before: {_events_text(before)}"
    more = sum((g.category, g.name) not in shown for g in rows + ext_rows)
    if more:
        line += f"; {more} more {'row' if more == 1 else 'rows'} in --json"
    return entry, line + "."


def _events(rows: dict) -> list[ledger.Row]:
    """A frame's event rows, in file order."""
    return sorted((row for row in rows.values() if row.category == "event"), key=lambda r: r.line)


def _event_entry(row: ledger.Row) -> dict:
    return {"name": row.name, "value": run_report.ms(row.thousandths)}


def _events_text(events: list[ledger.Row]) -> str:
    """Each event as its name and count, as written less trailing zeros: tic 2."""
    return ", ".join(f"{row.name} {run_report.num(Decimal(row.thousandths).scaleb(-3))}" for row in events)


def _opening(slow: int, judged: int, too_few: int, top: int | None, shown: int) -> list[str]:
    """The sentences before the frames: how many were slow, how many could
    not be judged, and, without --frame, which follow."""
    if slow:
        sentences = [f"{slow} of {run_report.counted(judged, 'frame')} judged {'was' if slow == 1 else 'were'} "
                     "slow, with a wall over 1.5 times the median of their neighbours: the frames around "
                     "each in its segment."]
    else:
        sentences = [f"No frame was slow: none of the {run_report.counted(judged, 'frame')} judged has a wall "
                     "over 1.5 times the median of its neighbours, the frames around it in its segment."]
    if too_few:
        sentences.append(f"{run_report.counted(too_few, 'frame')} with a wall had fewer than "
                         f"{FEWEST_NEIGHBOURS} neighbours, so {'it was' if too_few == 1 else 'they were'} "
                         "not judged.")
    if top is not None and shown:
        sentences.append("It follows." if shown == 1 else
                         f"The {shown} furthest over their neighbours' median follow, furthest first.")
    return sentences
