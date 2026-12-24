"""scripts/check_docs.py, the gate's document checks: cited tests and
links read as a reader of the document would (FLED-0097)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from script_modules import load_script
from test_hooks import clean_env

TESTS = '''
async def test_waits():
    pass


class TestGroup:
    def test_member(self):
        pass
'''


@pytest.fixture
def check_docs(tmp_path, monkeypatch):
    """check_docs with its ROOT at tmp_path, which holds tests/test_x.py."""
    module = load_script("check_docs")
    monkeypatch.setattr(module, "ROOT", tmp_path)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_x.py").write_text(TESTS, encoding="utf-8")
    return module


def _doc(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "doc.md"
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.parametrize("cited", ["test_waits", "TestGroup::test_member", "TestGroup"])
def test_a_defined_test_is_found(check_docs, tmp_path, cited):
    """An async test, a test inside a class and the class itself are
    nodes pytest names."""
    assert check_docs.test_problems(_doc(tmp_path, f"See `tests/test_x.py::{cited}`.\n")) == []


@pytest.mark.parametrize("cited", ["test_gone", "TestGroup::test_gone", "TestOther::test_member", "test_member"])
def test_an_undefined_test_is_named(check_docs, tmp_path, cited):
    """A method the class lacks, or a class the file lacks, is a problem;
    so is a method named without its class, which pytest has no node for."""
    problems = check_docs.test_problems(_doc(tmp_path, f"See `tests/test_x.py::{cited}`.\n"))
    assert problems == [f"doc.md:1: cites tests/test_x.py::{cited}, which that file does not define"]


def test_a_fence_closes_only_on_its_own_marker(check_docs, tmp_path):
    """A ~~~ line inside a ``` block is code, so the block stays open
    until its ``` and the link after it is checked."""
    doc = _doc(tmp_path, "```\n~~~\n```\n[gone](gone.md)\n")
    assert check_docs.link_problems(doc) == ["doc.md:4: link to gone.md: no such file"]


@pytest.mark.parametrize(("text", "line"), [
    ("```\nin\n```python\nin\n```\n[gone](gone.md)\n", 6),  # an info string never closes a fence
    ("````\n```\nin\n````\n[gone](gone.md)\n", 5),  # nor does a shorter run
    ("    ```\n[gone](gone.md)\n", 2),  # four spaces in is indented code, not a fence
])
def test_a_fence_closes_as_github_reads_it(check_docs, tmp_path, text, line):
    """CommonMark's rules: a closing fence is its marker's character, at
    least as long, alone on the line; a fence is indented three spaces at
    most."""
    assert check_docs.link_problems(_doc(tmp_path, text)) == [f"doc.md:{line}: link to gone.md: no such file"]


def test_a_percent_encoded_link_is_decoded(check_docs, tmp_path):
    """GitHub decodes %20 in a link, so `my%20notes.md` names `my notes.md`."""
    (tmp_path / "my notes.md").write_text("# Top\n", encoding="utf-8")
    assert check_docs.link_problems(_doc(tmp_path, "[n](my%20notes.md#top)\n")) == []


@pytest.mark.parametrize(("text", "line"), [
    ("[the long\nname](gone.md)\n", 2),
    ("a `code\nspan` then [b](gone.md) `x`\n", 2),  # the span closes from the line above
    ("```x``` is inline code\n[a](gone.md)\n", 2),  # not a fence
])
def test_a_link_is_read_as_its_paragraph(check_docs, tmp_path, text, line):
    assert check_docs.link_problems(_doc(tmp_path, text)) == [f"doc.md:{line}: link to gone.md: no such file"]


def test_a_stray_backtick_hides_no_link_in_the_next_item(check_docs, tmp_path):
    doc = _doc(tmp_path, "- a ` stray\n- [b](gone.md) and ` another\n")
    assert check_docs.link_problems(doc) == ["doc.md:2: link to gone.md: no such file"]


def test_a_leading_slash_is_the_repositorys_root(check_docs, tmp_path):
    (tmp_path / "README.md").write_text("# Top\n", encoding="utf-8")
    assert check_docs.link_problems(_doc(tmp_path, "[x](/README.md#top)\n")) == []


def test_a_missing_anchor_is_named(check_docs, tmp_path):
    """A repeated heading is linked to as -1, and no heading gives -2 here."""
    (tmp_path / "notes.md").write_text("# Top\n\n# Top\n", encoding="utf-8")
    doc = _doc(tmp_path, "[a](notes.md#top) [b](notes.md#top-1)\n[c](notes.md#top-2)\n")
    assert check_docs.link_problems(doc) == ["doc.md:2: link to notes.md#top-2: no heading with that anchor"]


def test_every_tracked_documents_problems_count(check_docs, tmp_path, capsys):
    """main reads each tracked document, and one broken link in the first
    of them fails the run."""
    (tmp_path / "a.md").write_text("[gone](gone.md)\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("Nothing to link.\n", encoding="utf-8")
    for args in (["init", "-q"], ["add", "a.md", "b.md"]):
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True, env=clean_env())
    assert check_docs.main() == 1
    assert "a.md:1: link to gone.md: no such file" in capsys.readouterr().out


def test_a_stray_backtick_hides_no_link_in_the_next_quoted_paragraph(check_docs, tmp_path):
    for between in (">", "> - an item"):
        doc = _doc(tmp_path, f"> a ` stray\n{between}\n> [b](gone.md) and ` another\n")
        assert check_docs.link_problems(doc) == ["doc.md:3: link to gone.md: no such file"], between
