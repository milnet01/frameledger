"""Run as `python3 -I src/frameledger ...`, `python3 -I frameledger.pyz ...`,
or, installed by pip, `frameledger ...` or `python3 -m frameledger ...`."""

import os
import sys

# The modules import each other by bare name (docs/design.md § The parts).
# The first two forms already have this folder first on the import path;
# the installed forms do not have it at all, so it goes first, ahead of any
# other module of the same name (FLED-0043). A folder already on the path
# is left where it is.
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

# An older Python stops inside an import with a traceback and exit 1, which
# reads as a regression, or to git bisect run as a bad commit. This file is
# all such a Python runs, so it must stay plain enough for it to parse.
if sys.version_info < (3, 10):  # noqa: UP036 - the package's floor binds pip alone
    try:  # no f-string: Python 3.5 cannot parse one
        sys.stderr.write("frameledger: Python 3.10 or newer is needed; this is %s\n" % sys.version.split()[0])  # noqa: UP031
        sys.stderr.flush()
    except Exception:  # closed or full: the exit code below still says it, and exiting must not flush again
        sys.stderr = None
    # The command is the first argument without a dash, as cli._command finds it.
    sys.exit(128 if next((arg for arg in sys.argv[1:] if arg[:1] != "-"), None) == "bisect" else 3)

import cli  # noqa: E402 - needs the path and the check above

# A Windows console may not encode every character in a path; print a
# stand-in rather than stop with an encoding error.
# Standard output may be closed (None) when it runs headless (S20).
if sys.stdout is not None:
    sys.stdout.reconfigure(errors="backslashreplace")
sys.exit(cli.main(sys.argv[1:]))
