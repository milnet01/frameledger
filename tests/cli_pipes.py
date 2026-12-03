"""A pipe whose reader has gone, for tests of a failed write to standard
output. Used by test_cli and test_html.
"""

import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).parent.parent


def closed_pipe(args, python=()):
    """Run the tree with standard output a pipe whose reader is gone, and
    `python`'s options given to Python."""
    reader, writer = os.pipe()
    os.close(reader)
    try:
        return subprocess.run([sys.executable, *python, "-I", str(ROOT / "src" / "frameledger"), *args],
                              stdout=writer, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, check=False)
    finally:
        os.close(writer)
