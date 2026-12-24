"""scripts/make_kit.py, which makes the kit's expected run files with the
writer (docs/specs/FLED-0001-run-file-format.md § 4.19). Its run under
each toolchain is tests/writer/test_kit.sh; these tests cover how it
fails.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from script_modules import load_script

ROOT = Path(__file__).resolve().parent.parent


make_kit = load_script("make_kit")


def test_a_case_missing_a_key_is_named(tmp_path, monkeypatch):
    """A case with no `close` stops the run with the case and the key
    named, not a traceback; OUTDIR is left alone."""
    case = json.loads((make_kit.KIT / "basic.json").read_text(encoding="utf-8"))
    del case["close"]
    kit = tmp_path / "kit"
    kit.mkdir()
    (kit / "basic.json").write_text(json.dumps(case), encoding="utf-8")
    monkeypatch.setattr(make_kit, "KIT", kit)
    with pytest.raises(SystemExit) as stopped:
        make_kit.main([str(tmp_path / "out")])
    assert stopped.value.code == "make_kit: basic: the case is missing the key 'close'"
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize(("returncode", "stderr", "message"), [
    (-11, b"", "make_kit: basic: the driver was killed by signal 11"),
    (1, b"fled_close refused\n", "make_kit: basic: the driver exited 1: fled_close refused"),
])
def test_a_failed_driver_says_how(returncode, stderr, message):
    """A driver killed by a signal prints nothing, so the signal is the
    only cause there is."""
    done = subprocess.CompletedProcess([], returncode, b"", stderr)
    assert make_kit.driver_failed("basic", done) == message


def test_a_failed_driver_writes_nothing(tmp_path, monkeypatch):
    """A killed driver stops the run, and its part of a file never reaches
    OUTDIR."""
    def killed(command, **options):
        return subprocess.CompletedProcess(command, -11 if len(command) == 1 else 0, b"run_id", b"")

    monkeypatch.setattr(make_kit.subprocess, "run", killed)
    with pytest.raises(SystemExit) as stopped:
        make_kit.main([str(tmp_path / "out")])
    assert "was killed by signal 11" in stopped.value.code
    assert not (tmp_path / "out").exists()


@pytest.mark.skipif(not Path("/dev/full").exists() or shutil.which("cc") is None,
                    reason="needs /dev/full and a C compiler named cc")
@pytest.mark.parametrize("name", ["basic", "static-no-summary"])
def test_a_driver_that_cannot_write_fails(tmp_path, name):
    """A driver whose output cannot be written exits 1. static-no-summary
    prints more than stdio's buffer, so its one fwrite fails and leaves
    nothing for the final fflush to report; basic's fails in the fflush."""
    case = json.loads((make_kit.KIT / f"{name}.json").read_text(encoding="utf-8"))
    source, program = tmp_path / "driver.c", tmp_path / "driver"
    source.write_text(make_kit.driver(case), encoding="utf-8")
    subprocess.run(["cc", *make_kit.FLAGS, "-I", str(ROOT / "include"), str(source), "-lm", "-o", str(program)],
                   check=True)
    with open("/dev/full", "wb") as full:
        assert subprocess.run([str(program)], stdout=full, check=False).returncode == 1
