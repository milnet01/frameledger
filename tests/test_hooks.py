"""The pre-commit hook: a broken link blocks whatever the staged file is
called, a renamed document is checked like any other, the survivor floor
is counted in characters in any locale, and a hook that cannot keep its
list, or whose git fails, fails rather than passing unchecked."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HOOK = Path(__file__).parent.parent / ".githooks" / "pre-commit"

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="the hooks run under a POSIX shell")


def clean_env(**extra):
    """The environment without git's own variables, which a hook calling pytest would pass on."""
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    return {**env, **extra}


def git(where, *args):
    subprocess.run(["git", "-C", str(where), *args], check=True, capture_output=True, env=clean_env())


def repo(path):
    git(path, "init", "-q")
    git(path, "config", "user.name", "test")
    git(path, "config", "user.email", "test@example.invalid")
    return path


def hook(where, **env):
    return subprocess.run(["bash", str(HOOK)], cwd=where, capture_output=True, text=True,
                          env=clean_env(**env))


@pytest.mark.parametrize("name", ["plain.md", "a b.md", "é.md"])
@pytest.mark.parametrize("link", ["gone.md", "gone.md#part"])
def test_a_broken_link_blocks(tmp_path, name, link):
    repo(tmp_path)
    (tmp_path / name).write_text(f"[x]({link})\n", encoding="utf-8")
    git(tmp_path, "add", "--", name)
    done = hook(tmp_path)
    assert done.returncode == 1, done.stderr
    assert "BLOCK link" in done.stderr


def test_a_link_to_an_anchor_in_a_file_that_exists_passes(tmp_path):
    repo(tmp_path)
    (tmp_path / "here.md").write_text("# Part\n", encoding="utf-8")
    (tmp_path / "there.md").write_text("[x](here.md#part)\n", encoding="utf-8")
    git(tmp_path, "add", "here.md", "there.md")
    done = hook(tmp_path)
    assert done.returncode == 0, done.stderr


@pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root writes through a read-only folder")
def test_a_hook_that_cannot_keep_its_list_fails(tmp_path):
    repo(tmp_path)
    (tmp_path / "fine.md").write_text("Nothing to check.\n", encoding="utf-8")
    git(tmp_path, "add", "fine.md")
    git_dir = tmp_path / ".git"
    git_dir.chmod(0o555)  # the list is kept in .git, so it cannot be made
    try:
        done = hook(tmp_path)
    finally:
        git_dir.chmod(0o755)
    assert done.returncode != 0
    assert "pre-commit:" in done.stderr


@pytest.mark.parametrize("locale", ["C", "C.UTF-8"])
@pytest.mark.parametrize(("characters", "blocks"), [(30, False), (45, True)])
def test_the_survivor_floor_is_characters_in_any_locale(tmp_path, locale, characters, blocks):
    repo(tmp_path)
    line = "é" * characters  # two bytes each: 30 characters is 60 bytes, still under the floor
    for name in ("one.md", "two.md"):
        (tmp_path / name).write_text(line + "\n", encoding="utf-8")
    git(tmp_path, "add", "one.md", "two.md")
    git(tmp_path, "commit", "-q", "--no-verify", "-m", "both")
    (tmp_path / "one.md").write_text("", encoding="utf-8")
    git(tmp_path, "add", "one.md")
    done = hook(tmp_path, LC_ALL=locale)
    assert (done.returncode == 1) == blocks, done.stderr
    assert ("BLOCK survivor" in done.stderr) == blocks


def test_a_renamed_document_is_checked(tmp_path):
    repo(tmp_path)
    (tmp_path / "old.md").write_text("".join(f"line {n}\n" for n in range(40)), encoding="utf-8")
    git(tmp_path, "add", "old.md")
    git(tmp_path, "commit", "-q", "--no-verify", "-m", "old")
    git(tmp_path, "mv", "old.md", "new.md")
    with (tmp_path / "new.md").open("a", encoding="utf-8") as new:
        new.write("[x](gone.md)\n")
    git(tmp_path, "add", "new.md")
    done = hook(tmp_path)
    assert done.returncode == 1, done.stderr
    assert "BLOCK link new.md" in done.stderr


def test_what_a_renamed_document_deleted_is_checked(tmp_path):
    """Diffed under its new name alone, a renamed file reads as all added,
    so its old name is what shows the line it lost."""
    repo(tmp_path)
    kept = "".join(f"line {n}\n" for n in range(40))
    rule = "A rule stated twice, in more than forty-five characters."
    (tmp_path / "old.md").write_text(kept + rule + "\n", encoding="utf-8")
    (tmp_path / "other.md").write_text(rule + "\n", encoding="utf-8")
    git(tmp_path, "add", "old.md", "other.md")
    git(tmp_path, "commit", "-q", "--no-verify", "-m", "both")
    git(tmp_path, "mv", "old.md", "new.md")
    (tmp_path / "new.md").write_text(kept, encoding="utf-8")
    git(tmp_path, "add", "new.md")
    done = hook(tmp_path)
    assert done.returncode == 1, done.stderr
    assert "BLOCK survivor new.md -> other.md" in done.stderr


def test_a_deleted_line_found_nowhere_else_passes(tmp_path):
    """git grep exits 1 when it finds nothing, which is not a failure."""
    repo(tmp_path)
    (tmp_path / "one.md").write_text("A line long enough to be checked, and stated only here.\n",
                                     encoding="utf-8")
    git(tmp_path, "add", "one.md")
    git(tmp_path, "commit", "-q", "--no-verify", "-m", "one")
    (tmp_path / "one.md").write_text("", encoding="utf-8")
    git(tmp_path, "add", "one.md")
    done = hook(tmp_path)
    assert done.returncode == 0, done.stderr


def failing_git(where, words):
    """A git that fails, as a real one does (no output, status 128), on a
    call holding `words`, and runs the real git for every other call."""
    real = shutil.which("git")
    folder = where / "bin"
    folder.mkdir()
    fake = folder / "git"
    fake.write_text(f"""#!/usr/bin/env bash
if [[ " $* " == *{words!r}* ]]; then echo "fatal: made to fail" >&2; exit 128; fi
exec {real!r} "$@"
""", encoding="utf-8")
    fake.chmod(0o755)
    return f"{folder}{os.pathsep}{os.environ['PATH']}"


@pytest.mark.parametrize("words", [
    "--name-status",   # the list of staged files
    "-- moved.md",     # a document's own staged diff
    "show :index.md",  # the staged text whose links are read
    "grep --cached",   # the search for other copies of a deleted line
    "ls-files",        # whether a linked file is staged; failing, it blocks anyway
])
def test_a_git_read_that_fails_fails_the_hook(tmp_path, words):
    """Each read's failure prints nothing, which every check reads as
    nothing to block. Without the failure, this commit passes: the line
    moved.md lost went to there.md, and index.md links to a file that exists."""
    work = tmp_path / "work"
    work.mkdir()
    repo(work)
    line = "A line long enough to be checked, which this commit moves."
    (work / "moved.md").write_text(line + "\n", encoding="utf-8")
    git(work, "add", "moved.md")
    git(work, "commit", "-q", "--no-verify", "-m", "one")
    (work / "moved.md").write_text("", encoding="utf-8")
    (work / "there.md").write_text(line + "\n", encoding="utf-8")
    (work / "index.md").write_text("[x](there.md)\n", encoding="utf-8")
    git(work, "add", "moved.md", "there.md", "index.md")
    assert hook(work).returncode == 0
    done = hook(work, PATH=failing_git(tmp_path, words))
    assert done.returncode == 1, done.stderr
    assert "pre-commit: git" in done.stderr
