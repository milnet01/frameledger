"""scripts/check_docs.py, the gate's document checks: cited tests and
links read as a reader of the document would (FLED-0097)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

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
    spec = importlib.util.spec_from_file_location("check_docs", ROOT / "scripts" / "check_docs.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_x.py").write_text(TESTS, encoding="utf-8")
    return module


def _doc(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "doc.md"
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.parametrize("cited", ["test_waits", "TestGroup::test_member"])
def test_a_defined_test_is_found(check_docs, tmp_path, cited):
    """An async test and a test inside a class are tests pytest runs."""
    assert check_docs.test_problems(_doc(tmp_path, f"See `tests/test_x.py::{cited}`.\n")) == []


@pytest.mark.parametrize("cited", ["test_gone", "TestGroup::test_gone", "TestOther::test_member"])
def test_an_undefined_test_is_named(check_docs, tmp_path, cited):
    """A method the class lacks, or a class the file lacks, is a problem."""
    problems = check_docs.test_problems(_doc(tmp_path, f"See `tests/test_x.py::{cited}`.\n"))
    assert problems == [f"doc.md:1: cites tests/test_x.py::{cited}, which that file does not define"]


def test_a_fence_closes_only_on_its_own_marker(check_docs, tmp_path):
    """A ~~~ line inside a ``` block is code, so the block stays open
    until its ``` and the link after it is checked."""
    doc = _doc(tmp_path, "```\n~~~\n```\n[gone](gone.md)\n")
    assert check_docs.link_problems(doc) == ["doc.md:4: link to gone.md: no such file"]


def test_a_percent_encoded_link_is_decoded(check_docs, tmp_path):
    """GitHub decodes %20 in a link, so `my%20notes.md` names `my notes.md`."""
    (tmp_path / "my notes.md").write_text("# Top\n", encoding="utf-8")
    assert check_docs.link_problems(_doc(tmp_path, "[n](my%20notes.md#top)\n")) == []
