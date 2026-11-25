"""atomic.write: a file whole or not at all (§ 4.18, § 4.21)."""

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

    def fsync(handle):
        synced.append(target.exists())

    monkeypatch.setattr(os, "fsync", fsync)
    atomic.write(str(target), "text", overwrite=overwrite)
    assert target.read_text(encoding="utf-8") == "text"
    assert synced == ([False, True] if os.name == "posix" else [False])
