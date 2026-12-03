"""The alternate command's bench: a fake engine command, the analyser run
over it, and the command line it is given. Used by test_alternate,
test_baseline, test_compare_variants, test_generated_frames and
schema_samples.
"""

import os
import shlex
import subprocess
import sys
from pathlib import Path

from compare_runs import alike, run_text


def command_line(words: list[str]) -> str:
    """WORDS as one line for the system's shell. On Windows, quoted as the
    C runtime splits a program's arguments: cmd.exe reads double quotes,
    not /bin/sh's single ones, yet still expands % and ^, which no path
    these tests make holds."""
    return subprocess.list2cmdline(words) if sys.platform == "win32" else shlex.join(words)


ROOT = Path(__file__).parent.parent


FAKE = Path(__file__).parent / "fixtures" / "alternate" / "fake_engine.py"


class Bench:
    """An empty run folder, an order log, and one source run file a side:
    the new build's opaque pass 1 ms slower, so the compare fails."""

    def __init__(self, tmp_path: Path):
        self.out = tmp_path / "ab"
        self.out.mkdir()
        self.log = tmp_path / "order.log"
        self.sources = {}
        for side, opaque in (("old", 10.0), ("new", 11.0)):
            self.sources[side] = tmp_path / f"{side}-source.csv"
            self.sources[side].write_text(run_text(alike(opaque)), encoding="utf-8")

    def command(self, side: str, prefix: str = "", suffix: str = "") -> str:
        """The fake engine's command line, between `prefix` and `suffix`:
        "exec " makes the shell become the engine; "; exit $?" keeps the
        shell running after it."""
        words = [sys.executable, "-I", str(FAKE), side, str(self.sources[side]), str(self.log)]
        return prefix + command_line(words) + " {run}" + suffix

    def args(self, *flags: str, prefix: str = "", suffix: str = "") -> list[str]:
        return ["alternate", "--old", self.command("old", prefix, suffix),
                "--new", self.command("new", prefix, suffix), "--out", str(self.out), "--runs", "3", *flags]

    def order(self) -> list[str]:
        return self.log.read_text(encoding="utf-8").split() if self.log.exists() else []

    def files(self) -> list[str]:
        return sorted(path.name for path in self.out.iterdir())


def analyser(args: list[str], env: dict | None = None) -> subprocess.CompletedProcess:
    """The analyser run on `args`. The fake engine's FAKE_ENGINE settings
    come only from `env`, never from the shell running the tests (Vestige)."""
    inherited = {k: v for k, v in os.environ.items() if not k.startswith("FAKE_ENGINE")}
    return subprocess.run([sys.executable, "-I", str(ROOT / "src" / "frameledger"), *args],
                          capture_output=True, text=True, stdin=subprocess.DEVNULL,
                          env={**inherited, **(env or {})}, check=False)


def without_added(out: dict) -> dict:
    """The result with alternate's own keys, and the command's name, taken off."""
    result = {k: v for k, v in out["result"].items() if k not in ("commands", "out", "warmup", "stopped")}
    return {**out, "command": None, "result": result}
