"""atomic.write: a file whole or not at all (§ 4.18, § 4.21)."""

import errno
import os

import pytest

import atomic


@pytest.mark.parametrize("overwrite", [False, True], ids=["new", "overwrite"])
def test_the_text_is_on_disk_before_it_takes_its_name(tmp_path, monkeypatch, overwrite):
    """FLED-0090: the text is synced to disk before the file takes its
    name, and on POSIX the folder after, so a system crash cannot leave
    the name on an empty or half-written file."""
    target = tmp_path / "out.txt"
    synced = []

    sizes = []

    def fsync(handle):
        synced.append(target.exists())
        sizes.append(os.fstat(handle).st_size)

    monkeypatch.setattr(os, "fsync", fsync)
    atomic.write(str(target), "text", overwrite=overwrite)
    assert sizes[0] == len("text")  # flushed, so the sync had the whole text to put on disk
    assert target.read_text(encoding="utf-8") == "text"
    assert synced == ([False, True] if os.name == "posix" else [False])


def test_without_hard_links_a_file_there_is_still_kept(tmp_path, monkeypatch):
    """§ 4.18: a file system with no hard links gets a rename, after one
    more look for a file that appeared meanwhile."""
    def no_links(source, link_name):
        raise OSError(errno.EPERM, os.strerror(errno.EPERM))

    monkeypatch.setattr(os, "link", no_links)
    target = tmp_path / "out.txt"
    atomic.write(str(target), "first")
    assert target.read_text(encoding="utf-8") == "first"
    with pytest.raises(atomic.Exists):
        atomic.write(str(target), "second")
    assert target.read_text(encoding="utf-8") == "first"
    assert [path.name for path in tmp_path.iterdir()] == ["out.txt"]


def failing_folder_sync(monkeypatch, code):
    """os.fsync fails with `code` on the folder, the second sync."""
    calls = []

    def fsync(handle):
        calls.append(handle)
        if len(calls) == 2:
            raise OSError(code, os.strerror(code))

    monkeypatch.setattr(os, "fsync", fsync)


@pytest.mark.skipif(os.name != "posix", reason="only POSIX syncs a folder")
@pytest.mark.parametrize("code", [errno.EINVAL, errno.ENOTSUP, errno.EBADF], ids=["EINVAL", "ENOTSUP", "EBADF"])
def test_a_folder_that_cannot_be_synced_is_still_written(tmp_path, monkeypatch, code):
    """A file system that cannot sync a folder: the write is done (Vestige,
    UT Ants, DOOM Ants)."""
    failing_folder_sync(monkeypatch, code)
    atomic.write(str(tmp_path / "out.txt"), "text")
    assert (tmp_path / "out.txt").read_text(encoding="utf-8") == "text"


@pytest.mark.skipif(os.name != "posix", reason="only POSIX syncs a folder")
def test_a_failed_folder_sync_says_the_file_is_written(tmp_path, monkeypatch):
    """Any other error, such as EIO, may lose the name in a crash, so it is
    an error; it says the file is written, so no one writes it again into
    a refusal (UT Ants, DOOM Ants)."""
    failing_folder_sync(monkeypatch, errno.EIO)
    with pytest.raises(atomic.ledger.LedgerError) as caught:
        atomic.write(str(tmp_path / "out.txt"), "text")
    assert (tmp_path / "out.txt").read_text(encoding="utf-8") == "text"
    assert "is written" in str(caught.value) and "crash" in str(caught.value)


def test_without_hard_links_a_file_made_meanwhile_is_kept(tmp_path, monkeypatch):
    """A look at the target is out of date by the time of the rename: here
    it always says the target is free."""
    target = tmp_path / "out.txt"
    theirs = []

    def link(*_):
        for text in theirs:
            target.write_text(text, encoding="utf-8")
        raise OSError(errno.EPERM, os.strerror(errno.EPERM))

    exists = os.path.lexists
    monkeypatch.setattr(os, "link", link)
    monkeypatch.setattr(os.path, "lexists", lambda path: path != str(target) and exists(path))
    atomic.write(str(target), "ours")
    assert target.read_text(encoding="utf-8") == "ours"
    target.unlink()
    theirs.append("theirs")
    with pytest.raises(atomic.Exists):
        atomic.write(str(target), "ours")
    assert target.read_text(encoding="utf-8") == "theirs"


def test_a_failed_rename_leaves_no_claim(tmp_path, monkeypatch):
    def fail(*_):
        raise OSError(errno.EIO, os.strerror(errno.EIO))

    monkeypatch.setattr(os, "link", fail)
    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(atomic.ledger.LedgerError):
        atomic.write(str(tmp_path / "out.txt"), "text")
    assert list(tmp_path.iterdir()) == []


def test_ctrl_c_at_the_rename_leaves_no_claim(tmp_path, monkeypatch):
    def fail(*_):
        raise OSError(errno.EPERM, os.strerror(errno.EPERM))

    def interrupt(*_):
        raise KeyboardInterrupt

    monkeypatch.setattr(os, "link", fail)
    monkeypatch.setattr(os, "replace", interrupt)
    with pytest.raises(KeyboardInterrupt):
        atomic.write(str(tmp_path / "out.txt"), "text")
    assert list(tmp_path.iterdir()) == []


def test_ctrl_c_just_after_the_rename_keeps_the_file(tmp_path, monkeypatch):
    replace = os.replace

    def fail(*_):
        raise OSError(errno.EPERM, os.strerror(errno.EPERM))

    def replace_then_interrupt(*args):
        replace(*args)
        raise KeyboardInterrupt

    monkeypatch.setattr(os, "link", fail)
    monkeypatch.setattr(os, "replace", replace_then_interrupt)
    with pytest.raises(KeyboardInterrupt):
        atomic.write(str(tmp_path / "out.txt"), "text")
    assert [path.read_text(encoding="utf-8") for path in tmp_path.iterdir()] == ["text"]
