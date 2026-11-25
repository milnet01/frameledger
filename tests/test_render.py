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
