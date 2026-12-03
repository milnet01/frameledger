"""The release build the release and kit tests share: the repository root,
the build script's path, and `build`, which runs it for a version and a
changelog. Used by test_release and test_kit.
"""

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).parent.parent


SCRIPT = ROOT / "scripts" / "build_release.py"


def build(outdir, tag):
    """Run the script as the release workflow does; return (archive, printed hash)."""
    done = subprocess.run([sys.executable, "-I", str(SCRIPT), str(outdir), tag],
                          capture_output=True, text=True, check=True)
    path, sha = done.stdout.split()
    return Path(path), sha
