"""Write a file whole or not at all.

The text goes to a temporary file beside the target, which is then put
in the target's place. So a write that fails part way leaves no half
file, and leaves the target as it was. `import` writes its run file
this way, never over an existing file (§ 4.18 of
docs/specs/FLED-0001-run-file-format.md), and `report --html` its page,
which it overwrites (§ 4.21).
"""

from __future__ import annotations

import errno
import os
import tempfile

import ledger


class Exists(ledger.LedgerError):
    """`path` holds a file, and the write was not to overwrite one."""

    def __init__(self, path: str):
        super().__init__("the file exists, and it is not to be overwritten", path)


def write(path: str, text: str, overwrite: bool = False) -> None:
    """Write `text` to `path`, replacing a file there only when
    `overwrite`; without it, a file there raises Exists. Raises
    LedgerError naming `path` when it cannot write."""
    folder = os.path.dirname(os.path.abspath(path))
    try:
        handle, temporary = tempfile.mkstemp(dir=folder, prefix=".frameledger-")
    except OSError as error:
        raise ledger.LedgerError(error.strerror or "cannot be written", path) from error
    try:
        # backslashreplace: JSON may name half a UTF-16 pair, "\ud800", which
        # UTF-8 cannot hold; it is written as that escape, as plain text shows
        # it. A run file's writer never passes one: import's header is
        # json.dumps with ASCII escapes, and its capture is decoded strictly.
        with os.fdopen(handle, "w", encoding="utf-8", errors="backslashreplace", newline="\n") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())  # on disk before it takes the name, so a system crash leaves no half file
        os.chmod(temporary, 0o666 & ~_umask())  # mkstemp's 0600, made what open() would give
        if overwrite:
            os.replace(temporary, path)
        else:
            _link(temporary, path)
    except OSError as error:
        raise ledger.LedgerError(error.strerror or "cannot be written", path) from error
    finally:
        if os.path.lexists(temporary):
            os.unlink(temporary)
    _sync_folder(folder, path)


def _link(temporary: str, path: str) -> None:
    """Put `temporary` at `path`, never over a file there: a link fails
    if `path` appeared meanwhile, where a rename would overwrite it. A
    file system with no hard links claims the name with an empty file,
    which fails the same way, and renames over that."""
    try:
        os.link(temporary, path)
    except FileExistsError:
        raise Exists(path) from None
    except OSError:
        try:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        except FileExistsError:
            raise Exists(path) from None
        try:
            os.replace(temporary, path)
        except BaseException:  # Ctrl-C too, which can come just after the rename
            if os.path.lexists(temporary):
                os.unlink(path)  # the claim
            raise


# What a file system says when it cannot sync a folder at all, or when the
# folder cannot be opened to try. Neither puts the written file at risk.
_CANNOT_SYNC = {errno.EINVAL, errno.ENOTSUP, errno.EOPNOTSUPP, errno.EBADF, errno.EACCES}


def _sync_folder(folder: str, path: str) -> None:
    """Put the new name itself on disk. Only POSIX can open a folder to
    sync it. The file is whole and in place by now, so a file system that
    cannot sync a folder is not a failed write. Any other error, such as
    EIO, may lose the name in a crash: that raises, saying the file is
    written, so no one writes it again into an Exists refusal (Vestige,
    UT Ants, DOOM Ants)."""
    if os.name != "posix":
        return
    try:
        handle = os.open(folder, os.O_RDONLY)
        try:
            os.fsync(handle)
        finally:
            os.close(handle)
    except OSError as error:
        if error.errno not in _CANNOT_SYNC:
            raise ledger.LedgerError(f"the file is written, but the system could not confirm it is on disk "
                                     f"({error.strerror or error}), so it may not survive a crash", path) from error


def _umask() -> int:
    mask = os.umask(0)
    os.umask(mask)
    return mask
