"""Lines on standard error that cannot change the exit code.

After a hangup, onto a full disk, or into a pipe whose reader has gone, a
write to standard error fails. The OSError would escape whichever of
cli.main's handlers was printing, so the analyser would end with Python's
1, and text still buffered would fail again at exit with 120. So a
standard error that cannot be written is pointed at the null device, and
nothing more is said (FLED-0106).
"""

from __future__ import annotations

import os
import sys


def say(line: str) -> None:
    """Print `line` on standard error, or nothing when it cannot be
    written. With no standard error (None, as under pythonw), nothing is
    printed: print(file=None) writes to sys.stdout."""
    if sys.stderr is None:
        return
    try:
        print(line, file=sys.stderr, flush=True)
    except (OSError, ValueError):  # ValueError: a closed stream, which only a caller in-process can hand us
        to_null(sys.stderr)


def to_null(stream) -> None:
    """Point `stream`'s descriptor at the null device, so text still
    buffered is written there at exit (the signal module's note on
    SIGPIPE). alternate hands standard error's descriptor to each command
    it starts, so the commands started after this write there too. A
    stream with no descriptor, or a null device that cannot be opened,
    is left as it is."""
    try:
        descriptor = stream.fileno()
        null = os.open(os.devnull, os.O_WRONLY)
    except (OSError, ValueError):
        return
    if null == descriptor:  # the descriptor was closed and the open took its number: it is the null device now
        return
    try:
        os.dup2(null, descriptor)
    except OSError:
        pass
    finally:
        os.close(null)
