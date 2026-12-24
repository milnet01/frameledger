"""Text and JSON come from one result (docs/specs/FLED-0001-run-file-format.md § 4.8)."""

import json
from pathlib import Path

import pytest

import cli
import compare
import render
import run_report

FIXTURES = Path(__file__).parent / "fixtures"
ALL = sorted(FIXTURES.glob("*.csv"))


COMMANDS = {"check": [], "report": [], "floor": ["--fps", "60"]}


@pytest.mark.parametrize("command", COMMANDS)
@pytest.mark.parametrize("path", ALL, ids=[p.name for p in ALL])
def test_text_matches_json(capsys, command, path):
    """INV-13: the text's opening sentences equal the JSON summary, in order;
    and no line of report's or floor's tables is wider than 100 columns.
    check's breach and warning lines carry the file's path, so may be wider."""
    args = [command, str(path), *COMMANDS[command]]
    code = cli.main([*args, "--json"])
    summary = json.loads(capsys.readouterr().out)["summary"]
    assert cli.main(args) == code
    text = capsys.readouterr().out.splitlines()
    assert summary and text[: len(summary)] == summary
    assert text[len(summary):len(summary) + 1] in ([], [""])
    body = text[len(summary):] if command != "check" else []
    assert all(len(line) <= 100 for line in body), max(body, key=len)


@pytest.mark.parametrize("kind", [None, "view"])
def test_render_kind_name_is_run_reports(kind):
    """render keeps its own copy, as it imports no analyser module."""
    assert render._kind_name(kind) == run_report.kind_name(kind)


def test_frame_names_follow_frame_measures():
    """compare.JUDGED_FRAME_NAMES is FRAME_MEASURES' names in its order, each once."""
    assert compare.JUDGED_FRAME_NAMES == tuple(dict.fromkeys(name for name, _ in compare.FRAME_MEASURES))


# Review findings A48 to A51

def noisy_p99(**more) -> dict:
    """A :p99 measure entry with a long verdict cell."""
    return {"category": "frame", "name": "wall", "statistic": "p99", "suffixed": True, "segment_kind": "view",
            "depth": None, "unit": "ms", "verdict": "too_noisy", "old_frames": [1000], "new_frames": [1000],
            "new_centre": 16.0, "change": 0.5, "change_pct": 3.0, **more}


def lines_of(blocks: list) -> list[str]:
    return render._text_lines(blocks)


def test_the_second_look_table_stays_within_the_width():
    look = {"low": -1.0, "high": 1.0, "runs_needed": 20, "fewest_runs": 5}
    table = render._second_look_table([noisy_p99(second_look=look)], "ms")
    assert max(map(len, lines_of([table]))) <= render.WIDTH


P99_WALL = {"segment_kind": "view", "category": "frame", "name": "wall", "depth": None, "statistic": "p99"}


def test_the_variants_table_with_nothing_judged_still_heads_the_rank_statistic():
    variant = {"rank": None, "name": "a", "verdict": "unjudged", "measure": None}
    lines = lines_of(render._variants_body({"variants": [variant], "rank_measure": P99_WALL}))
    assert any("p99 ms" in line for line in lines), lines


def test_the_variants_table_heads_the_rank_statistic_and_words_too_few():
    variant = {"rank": 1, "name": "v" * 32, "verdict": "inconclusive",
               "measure": noisy_p99(verdict="too_few", old_frames=[412], new_frames=[500])}
    lines = lines_of(render._variants_body({"variants": [variant], "rank_measure": P99_WALL}))
    assert any("p99 ms" in line for line in lines), lines
    assert not any("median ms" in line or "too_few" in line for line in lines), lines
    assert any("too few, 412 frames" in line for line in lines), lines
    assert max(map(len, lines[1:])) <= render.WIDTH


def test_an_empty_static_fact_is_still_listed():
    blocks = render._static_blocks({"summary": {"lights": [], "extra": {}, "p": "3"}})
    assert blocks[0].rows == [["summary.lights", "[]"], ["summary.extra", "{}"], ["summary.p", "3"]]


def test_an_empty_static_summary_is_listed():
    [table] = render._static_blocks({"summary": {}})
    assert table.rows == [["summary", "{}"]]
