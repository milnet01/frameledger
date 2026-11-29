"""Lines on standard error that cannot change the exit code.

After a hangup, or onto a full disk, a write to standard error fails. The
error would leave the handler printing it and end the analyser with
Python's 1, and the text left in the buffer would fail again at exit with
120. So a standard error that cannot be written is pointed at the null
device, and nothing more is said (FLED-0106).
"""

from __future__ import annotations

import os
import sys


def say(line: str) -> None:
    """Print `line` on standard error, or nothing when it cannot be
    written. With no standard error at all (None, as under pythonw),
    print would write to standard output instead, so it is skipped."""
    if sys.stderr is None:
        return
    try:
        print(line, file=sys.stderr, flush=True)
    except OSError:
        _to_null()


def _to_null() -> None:
    """Point standard error's descriptor at the null device, so the text
    still buffered is flushed there at exit, and so are a command's
    outputs that alternate passes the same descriptor. A stream with no
    descriptor is left as it is."""
    try:
        descriptor = sys.stderr.fileno()
    except (OSError, ValueError):
        return
    null = os.open(os.devnull, os.O_WRONLY)
    try:
        os.dup2(null, descriptor)
    finally:
        os.close(null)
