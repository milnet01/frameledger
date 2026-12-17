"""docs/guide.md's examples, run as a reader runs them (FLED-0044).

The guide's files are written out of its code blocks, and each `$`
command in a `text` block is run in that folder. Its output must be the
guide's, byte for byte, so a change to the analyser or the header that
breaks an example fails here. `frameledger` runs this tree's analyser,
and `frameledger/include` is this tree's include/. The compare
example's run files, which the guide does not give, are made here
(COMPARE_RUN_OFFSETS). A missing compiler fails: a check that did not run must
not read as a pass.
"""

import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

import pytest

import cli

from compare_runs import run_text

ROOT = Path(__file__).parent.parent
GUIDE = ROOT / "docs" / "guide.md"
# A fenced block, indented or not: its indent, its language, its body.
BLOCK = re.compile(r"^( *)```(\w*)\n(.*?)^\1```", re.M | re.S)
# § Reading a compare's runs, each 120 frames of compare_run_rows(offset).
# The old runs' median (compare's "centre") rises 0.890 ms to the new
# runs', across a spread of 0.090 ms on each side. run_text writes
# test_compare's header, whose fields the compare output does not show.
COMPARE_RUN_OFFSETS = {"a1": 0.0, "a2": 0.02, "a3": 0.09, "b1": 0.89, "b2": 0.91, "b3": 0.98}


def compare_run_rows(offset: float) -> dict:
    """One frame's rows: wall, gpu_span and the opaque pass move by
    `offset`; cpu_span and the sim pass do not."""
    return {("frame", "wall"): 16.0 + offset, ("frame", "cpu_span"): 8.0, ("frame", "gpu_span"): 12.0 + offset,
            ("cpu", "sim"): 5.0, ("gpu", "opaque"): 4.0 + offset}


def blocks() -> list[tuple[str, str]]:
    text = GUIDE.read_text(encoding="utf-8")
    return [(lang, textwrap.dedent(body)) for _, lang, body in BLOCK.findall(text)]


def files() -> dict[str, str]:
    """The files a reader saves from the guide, found by what they hold."""
    found = {}
    for lang, body in blocks():
        if body.startswith("# frameledger {"):
            # The quick start's run first, then the phase workload's.
            found["phases.csv" if "run.csv" in found else "run.csv"] = body
        elif body.startswith("Application,"):
            found["capture.csv"] = body
        elif lang == "c":
            # Each C program's first line names it: /* fake_engine.c: ...
            named = re.match(r"/\* (\S+\.c):", body)
            assert named, f"a C block in the guide does not open by naming its file: {body[:40]!r}"
            found[named.group(1)] = body
        elif lang == "cpp":
            found["fake_engine.cpp"] = body
    return found


def commands() -> list[tuple[str, str]]:
    """(command, the output the guide shows) for each `$` line, in order."""
    shown = []
    for lang, body in blocks():
        if lang == "text" and body.startswith("$ "):
            for chunk in re.split(r"^\$ ", body, flags=re.M)[1:]:
                command, _, output = chunk.partition("\n")
                shown.append((command, output))
    return shown


def shown_paths(output: str) -> str:
    """alternate's output, with each run file's full path as the guide
    shows it: under /home/me/game, whatever the folder the test ran in."""
    return re.sub(r"^(  \S+ +)\S.*[\\/](ab)[\\/](\S+\.csv)$", r"\1/home/me/game/\2/\3", output, flags=re.M)


def test_the_guide_gives_every_file_its_commands_use():
    assert sorted(files()) == ["ab_engine.c", "capture.csv", "fake_engine.c", "fake_engine.cpp", "phases.csv",
                               "run.csv"]


@pytest.fixture
def short_dir():
    """A folder with a short path. alternate's runs table cuts a line at
    100 columns, path included, so under a long tmp_path, as on Windows
    CI, the guide's file names would be cut."""
    path = Path(tempfile.mkdtemp(prefix="guide-"))
    yield path
    shutil.rmtree(path, ignore_errors=True)


def test_the_phase_example_meets_the_format(tmp_path, capsys):
    """The guide's phase workload file, saved as it stands, is a run file."""
    path = tmp_path / "phases.csv"
    path.write_text(files()["phases.csv"], encoding="utf-8")
    assert cli.main(["check", str(path)]) == 0, capsys.readouterr().out


def test_every_command_prints_what_the_guide_shows(short_dir):
    for tool in ("cc", "c++"):
        assert shutil.which(tool), f"{tool} is not installed, so the guide's examples cannot be built"
    for name, body in files().items():
        (short_dir / name).write_text(body, encoding="utf-8")
    for name, offset in COMPARE_RUN_OFFSETS.items():
        (short_dir / f"{name}.csv").write_text(run_text(compare_run_rows(offset), frames=120), encoding="utf-8")
    analyser = f"{shlex.quote(sys.executable)} -I {shlex.quote(str(ROOT / 'src' / 'frameledger'))}"
    # which(), not a bare "bash": Windows looks in System32 first, and finds
    # WSL's launcher there. Under Git Bash, as CI runs, Git's bash is first
    # on PATH; from PowerShell, System32's may still win.
    bash = shutil.which("bash")
    assert bash, "bash is not on PATH, so the guide's commands cannot run"
    ran = []
    for command, output in commands():
        real = re.sub(r"^frameledger ", lambda _: analyser + " ", command)
        real = real.replace("frameledger/include", shlex.quote(str(ROOT / "include")))
        if os.name == "nt":  # alternate runs its commands in cmd.exe there, as the guide says
            real = real.replace("'./", "'.\\")
        got = subprocess.run([bash, "-c", real], cwd=short_dir, capture_output=True, text=True)
        # The analyser's verdict is in its output; a build or an example
        # program must also succeed, so a failed build stops here.
        if not command.startswith("frameledger "):
            assert got.returncode == 0, f"$ {command} exited {got.returncode}\n{got.stderr}"
        assert shown_paths(got.stdout) == output, f"$ {command}\n{got.stderr}"
        ran.append(command)
    # The commands the guide's sections rest on, so a lost block is not a pass.
    for needed in ("frameledger check run.csv", "frameledger report run.csv", "./fake_engine c-run.csv",
                   "./fake_engine_cpp", "frameledger import presentmon", "frameledger floor c-run.csv",
                   "frameledger compare", "cc -std=c99 -I frameledger/include -DSHADOWS=3.8",
                   "frameledger alternate"):
        assert any(command.startswith(needed) for command in ran), f"the guide no longer runs {needed}"
