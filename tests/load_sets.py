"""Sets of runs carrying a machine load, for compare's load tests. Used by
test_compare_load and test_machine_state.
"""

from compare_runs import alike, run_text


def sets(old_wall: float, new_wall: float, old_headers=None, new_headers=None) -> tuple[list, list]:
    """Three old and three new runs, interleaved in time; the frame/wall of
    each set as given, every other measure alike. old_headers and
    new_headers give each run's extra header fields, one dict a run."""
    texts = {}
    for side, wall, headers, offset in (("old", old_wall, old_headers, 0), ("new", new_wall, new_headers, 1)):
        texts[side] = [run_text(alike(10.0, wall=wall), run_id=f"{side}{i}",
                                started_utc=f"2026-11-10T12:{offset + 2 * i:02d}:00Z",
                                **((headers or [{}] * 3)[i]))
                       for i in range(3)]
    return texts["old"], texts["new"]
