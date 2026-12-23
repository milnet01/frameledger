"""`report`'s hitches (FLED-0058).

Invariant from docs/specs/FLED-0001-run-file-format.md § 5: INV-189, the
`hitches` rule of § 4.8. Every run is built here.
"""

import json
import re

import pytest

import cli
from test_pacing import run_text, steady


def report(capsys, tmp_path, frames: list, *flags: str) -> tuple[dict, str]:
    """`report --json`'s hitches and `report`'s text for one run."""
    path = tmp_path / "run.csv"
    path.write_text(run_text(frames), encoding="utf-8")
    assert cli.main(["report", str(path), "--json", *flags]) == 0
    result = json.loads(capsys.readouterr().out)["result"]["hitches"]
    assert cli.main(["report", str(path), *flags]) == 0
    return result, capsys.readouterr().out


def spiked(*spikes: tuple[int, float], wall: float = 10.0, count: int = 200) -> list:
    frames = steady(count, wall=wall)
    for at, value in spikes:
        frames[at] = ("view:1", value, False)
    return frames


def test_a_hitch_is_counted_with_the_worst_named(capsys, tmp_path):
    """INV-189: 15 ms is 1.5 times 10 and no hitch; 15.001 is one."""
    result, text = report(capsys, tmp_path, spiked((50, 15.0), (90, 15.001), (150, 30.0)))
    [kind] = result["kinds"]
    assert (result["over"], result["min_ms"]) == (1.5, 0.0)
    assert (kind["segment_kind"], kind["frames"], kind["hitches"], kind["per_1000"]) == ("view", 200, 2, 10.0)
    assert kind["time_pct"] == 2.22  # 45.001 of 2030.001 ms
    assert kind["worst"] == {"frame": 150, "wall_ms": 30.0, "median_ms": 10.0, "extra_ms": 20.0,
                             "times_median": 3.0}
    assert "Hitches, frames over 1.5 times the median of the frames around them:" in text
    assert ["view", "200", "0", "2", "10.00", "2.22%"] in [line.split() for line in text.splitlines()]
    assert "  Worst in view segments: frame 150, 30.000 ms, 20.000 ms more, 3.00 times" in text.splitlines()


def test_the_worst_has_the_most_extra_time(capsys, tmp_path):
    """INV-189: not the most times over; and of equals, the first."""
    frames = [*steady(100, wall=2.0), *steady(100, "view:2", 20.0)]
    frames[50], frames[150], frames[170] = ("view:1", 10.0, False), ("view:2", 40.0, False), ("view:2", 40.0, False)
    result, _ = report(capsys, tmp_path, frames)
    assert (result["kinds"][0]["hitches"], result["kinds"][0]["worst"]["frame"]) == (3, 150)


def test_the_limits_are_set_for_one_call(capsys, tmp_path):
    """INV-189: both must be passed; at least M, so 3 ms more counts at 3."""
    frames = spiked((50, 5.0), (90, 4.999), (150, 3.5), wall=2.0)
    assert report(capsys, tmp_path, frames)[0]["kinds"][0]["hitches"] == 3
    result, text = report(capsys, tmp_path, frames, "--hitch-min-ms", "3")
    assert (result["min_ms"], result["kinds"][0]["hitches"]) == (3.0, 1)
    assert "the median of the frames around them, and 3 ms more:" in text
    result, _ = report(capsys, tmp_path, frames, "--hitch-over", "2.4995")
    assert (result["over"], result["kinds"][0]["hitches"]) == (2.4995, 1)
    _, text = report(capsys, tmp_path, frames, "--hitch-over", "1.0000001", "--hitch-min-ms", "16.66667")
    assert "over 1.0000001 times" in text and "and 16.66667 ms more" in text  # as given, never rounded


def test_kinds_are_never_added_together(capsys, tmp_path):
    """INV-189: each kind has its own count, one with no frame judged too."""
    frames = [*spiked((50, 30.0)), *steady(40, "walk:1", 30.0), *steady(5, "menu:1", 30.0)]
    result, text = report(capsys, tmp_path, frames)
    by_kind = {k["segment_kind"]: k for k in result["kinds"]}
    assert {name: k["hitches"] for name, k in by_kind.items()} == {"view": 1, "walk": 0, "menu": 0}
    assert (by_kind["walk"]["per_1000"], by_kind["walk"]["worst"]) == (0.0, None)
    assert by_kind["menu"] == {"segment_kind": "menu", "frames": 0, "too_few_neighbours": 5, "hitches": 0,
                               "per_1000": None, "time_pct": None, "worst": None}
    assert ["menu", "0", "5", "0", "-", "-"] in [line.split() for line in text.splitlines()]


def test_a_frame_with_too_few_around_it_is_said_apart(capsys, tmp_path):
    """INV-189: a view of 8 frames beside one of 100, the same kind."""
    result, _ = report(capsys, tmp_path, [*steady(100), *steady(8, "view:2")])
    assert (result["kinds"][0]["frames"], result["kinds"][0]["too_few_neighbours"]) == (100, 8)


def test_a_cut_frame_is_no_neighbour(capsys, tmp_path):
    """INV-189: of 11 frames one is cut: it has ten neighbours, and each
    other frame nine."""
    frames = steady(11)
    frames[5] = ("view:1", 16.667, True)
    [kind] = report(capsys, tmp_path, frames)[0]["kinds"]
    assert (kind["frames"], kind["too_few_neighbours"]) == (1, 10)


def test_a_warmup_is_out_of_the_count(capsys, tmp_path):
    """INV-189: --warmup-s takes its frames from the judged ones and from the neighbours."""
    frames = [*steady(100, wall=10.0), *steady(100, wall=20.0)]
    assert report(capsys, tmp_path, frames)[0]["kinds"][0]["hitches"] > 0
    [kind] = report(capsys, tmp_path, frames, "--warmup-s", "1")[0]["kinds"]
    assert (kind["frames"], kind["hitches"]) == (101, 0)  # the frame that ends at 1 s is not before it


def test_report_and_explain_name_the_same_frames(capsys, tmp_path):
    """INV-189: at the default limits, over one run."""
    frames = spiked((20, 15.0), (50, 15.001), (90, 22.0), (91, 40.0), (199, 16.0))
    frames[120] = ("view:1", 30.0, True)  # a cut frame is judged as any other
    result, _ = report(capsys, tmp_path, frames)
    assert cli.main(["explain", str(tmp_path / "run.csv"), "--warmup-s", "0", "--json"]) == 0
    explained = json.loads(capsys.readouterr().out)["result"]
    assert explained["slow_frames"] == result["kinds"][0]["hitches"] == 5
    assert explained["frames"][0]["frame"] == result["kinds"][0]["worst"]["frame"] == 91


@pytest.mark.parametrize("flag, value", [
    ("--hitch-over", "1"), ("--hitch-over", "1.00000000000000000001"), ("--hitch-over", "nan"),
    ("--hitch-min-ms", "-1"),
])
def test_a_limit_that_means_nothing_is_refused(capsys, tmp_path, flag, value):
    """INV-189: exit 3, naming the flag."""
    path = tmp_path / "run.csv"
    path.write_text(run_text(steady(20)), encoding="utf-8")
    assert cli.main(["report", str(path), flag, value]) == 3
    assert re.search(flag, capsys.readouterr().err)
