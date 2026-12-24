"""The pre-commit hook: a broken link in what is staged blocks whatever
the file is called, a renamed document is checked like any other, the
survivor floor is counted in characters in any locale, the user's git
settings change nothing, and a hook that cannot keep its list, or whose
git fails, fails rather than passing unchecked."""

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
    """The environment without git's own variables, which a hook calling
    pytest would pass on, and without the user's git settings, so a test
    sets the ones it means to."""
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    return {**env, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", **extra}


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
    assert "pre-commit: no temporary file" in done.stderr


@pytest.mark.parametrize("locale", ["C", "C.UTF-8"])
@pytest.mark.parametrize(("characters", "blocks"), [(44, False), (45, True)])
def test_the_survivor_floor_is_characters_in_any_locale(tmp_path, locale, characters, blocks):
    repo(tmp_path)
    line = "é" * characters  # two bytes each: 44 characters is 88 bytes, over it in bytes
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
    call holding `words` — its arguments in the order the hook writes
    them — and runs the real git for every other call."""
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
    "ls-files",        # failing, the link reads as missing and blocks anyway: this case
                       # pins only that the failure is said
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


def commit(where, files, message="before"):
    for name, text in files.items():
        path = where / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    git(where, "add", "--", *files)
    git(where, "commit", "-q", "--no-verify", "-m", message)


def stage(where, files):
    for name, text in files.items():
        path = where / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    git(where, "add", "--", *files)


RULE = "A rule stated twice, in more than forty-five characters."
FILLER = "".join(f"line {n}\n" for n in range(40))


def test_a_line_moved_into_a_large_file_passes(tmp_path):
    """The copy found is checked to the end of what git prints: a reader
    that stops at the first match leaves git writing into a closed pipe."""
    repo(tmp_path)
    commit(tmp_path, {"moved.md": RULE + "\n"})
    stage(tmp_path, {"moved.md": "", "there.md": RULE + "\n" + "filler\n" * 300_000})
    done = hook(tmp_path)
    assert done.returncode == 0, done.stderr


def test_a_link_to_a_large_folder_passes(tmp_path):
    repo(tmp_path)
    folder = tmp_path / "many"
    folder.mkdir()
    for n in range(10_000):
        (folder / f"a-file-with-a-long-name-{n:05}.txt").touch()
    git(tmp_path, "add", "many")
    git(tmp_path, "commit", "-q", "--no-verify", "-m", "many")
    stage(tmp_path, {"index.md": "[x](many)\n"})
    done = hook(tmp_path)
    assert done.returncode == 0, done.stderr


@pytest.mark.parametrize("setting", [
    ("color.ui", "always"),
    ("diff.external", "true"),
    ("diff.blank.textconv", "true"),  # with *.md given that diff driver below
])
def test_the_users_git_settings_do_not_hide_a_survivor(tmp_path, setting):
    repo(tmp_path)
    commit(tmp_path, {"one.md": RULE + "\n", "two.md": RULE + "\n"})
    stage(tmp_path, {"one.md": ""})
    (tmp_path / ".gitattributes").write_text("*.md diff=blank\n", encoding="utf-8")
    git(tmp_path, "config", *setting)
    done = hook(tmp_path)
    assert done.returncode == 1, done.stderr
    assert "BLOCK survivor one.md -> two.md" in done.stderr


def test_a_copy_in_a_file_renamed_by_the_same_commit_still_blocks(tmp_path):
    """Diffed under its new name alone, the renamed file reads as all
    added, and the surviving copy would pass as the place the line went."""
    repo(tmp_path)
    commit(tmp_path, {"one.md": RULE + "\n", "other.md": FILLER + RULE + "\n"})
    git(tmp_path, "mv", "other.md", "renamed.md")
    stage(tmp_path, {"one.md": ""})
    done = hook(tmp_path)
    assert done.returncode == 1, done.stderr
    assert "BLOCK survivor one.md -> renamed.md" in done.stderr


def test_a_copy_left_behind_blocks_though_another_moved(tmp_path):
    """The move is asked of each copy: the copy in there.md is where the
    line went, and the one in other.md is still a survivor."""
    repo(tmp_path)
    commit(tmp_path, {"one.md": RULE + "\n", "other.md": RULE + "\n"})
    stage(tmp_path, {"one.md": "", "there.md": RULE + "\n"})
    done = hook(tmp_path)
    assert done.returncode == 1, done.stderr
    assert "BLOCK survivor one.md -> other.md" in done.stderr
    assert "-> there.md" not in done.stderr


@pytest.mark.parametrize("line", ["- " + RULE, "-- " + RULE])
def test_a_deleted_line_is_seen_whatever_it_begins_with(tmp_path, line):
    """A bullet, and a line that reads, deleted, like git's `---` header."""
    repo(tmp_path)
    commit(tmp_path, {"one.md": line + "\n", "two.md": line + "\n"})
    stage(tmp_path, {"one.md": ""})
    done = hook(tmp_path)
    assert done.returncode == 1, done.stderr
    assert "BLOCK survivor one.md -> two.md" in done.stderr


def test_a_line_that_reads_like_a_header_when_added_still_moves(tmp_path):
    repo(tmp_path)
    commit(tmp_path, {"one.md": "++ " + RULE + "\n", "other.md": "Other.\n"})
    stage(tmp_path, {"one.md": "", "other.md": "Other.\n++ " + RULE + "\n"})
    done = hook(tmp_path)
    assert done.returncode == 0, done.stderr


def test_a_deleted_line_still_in_its_own_file_passes(tmp_path):
    repo(tmp_path)
    commit(tmp_path, {"one.md": RULE + "\n" + FILLER + RULE + "\n"})
    stage(tmp_path, {"one.md": FILLER + RULE + "\n"})
    done = hook(tmp_path)
    assert done.returncode == 0, done.stderr


@pytest.mark.parametrize(("staged", "on_disk", "blocks"), [
    ("[x](gone.md)\n", "[x](there.md)\n", True),
    ("[x](there.md)\n", "[x](gone.md)\n", False),
])
def test_what_is_staged_is_checked_not_the_working_tree(tmp_path, staged, on_disk, blocks):
    repo(tmp_path)
    commit(tmp_path, {"there.md": "Here.\n"})
    stage(tmp_path, {"index.md": staged})
    (tmp_path / "index.md").write_text(on_disk, encoding="utf-8")
    done = hook(tmp_path)
    assert (done.returncode == 1) == blocks, done.stderr


def test_a_file_on_disk_but_not_staged_is_a_broken_link(tmp_path):
    repo(tmp_path)
    (tmp_path / "there.md").write_text("Not added.\n", encoding="utf-8")
    stage(tmp_path, {"index.md": "[x](there.md)\n"})
    done = hook(tmp_path)
    assert done.returncode == 1, done.stderr


@pytest.mark.parametrize(("link", "blocks"), [
    ("../there.md", False),
    ("/there.md", False),
    ("there.md", True),     # relative to sub/, where there is none
    ("/sub/there.md", True),
])
def test_a_link_is_relative_to_its_file_or_to_the_root(tmp_path, link, blocks):
    repo(tmp_path)
    commit(tmp_path, {"there.md": "Here.\n"})
    stage(tmp_path, {"sub/index.md": f"[x]({link})\n"})
    done = hook(tmp_path)
    assert (done.returncode == 1) == blocks, done.stderr


@pytest.mark.parametrize(("name", "text"), [
    ("docs/record.md", "[x](gone.md)\n"),
    ("notes.txt", "[x](gone.md)\n"),
    ("fenced.md", "```\n[x](gone.md)\n```\n"),
    ("template.md", "[x](gone-<UTC>.md)\n"),
    ("dated.md", "2026-11-29: [x](gone.md)\n"),
])
def test_what_the_link_check_skips_on_purpose_passes(tmp_path, name, text):
    repo(tmp_path)
    stage(tmp_path, {name: text})
    done = hook(tmp_path)
    assert done.returncode == 0, done.stderr


def test_a_dated_line_excuses_no_other_line(tmp_path):
    """A broken link on an undated line blocks, though a dated line names
    the same missing file."""
    repo(tmp_path)
    stage(tmp_path, {"both.md": "2026-11-29: [x](gone.md)\n[x](gone.md)\n"})
    done = hook(tmp_path)
    assert done.returncode == 1, done.stderr


def test_deleting_a_whole_document_is_not_a_survivor(tmp_path):
    repo(tmp_path)
    commit(tmp_path, {"one.md": RULE + "\n", "two.md": RULE + "\n"})
    git(tmp_path, "rm", "-q", "one.md")
    done = hook(tmp_path)
    assert done.returncode == 0, done.stderr


def test_outside_a_work_tree_the_hook_fails(tmp_path):
    done = hook(tmp_path, GIT_CEILING_DIRECTORIES=str(tmp_path.parent))
    assert done.returncode == 1, done.stderr
    assert "pre-commit: not in a work tree" in done.stderr
