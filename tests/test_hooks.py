"""The pre-commit hook: a broken link blocks whatever the staged file is
called, the survivor floor is counted in characters in any locale, and a
hook that cannot keep its list fails rather than passing unchecked."""

from __future__ import annotations

import os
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
