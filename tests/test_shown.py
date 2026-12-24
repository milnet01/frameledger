"""Shown frames: what reached the screen, beside what the CPU loop took
(FLED-0132).

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-140 to
INV-144, and INV-139 as FLED-0132 amends it. Every run is built here.
"""

import json
from pathlib import Path

import cli
from floor_runs import HEADER

FIXTURES = Path(__file__).parent / "fixtures" / "shown"
BASE = json.loads(HEADER.removeprefix("# frameledger "))
COLUMNS = "run_id,segment,frame,category,name,depth,value"


def header(**fields) -> str:
    """The floor runs' header with `fields` added; a field given None is left out."""
    merged = {**BASE, **fields}
    return "# frameledger " + json.dumps({k: v for k, v in merged.items() if v is not None})


def rows(number: int, segment: str = "view:1", wall: float | None = None, shown: float | None = None,
         not_displayed: float | None = None, cut: bool = False, generated: bool = False) -> list[str]:
    """One frame's rows: a cpu_span always, and each other row given."""
    found = [f"f1,{segment},{number},frame,cpu_span,0,1.000"]
    if wall is not None:
        found.append(f"f1,{segment},{number},frame,wall,0,{wall:.3f}")
    if shown is not None:
        found.append(f"f1,{segment},{number},frame,shown_interval,0,{shown:.3f}")
    if not_displayed is not None:
        found.append(f"f1,{segment},{number},event,not_displayed,0,{not_displayed:.3f}")
    if cut:
        found.append(f"f1,{segment},{number},event,cut,0,1.000")
    if generated:
        found.append(f"f1,{segment},{number},event,generated,0,1.000")
    return found


def run_text(head: str, lines: list[str]) -> str:
    """A finished run of `lines`, its close counting the frames they name."""
    frames = len({line.split(",")[2] for line in lines})
    return "\n".join([head, COLUMNS, *lines, f'# frameledger-close {{"rows_dropped":0,"frames":{frames}}}']) + "\n"


def write(tmp_path: Path, text: str, name: str = "run.csv") -> str:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return str(path)


def run_json(capsys, *argv: str) -> dict:
    code = cli.main([*argv, "--json"])
    out = json.loads(capsys.readouterr().out)
    assert out["exit_code"] == code
    return out


def warnings_of(out: dict, code: str) -> list[dict]:
    """A result's warnings of `code`."""
    return [w for w in out["warnings"] if w["code"] == code]


# INV-140 ------------------------------------------------------------------

def shown_rows_lines() -> list[str]:
    """Frames 0 to 11 of 16.667 ms walls, by INV-140's table. Frame 4's
    interval is written after frame 7's rows, as a late source writes it."""
    lines, late = [], []
    for n in range(12):
        wall = 16.667 if n < 11 else None  # the last frame has no wall
        if n in (1, 2, 3, 7):
            lines += rows(n, wall=wall, shown=16.667)
        elif n == 4:
            lines += rows(n, wall=wall)
            late = rows(n, shown=16.667)[1:]  # the interval alone, without a second cpu_span
        elif n == 6:
            lines += rows(n, wall=wall, not_displayed=1.0)
        elif n == 8:
            lines += rows(n, wall=wall, shown=16.667, not_displayed=1.0)
        elif n == 9:
            lines += rows(n, wall=wall, not_displayed=0.0)
        elif n == 10:
            lines += rows(n, wall=wall, shown=0.0)
        else:  # 0, 5 and 11: neither row
            lines += rows(n, wall=wall)
        if n == 7:
            lines += late
    return lines


def shown_rows_warning(capsys, path: str) -> list[dict]:
    """The shown_rows warnings `check` and `report` give on one file,
    which must agree; `check` passes."""
    checked = run_json(capsys, "check", path)
    assert checked["exit_code"] == 0, checked
    reported = run_json(capsys, "report", path)
    assert reported["exit_code"] == 0
    # check puts "PATH, line N: " before each message; report names no file.
    by_check, by_report = warnings_of(checked, "shown_rows"), warnings_of(reported, "shown_rows")
    assert [(w.get("count"), w["message"].startswith(path)) for w in by_check] == \
        [(w.get("count"), True) for w in by_report]
    assert all(c["message"].endswith(r["message"]) for c, r in zip(by_check, by_report, strict=True))
    return by_report


def test_shown_rows(capsys, tmp_path):
    """INV-140. Under presentmon frames 5, 8, 9 and 10 warn: 0 is the
    first shown frame, 6 was not shown, 11 is in flight and frame 4's late
    row counts. Under none every frame holding either row warns (1 to 4
    and 6 to 10). With shown_clock absent only 8, 9 and 10 do. A file
    whose frame 0 has an interval has no first shown frame."""
    lines = shown_rows_lines()
    named = shown_rows_warning(capsys, write(tmp_path, run_text(header(shown_clock="presentmon"), lines)))
    assert len(named) == 1 and named[0]["count"] == 4, named
    assert named[0]["message"].startswith("frame 5 has neither frame/shown_interval nor event/not_displayed")
    times = run_json(capsys, "report", write(tmp_path, run_text(header(shown_clock="presentmon"), lines)))
    shown_times = [t for t in times["result"]["frame_times"] if t["name"] == "shown_interval"]
    assert shown_times[0]["frames"] == 6  # frames 1 to 4, 7 and 8; frame 10's 0.000 is left out (§ 4.8)

    none = shown_rows_warning(capsys, write(tmp_path, run_text(header(shown_clock="none"), lines)))
    assert len(none) == 1 and none[0]["count"] == 9, none
    assert none[0]["message"].startswith("frame 1 ")

    absent = shown_rows_warning(capsys, write(tmp_path, run_text(header(), lines)))
    assert len(absent) == 1 and absent[0]["count"] == 3, absent
    assert absent[0]["message"].startswith("frame 8 has both")

    first = [line for line in lines if ",0,frame,wall," in line or ",0,frame,cpu_span," in line]
    first.append("f1,view:1,0,frame,shown_interval,0,16.667")
    rest = [line for line in lines if line.split(",")[2] != "0"]
    for clock in ("presentmon", None):  # warned whatever shown_clock says but none
        no_first = shown_rows_warning(capsys, write(tmp_path, run_text(header(shown_clock=clock), first + rest)))
        assert no_first[0]["message"].startswith("frame 0 has the lowest frame/shown_interval"), (clock, no_first)


def test_a_shown_clock_that_is_not_a_string(capsys, tmp_path):
    """§ 4.4: a shown_clock that is not a string warns shown_rows, never a
    breach, and is read as absent, so frame 5 is not warned."""
    path = write(tmp_path, run_text(header(shown_clock=7), shown_rows_lines()))
    warned = shown_rows_warning(capsys, path)
    assert warned[0]["message"].startswith("the header's shown_clock is not a string")
    assert warned[0]["count"] == 4  # the header's, then frames 8, 9 and 10


# INV-141 ------------------------------------------------------------------

def figures_lines(shown: bool = True) -> list[str]:
    """INV-141's run: 1200 view frames of 25 ms walls whose intervals
    alternate 16.667 and 33.333 ms from frame 1; frame 0 the first shown;
    frame 600 not shown, so frame 601's interval holds its time; frame 900
    with neither row. Then 50 move frames with walls alone. Without
    `shown`, no interval and no event/not_displayed."""
    lines = []
    for n in range(1200):
        interval = 16.667 if n % 2 else 33.333
        if n == 0 or n == 900 or not shown:
            lines += rows(n, wall=25.0)
        elif n == 600:
            lines += rows(n, wall=25.0, not_displayed=1.0)
        elif n == 601:
            lines += rows(n, wall=25.0, shown=50.0)
        else:
            lines += rows(n, wall=25.0, shown=interval)
    for n in range(1200, 1250):
        lines += rows(n, segment="move:1-2", wall=25.0 if n < 1249 else None)
    return lines


def by_kind(entries: list[dict]) -> dict:
    return {entry["segment_kind"]: entry for entry in entries}


def test_shown_figures(capsys, tmp_path):
    """INV-141: shown_pacing and shown_lows are over intervals, never
    walls; frame 601 pairs with 599 across the not-shown frame, and 901
    pairs with nothing, since frame 900 holds neither row. move has no
    shown entry, and its text says "no shown data"."""
    path = write(tmp_path, run_text(header(refresh_hz=60), figures_lines()))
    out = run_json(capsys, "report", path)
    result = out["result"]
    assert by_kind(result["pacing"])["view"]["median_ms"] == 0.0  # walls never change
    pacing = by_kind(result["shown_pacing"])
    assert list(pacing) == ["view"]
    # 1197 intervals; frame 1 has no earlier one, and frame 901 no pair.
    assert pacing["view"] == {"segment_kind": "view", "median_ms": 16.666, "p99_ms": 16.666, "pairs": 1195}
    lows = by_kind(result["shown_lows"])
    assert list(lows) == ["view"]
    assert lows["view"] == {
        "segment_kind": "view", "frames": 1197,
        "p99_fps": 30.0, "p99_ms": 33.333,
        "p999_fps": 30.0, "p999_ms": 33.333,
        "slowest_1pct_mean_fps": 28.8, "slowest_1pct_mean_ms": 34.722, "slowest_1pct_frames": 12,
        "slowest_0_1pct_mean_fps": 24.0, "slowest_0_1pct_mean_ms": 41.667, "slowest_0_1pct_frames": 2,
    }
    assert by_kind(result["lows"])["view"]["p99_ms"] == 25.0
    assert not warnings_of(out, "shown_wall_mismatch")
    assert not warnings_of(out, "shown_rows")  # shown_clock is absent

    assert cli.main(["report", path]) == 0
    text = capsys.readouterr().out.splitlines()
    change = next(line for line in text if line.strip().startswith("shown_interval change (pairs)"))
    assert change.split()[-3:] == ["16.666", "16.666", "1195"]
    view_lows = text.index("Lows in view segments:")
    assert text.index("Shown lows in view segments:") > view_lows
    assert "No shown data in move segments." in text
    assert not any(line.startswith("Shown lows in move") for line in text)


def test_shown_pacing_is_not_across_a_cut(capsys, tmp_path):
    """§ 4.8: a 500 ms interval on a cut frame forms no pair with the frame
    on either side of it."""
    lines = []
    for n in range(101):
        cut = n == 50
        lines += rows(n, wall=25.0 if n < 100 else None, shown=(500.0 if cut else 16.667) if n else None, cut=cut)
    out = run_json(capsys, "report", write(tmp_path, run_text(header(), lines)))
    pacing = by_kind(out["result"]["shown_pacing"])["view"]
    # 100 intervals give 99 neighbouring pairs, two of them holding the cut frame.
    assert (pacing["p99_ms"], pacing["pairs"]) == (0.0, 97)


def test_no_shown_data(capsys, tmp_path):
    """INV-141: test_shown_figures' file without shown_clock, refresh_hz,
    any interval or any event/not_displayed reports as the analyser before
    FLED-0132 reported it, byte for byte. The stored text was written by
    932a928's analyser; refresh_hz goes too, since that analyser warns
    unknown_field on it."""
    path = write(tmp_path, run_text(header(), figures_lines(shown=False)))
    assert cli.main(["report", path]) == 0
    expected = (FIXTURES / "no-shown-data-report.txt").read_text(encoding="utf-8")
    text = capsys.readouterr().out
    # The hitches came later (FLED-0058): their paragraph aside.
    assert "\n\n".join(part for part in text.split("\n\n") if not part.startswith("Hitches,")) == expected
    # shown_clock none names no source, so the text says nothing of shown data either.
    sourceless = write(tmp_path, run_text(header(shown_clock="none"), figures_lines(shown=False)), "none.csv")
    assert cli.main(["report", sourceless]) == 0
    assert "No shown data" not in capsys.readouterr().out


# INV-139, as amended -------------------------------------------------------

def test_shown_too_few_for_low(capsys, tmp_path):
    """INV-139 as FLED-0132 amends it: 1200 walls hold no warning of their
    own, and 999 intervals give one, naming shown_lows."""
    lines = []
    for n in range(1200):
        lines += rows(n, wall=10.0 if n < 1199 else None, shown=10.0 if 1 <= n <= 999 else None)
    out = run_json(capsys, "report", write(tmp_path, run_text(header(), lines)))
    warned = warnings_of(out, "too_few_for_low")
    assert len(warned) == 1, warned
    assert "shown_lows" in warned[0]["message"] and "999 frames" in warned[0]["message"]


# INV-142 ------------------------------------------------------------------

def mismatch_lines(changes: dict | None = None, walls: dict | None = None, missing: int | None = None,
                   no_wall: int | None = None, first_interval: bool = False) -> list[str]:
    """200 frames of 10 ms walls and intervals, frame 0 the first shown.
    `changes` and `walls` set a frame's interval or wall; `missing` leaves a
    frame out; `no_wall` takes a frame's wall away; `first_interval` gives
    frame 0 an interval."""
    changes, walls = changes or {}, walls or {}
    lines = []
    for n in range(200):
        if n == missing:
            continue
        wall = None if n in (199, no_wall) else walls.get(n, 10.0)
        shown = changes.get(n, 10.0) if n or first_interval else None
        lines += rows(n, wall=wall, shown=shown)
    return lines


def mismatched(capsys, tmp_path, lines: list[str], *argv: str) -> bool:
    out = run_json(capsys, *argv, write(tmp_path, run_text(header(refresh_hz=100), lines)))
    return bool(warnings_of(out, "shown_wall_mismatch"))


def test_shown_wall_mismatch(capsys, tmp_path):
    """INV-142: the sums may differ by 6 times the walls' median, 60 ms,
    and not by more, either way; a wall outside the shown sum's frames
    counts; a missing wall, a missing frame or no first shown frame stops
    the judging; plain floor never gives it."""
    over = {150: 70.001}
    under = {**{n: 1.0 for n in range(150, 156)}, 156: 3.999}  # 6 * 9 + 6.001 = 60.001 under
    cases = [
        ({"changes": {150: 70.0}}, False),
        ({"changes": over}, True),
        ({"changes": under}, True),
        ({"walls": {0: 70.001}}, True),
        ({"changes": over, "no_wall": 50}, False),
        ({"changes": over, "missing": 50}, False),
        ({"changes": over, "first_interval": True}, False),
    ]
    for edits, warns in cases:
        assert mismatched(capsys, tmp_path, mismatch_lines(**edits), "report") is warns, edits
    warned = mismatch_lines(changes=over)
    assert mismatched(capsys, tmp_path, warned, "floor", "--fps", "60", "--measure", "frame/shown_interval")
    for argv in (("report",), ("floor", "--fps", "60", "--measure", "frame/shown_interval")):
        codes = {run_json(capsys, *argv, write(tmp_path, run_text(header(refresh_hz=100), lines)))["exit_code"]
                 for lines in (warned, mismatch_lines())}
        assert len(codes) == 1, argv  # the warning changes no exit code
    assert not mismatched(capsys, tmp_path, warned, "floor", "--fps", "60")


# INV-143 ------------------------------------------------------------------

def compare_run(interval: float, clock: str | None = "present_wait") -> str:
    lines = []
    for n in range(200):
        lines += rows(n, wall=10.0 if n < 199 else None, shown=interval if n else None)
    return run_text(header(shown_clock=clock), lines)


def test_compare_shown(capsys, tmp_path):
    """INV-143: frame/shown_interval is judged only when named; named, a
    run on another shown_clock, or with none, refuses the compare unless
    overridden; bisect refuses the measure."""
    old = [write(tmp_path, compare_run(10.0), f"old-{i}.csv") for i in range(3)]
    new = [write(tmp_path, compare_run(12.0), f"new-{i}.csv") for i in range(3)]
    measure = ["--measure", "frame/shown_interval"]

    def code(*argv: str) -> int:
        return run_json(capsys, "compare", *argv)["exit_code"]

    assert code("--old", *old, "--new", *new) == 0
    assert code("--old", *old, "--new", *new, *measure) == 1
    glx = [*new[:2], write(tmp_path, compare_run(12.0, "glx_oml"), "new-glx.csv")]
    refused = run_json(capsys, "compare", "--old", *old, "--new", *glx, *measure)
    assert refused["exit_code"] == 3, refused["summary"]
    assert any(s.startswith("The runs cannot be compared: shown_clock differs") for s in refused["summary"])
    assert code("--old", *old, "--new", *glx, *measure, "--override", "shown_clock=one API swapped") == 1
    assert code("--old", *old, "--new", *glx) == 0
    unnamed = [*new[:2], write(tmp_path, compare_run(12.0, None), "new-absent.csv")]
    assert code("--old", *old, "--new", *unnamed, *measure) == 3
    assert code("--by-scene", "--old", *old, "--new", *new, *measure) == 1
    empty = [*new[:2], write(tmp_path, compare_run(12.0, ""), "new-empty.csv")]
    assert code("--old", *old, "--new", *empty, *measure) == 3  # "" is a word, not absence
    seven = run_json(capsys, "compare", "--old", *old, "--new", *new[:2],
                     write(tmp_path, compare_run(12.0, 7), "new-seven.csv"), *measure)
    assert seven["exit_code"] == 3
    assert any('absent in new-3' in s or 'null in new-3' in s for s in seven["summary"]), seven["summary"]
    bisected = cli.main(["bisect", "--measure", "frame/shown_interval", "--kind", "view",
                         "--good", *old, "--bad", *new, "--tested", *new, "--json"])
    capsys.readouterr()
    assert bisected == 128


# INV-144 ------------------------------------------------------------------

def floor_out(capsys, tmp_path, lines: list[str], *flags: str, **fields) -> dict:
    head = header(**{"refresh_hz": 60, "shown_clock": "present_wait", **fields})
    return run_json(capsys, "floor", write(tmp_path, run_text(head, lines)), *flags)


SHOWN = ("--measure", "frame/shown_interval")


def paced_lines() -> list[str]:
    """600 frames of 25 ms walls whose intervals alternate 16.667 and
    33.333 ms: one refresh, then two, at 60 Hz."""
    lines = []
    for n in range(600):
        lines += rows(n, wall=25.0 if n < 599 else None, shown=(16.667 if n % 2 else 33.333) if n else None)
    return lines


def jittered_lines(edits: dict | None = None) -> list[str]:
    """600 frames of 16.667 ms walls whose intervals alternate 16.167 and
    17.167 ms, each one refresh with a source's wake jitter. `edits`
    maps a frame to the keyword arguments of its rows."""
    lines = []
    for n in range(600):
        kwargs = {"wall": 16.667 if n < 599 else None,
                  "shown": (16.167 if n % 2 else 17.167) if n else None}
        kwargs.update((edits or {}).get(n, {}))
        lines += rows(n, **kwargs)
    return lines


def test_floor_shown(capsys, tmp_path):
    """INV-144: floor judges what reached the screen under the flag."""
    paced = paced_lines()
    assert floor_out(capsys, tmp_path, paced, "--fps", "40")["exit_code"] == 0
    failed = floor_out(capsys, tmp_path, paced, "--fps", "40", *SHOWN)
    assert failed["exit_code"] == 1
    assert failed["result"]["measure"] == "frame/shown_interval"
    slow = {f["frame"] for f in failed["result"]["slow_frames"]}
    # Every two-refresh frame ending after the 2 s warm-up: each pair of frames takes 50 ms.
    assert slow == set(range(80, 600, 2)), sorted(slow)[:5]
    plain = floor_out(capsys, tmp_path, paced, "--fps", "40")
    assert plain["result"]["measure"] == "frame/wall"

    assert floor_out(capsys, tmp_path, jittered_lines(), "--fps", "60", *SHOWN)["exit_code"] == 0
    # An interval under half a refresh is still one refresh: 16.667 and 33.333 ms, a mean of 25,
    # which misses 60 fps, though no one frame misses the 40 ms budget.
    short = jittered_lines({n: {"shown": 5.0 if n % 2 else 28.333} for n in range(1, 600)})
    assert floor_out(capsys, tmp_path, short, "--fps", "60", "--budget-ms", "40", *SHOWN)["exit_code"] == 1

    stalled = jittered_lines({300: {"wall": 500.0, "shown": None, "not_displayed": 1.0, "cut": True},
                                301: {"shown": 516.667}})
    out = floor_out(capsys, tmp_path, stalled, "--fps", "60", *SHOWN)
    assert out["exit_code"] == 1, out["summary"]
    slow = [f["frame"] for f in out["result"]["slow_frames"]]
    assert 301 in slow and 300 not in slow
    # Frames 1 to 299 of one refresh each, 16.667 ms, then frame 301 of 31,
    # 31000/60 ms rounded once: 516.667 ms.
    assert any(w["start_s"] == (299 * 16667 + 516667) / 1_000_000 for w in out["result"]["windows"])

    absent = [line for line in jittered_lines() if line.split(",")[2] != "200"]
    gone = floor_out(capsys, tmp_path, absent, "--fps", "60", *SHOWN)
    assert gone["exit_code"] == 2 and any("200" in s for s in gone["summary"]), gone["summary"]
    hole = floor_out(capsys, tmp_path, jittered_lines({200: {"shown": None}}), "--fps", "60", *SHOWN)
    assert hole["exit_code"] == 2, hole["summary"]
    # The stop says frame 200 once, so its shown_rows sentence is not said again.
    assert sum("frame 200 has neither" in s.lower() for s in hole["summary"]) == 1, hole["summary"]
    # Under the shown measure a missing wall stops nothing, so its warning is said.
    walls = floor_out(capsys, tmp_path, jittered_lines({50: {"wall": None}}), "--fps", "60", *SHOWN)
    assert walls["exit_code"] == 0 and any("frame 50 has no frame/wall" in s for s in walls["summary"])
    no_data = floor_out(capsys, tmp_path, jittered_lines({n: {"shown": None} for n in range(600)}),
                        "--fps", "60", *SHOWN)
    assert no_data["exit_code"] == 2 and any("no shown data" in s for s in no_data["summary"]), no_data["summary"]
    no_rate = floor_out(capsys, tmp_path, jittered_lines(), "--fps", "60", *SHOWN, refresh_hz=None,
                        build_type="Debug")
    assert no_rate["exit_code"] == 2 and any("refresh_hz" in s for s in no_rate["summary"]), no_rate["summary"]
    assert [w for w in no_rate["warnings"] if w["code"] == "debug_build"]  # § 4.9's warnings still given
    no_first = floor_out(capsys, tmp_path, jittered_lines({0: {"shown": 16.667}}), "--fps", "60", *SHOWN)
    assert no_first["exit_code"] == 2, no_first["summary"]
    for interval in (0.0, -5.0):
        none = floor_out(capsys, tmp_path, jittered_lines({200: {"shown": interval}}), "--fps", "60", *SHOWN)
        assert none["exit_code"] == 2, (interval, none["summary"])
    in_flight = floor_out(capsys, tmp_path, jittered_lines({n: {"shown": None} for n in range(590, 600)}),
                          "--fps", "60", *SHOWN)
    assert in_flight["exit_code"] == 0, in_flight["summary"]
    # Wake jitter at a refresh rate past 2 000 000 Hz: judged, never an analyser fault.
    fast = floor_out(capsys, tmp_path, jittered_lines(), "--fps", "60", *SHOWN, refresh_hz=3_000_000)
    assert fast["exit_code"] == 1, fast["summary"]
    # Inconclusive for want of refresh_hz, no frame is judged, so no cut is said to sit inside a stretch.
    cut = floor_out(capsys, tmp_path, jittered_lines({300: {"cut": True}}), "--fps", "60", *SHOWN, refresh_hz=None)
    assert not [w for w in cut["warnings"] if w["code"] == "cut_in_stretch"], cut["warnings"]
    # A stop at frame 200 leaves frame 100's own shown_rows sentence said.
    both = floor_out(capsys, tmp_path, jittered_lines({200: {"shown": None}, 100: {"not_displayed": 1.0}}),
                     "--fps", "60", *SHOWN)
    assert any("frame 100 " in s.lower() for s in both["summary"]), both["summary"]
    assert cli.main(["floor", write(tmp_path, run_text(header(), paced)), "--fps", "60",
                     "--measure", "frame/fence_wait", "--json"]) == 3
    capsys.readouterr()


# INV-145 ------------------------------------------------------------------

def generated_lines(edits: dict | None = None) -> list[str]:
    """600 frames of 16.667 ms walls and intervals, the even ones generated:
    frame 0, generated, is the first shown frame. `edits` maps a frame to
    the keyword arguments of its rows."""
    lines = []
    for n in range(600):
        kwargs = {"wall": 16.667 if n < 599 else None, "shown": 16.667 if n else None, "generated": n % 2 == 0}
        kwargs.update((edits or {}).get(n, {}))
        lines += rows(n, **kwargs)
    return lines


def test_generated_shown(capsys, tmp_path):
    """INV-145: an application frame's interval holds the generated frames'
    before it; a generated first shown frame starts the timeline; a
    generated frame never shown adds nothing; an application frame never
    shown passes its generated frames' time on; a generated frame with
    neither row leaves the next application frame none."""
    plain = floor_out(capsys, tmp_path, generated_lines(), "--fps", "30", *SHOWN)
    assert plain["exit_code"] == 0, plain["summary"]  # each application interval 33.334: two refreshes
    report = run_json(capsys, "report", write(tmp_path, run_text(header(refresh_hz=60), generated_lines())))
    shown = [t for t in report["result"]["frame_times"] if t["name"] == "shown_interval"]
    assert shown[0]["median_ms"] == 33.334 and shown[0]["frames"] == 300, shown
    assert not warnings_of(report, "shown_wall_mismatch")

    dropped = floor_out(capsys, tmp_path, generated_lines({10: {"shown": None, "not_displayed": 1.0}}),
                        "--fps", "30", *SHOWN)
    assert dropped["exit_code"] == 0, dropped["summary"]  # frame 11 keeps its own 16.667

    unshown = floor_out(capsys, tmp_path, generated_lines({401: {"shown": None, "not_displayed": 1.0}}),
                        "--fps", "30", *SHOWN)
    assert unshown["exit_code"] == 1, unshown["summary"]
    # Frame 403 holds generated frames 400 and 402 and its own: three refreshes.
    assert [(f["frame"], f["wall_ms"]) for f in unshown["result"]["slow_frames"]] == [(403, 50.0)]

    unknown = floor_out(capsys, tmp_path, generated_lines({30: {"shown": None}}), "--fps", "30", *SHOWN)
    assert unknown["exit_code"] == 2, unknown["summary"]
    assert any("frame 31 " in s.lower() and "event/generated" in s for s in unknown["summary"]), unknown["summary"]

    # The first shown frame, generated with neither row, after an application frame never shown.
    late_first = floor_out(capsys, tmp_path, generated_lines({0: {"generated": False, "not_displayed": 1.0},
                                                              1: {"generated": True, "shown": None}}),
                           "--fps", "30", *SHOWN)
    assert late_first["exit_code"] == 0, late_first["summary"]
    # Generated frames 1 and 2 before the first application frame, 3: their intervals, each
    # rounded (36.0 ms to two refreshes), start the timeline 50.001 ms late, and 240 frames
    # end after the warm-up. Not added, 239 do; added unrounded, 241.
    leading = floor_out(capsys, tmp_path, generated_lines({1: {"generated": True, "shown": 36.0}}),
                        "--fps", "30", *SHOWN)
    assert leading["exit_code"] == 0, leading["summary"]
    assert any("none of the 240 after the warm-up" in s for s in leading["summary"]), leading["summary"]
    gap = floor_out(capsys, tmp_path, generated_lines({1: {"generated": True, "shown": None}}),
                    "--fps", "30", *SHOWN)
    assert gap["exit_code"] == 2, gap["summary"]  # a leading generated frame with neither row
    # A generated frame holding both rows was never shown: frame 401 keeps its own 16.667.
    both = floor_out(capsys, tmp_path, generated_lines({400: {"shown": 50.0, "not_displayed": 1.0}}),
                     "--fps", "30", *SHOWN)
    assert both["exit_code"] == 0, both["summary"]
    # Frame 598 is missing between the last application frame and the last frame shown.
    late = generated_lines({599: {"generated": True}})
    assert floor_out(capsys, tmp_path, late, "--fps", "30", *SHOWN)["exit_code"] == 0
    holed = floor_out(capsys, tmp_path, [line for line in late if ",598," not in line], "--fps", "30", *SHOWN)
    assert holed["exit_code"] == 2, holed["summary"]
    assert any(s.startswith("Frame 598 is missing") for s in holed["summary"]), holed["summary"]
    # Every application frame unshown: the written frames still hold shown data.
    unshown_all = floor_out(capsys, tmp_path,
                            generated_lines({n: {"shown": None, "not_displayed": 1.0} for n in range(1, 600, 2)}),
                            "--fps", "30", *SHOWN)
    assert not any("no shown data" in s for s in unshown_all["summary"]), unshown_all["summary"]


# The whole-codebase review of 2026-12-23 ------------------------------------

def test_a_stop_among_the_last_shown_frames_is_seen(capsys, tmp_path):
    """From frame 400 on, the generated frames have neither shown row, so no
    application frame's interval is known. The frames after are not in
    flight: the file holds their intervals. Read as in flight, the run
    passed though 100 frames were each held for half a second."""
    lines = rows(0, wall=8.333)
    for n in range(1, 602):
        generated = n % 2 == 1
        shown = 8.333 if n <= 400 else None if generated else 500.0
        lines += rows(n, wall=8.333 if n < 601 else None, shown=shown, generated=generated)
    path = write(tmp_path, run_text(header(refresh_hz=120), lines))
    out = run_json(capsys, "floor", path, "--fps", "60", "--measure", "frame/shown_interval")
    assert (out["verdict"], out["exit_code"]) == ("inconclusive", 2)
    assert "Frame 402 has no frame/shown_interval once" in " ".join(out["summary"])


def test_a_first_generated_frame_with_neither_row(capsys, tmp_path):
    """Two frames with neither shown row, then an application frame whose
    interval that makes unknown: a stop, never a traceback."""
    lines = rows(0, wall=16.667) + rows(1, wall=16.667, generated=True)
    lines += rows(2, wall=16.667, shown=16.667) + rows(3)
    path = write(tmp_path, run_text(header(refresh_hz=60), lines))
    out = run_json(capsys, "floor", path, "--fps", "60", "--measure", "frame/shown_interval")
    assert out["verdict"] == "inconclusive"
    assert "Frame 2 has no frame/shown_interval once" in " ".join(out["summary"])


def test_a_generated_interval_of_zero_stops_the_floor(capsys, tmp_path):
    """No time a screen took is no time to add, so the application frame
    after it has no known interval; --all-frames stops at it too."""
    lines = rows(0, wall=16.667)
    for n in range(1, 402):
        lines += rows(n, wall=16.667 if n < 401 else None, shown=0.0 if n == 301 else 16.667, generated=n % 2 == 1)
    path = write(tmp_path, run_text(header(refresh_hz=60), lines))
    flags = ("floor", path, "--fps", "30", "--measure", "frame/shown_interval")
    out = run_json(capsys, *flags)
    assert out["verdict"] == "inconclusive"
    assert any(s.startswith("Frame 302 has no frame/shown_interval once") for s in out["summary"])
    assert run_json(capsys, *flags, "--all-frames")["verdict"] == "inconclusive"


def test_a_refresh_rate_too_low_to_count_in(capsys, tmp_path):
    lines = rows(0, wall=16.667) + rows(1, wall=16.667, shown=16.667) + rows(2)
    path = write(tmp_path, run_text(header(refresh_hz=1e-310), lines))
    out = run_json(capsys, "floor", path, "--fps", "60", "--measure", "frame/shown_interval")
    assert out["verdict"] == "inconclusive" and "refresh_hz is so low" in out["summary"][-1]
