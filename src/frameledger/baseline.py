"""A baseline file (S24): the run files it names, as paths.

The rules are docs/specs/FLED-0001-run-file-format.md § 4.17. The engine
keeps the file and its runs; this module reads the file and nothing
else, and never opens a run.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import ledger
import quoting

SCHEMA = 1
KEYWORD = "# frameledger-baseline"
FEWEST_RUNS = 3  # § 4.10's smallest set; a test holds it equal to compare.py's
WINDOWS_DRIVE = re.compile(r"[A-Za-z]:")


def absolute(path: str) -> str:
    """`path` from the root, each `..` folded only where that names the
    same file in the same folder: Windows folds one by text itself, but
    POSIX follows a link first (FLED-0090)."""
    folded, whole = os.path.abspath(path), os.path.join(os.getcwd(), path)
    if os.name == "nt":
        return folded
    try:
        same = all(identity(name(folded)) == identity(name(whole)) for name in (str, os.path.dirname))
        return folded if same else whole
    except OSError:  # one of them is not there
        return whole


def read(path: str) -> list[str]:
    """The run files `path` lists, in its order, as absolute paths.
    Raises LedgerError naming the line at fault."""
    path = absolute(path)
    try:
        data = Path(path).read_bytes()
    except OSError as error:
        raise ledger.LedgerError(error.strerror or "cannot be read", path) from error
    texts = ledger.text_lines(data, path)
    ledger.keyword_header(texts, path, KEYWORD, SCHEMA)

    listed: dict[object, int] = {}  # a run file's identity -> the line that names it
    runs = []
    for number, text in enumerate(texts[1:], start=2):
        written = text.strip()
        if not written or written.startswith("#"):
            continue  # a blank line or a comment
        run = _resolve(written, os.path.dirname(path))
        if run is None:
            raise ledger.LedgerError(f"'{quoting.clip(written, quoting.LONG_QUOTE)}' is neither a relative path "
                                     "nor an absolute one on this system", path, number)
        if not os.path.isfile(run):  # a moved run must not read as a regression (Vestige)
            raise ledger.LedgerError(f"this line names {run}, which is not a file", path, number)
        # One file under two names would count twice and narrow the spread
        # (Vestige, UT Ants).
        same = identity(run)
        if same in listed:
            raise ledger.LedgerError(f"this line names {run}, which is line {listed[same]}'s", path, number)
        listed[same] = number
        runs.append(run)
    if len(runs) < FEWEST_RUNS:
        raise ledger.LedgerError(f"the file names {len(runs)} runs; a baseline needs at least {FEWEST_RUNS}, "
                                 "since two give too many false changes", path)
    return runs


def identity(run: str) -> object:
    """What two names of one file share: a symbolic link, a hard link, or
    on Windows another letter case. The file's own number where the
    system gives one, else its path with links followed."""
    status = os.stat(run)
    return (status.st_dev, status.st_ino) if status.st_ino else os.path.normcase(os.path.realpath(run))


def refuse_repeats(paths: list[str], refused: str, missing_too: bool = False) -> None:
    """Raise LedgerError, opening with `refused`, when two of `paths` are
    one file: one run counted twice narrows the spread (§ 4.10). A path
    with no file is left for whoever reads it to refuse, but with
    `missing_too` it counts, for a command that goes on without one."""
    seen: dict[object, str] = {}
    for path in paths:
        if os.path.exists(path):
            same = identity(path)
        elif missing_too:
            same = os.path.normcase(os.path.realpath(path))
        else:
            continue
        if same in seen:
            again = "given twice" if path == seen[same] else f"{seen[same]} again"
            raise ledger.LedgerError(f"{refused}: {path} is {again}")
        seen[same] = path


def _resolve(written: str, folder: str) -> str | None:
    """A listed path as an absolute one. A relative path starts at the
    baseline file's folder, and may use either slash on any platform, so
    one file serves Linux and Windows; an absolute path is the
    platform's own. None for a path that is neither here: one that opens
    with a slash or a drive letter and is still not absolute, as
    `\\runs\\a.csv` or `C:\\runs\\a.csv` on Linux, or `/runs/a.csv` and
    `C:a.csv` on Windows. Joining one to the folder would name a file
    the line never wrote (Vestige, UT Ants). So would a later part with
    a drive letter, `runs/C:a.csv`: Windows' join starts again at it
    (DOOM Ants)."""
    drive, rest = os.path.splitdrive(written)
    if os.path.isabs(written) and (drive or os.sep == "/"):
        return written
    parts = written.replace("\\", "/").split("/")
    if rest[:1] in ("/", "\\") or any(WINDOWS_DRIVE.match(part) for part in parts):
        return None
    return os.path.join(folder, *parts)  # unfolded, as for the baseline's own path
