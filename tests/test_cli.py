"""Commands, flags and the exit ladder (docs/design.md § Exit codes)."""

import contextlib
import errno
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import cli
import ledger
import selftest
from dead_streams import DeadStream
from cli_pipes import ROOT, closed_pipe

FIXTURES = Path(__file__).parent / "fixtures"


def test_version(capsys):
    assert cli.main(["--version"]) == 0
    assert capsys.readouterr().out.startswith("frameledger ")


def test_bad_argument_is_exit_3(capsys):
    """argparse's own exit 2 would read as "inconclusive, re-run"."""
    assert cli.main(["check", "--no-such-flag", "x.csv"]) == 3
    assert "unrecognized arguments: --no-such-flag" in capsys.readouterr().err
    assert cli.main([]) == 3
    assert "name a command (" in capsys.readouterr().err


def test_no_command_names_every_command(capsys):
    """The refusal of a bare `frameledger` lists the commands _parser
    defines, so a new command cannot be left out of it."""
    assert cli.main([]) == 3
    listed = capsys.readouterr().err.split("name a command (", 1)[1].split(")", 1)[0].split(", ")
    commands = next(a for a in cli._parser()._actions if a.dest == "command")
    assert sorted(listed) == sorted(commands.choices)


def test_a_bad_argument_prints_its_usage(capsys):
    """The message, cleaned, then the command's usage on lines of its own,
    never one line holding a literal \\n (FLED-0089)."""
    assert cli.main(["floor", "--fps", "0", "x.csv"]) == 3
    lines = capsys.readouterr().err.splitlines()
    assert lines[0] == "frameledger: argument --fps: '0' must be above zero"
    assert lines[1].startswith("usage: frameledger floor ")
    assert "\\n" not in "".join(lines)
    assert cli.main(["floor", "--fps", "\x1b[31m", "x.csv"]) == 3
    err = capsys.readouterr().err
    assert "argument --fps: '" in err and "[31m' is not a number" in err
    assert "\x1b" not in err  # the value typed is still cleaned (§ 4.8)


@pytest.mark.parametrize("command", ["kit", "bisect"])
def test_an_os_error_is_not_a_failed_write(capsys, monkeypatch, command):
    """An OSError while a command runs names its own cause and file; only
    a failed write says the output could not be written (FLED-0089)."""
    def denied(*args):
        raise PermissionError(13, "Permission denied", "somewhere")

    monkeypatch.setattr(cli.kit, "write", denied)
    monkeypatch.setattr(cli, "_bisect", denied)
    argv = ["kit", "somewhere"] if command == "kit" else BISECT
    assert cli.main(argv) == (3 if command == "kit" else 128)
    assert capsys.readouterr().err == "frameledger: somewhere: Permission denied\n"


@pytest.mark.fault
def test_an_analyser_fault_is_exit_3(capsys, monkeypatch):
    """A bug inside the analyser is exit 3 with its traceback, never 1,
    which a CI gate reads as a regression (FLED-0089; the engines)."""
    def broken(args):
        raise RuntimeError("a bug")

    monkeypatch.setattr(cli, "_dispatch", broken)
    assert cli.main(["check", "x.csv"]) == 3
    printed = capsys.readouterr()
    assert printed.out == "" and "RuntimeError: a bug" in printed.err


@pytest.mark.parametrize(("argv", "code"), [
    (["check", "x.csv"], 3),
    (["bisect", "--tested", "x.csv", "--measure", "gpu/opaque", "--kind", "view", "--bad-above", "10"], 128),
], ids=["a command", "bisect"])
@pytest.mark.fault
def test_a_faults_traceback_is_cleaned(capsys, monkeypatch, argv, code):
    """§ 4.8: standard error is cleaned, a traceback's too. Its message can
    quote a run file, so an escape in it is shown, never obeyed."""
    def broken(*args):
        raise RuntimeError("\x1b[2Jengine")

    monkeypatch.setattr(cli, "_dispatch", broken)
    monkeypatch.setattr(cli, "_bisect", broken)
    assert cli.main(argv) == code
    err = capsys.readouterr().err
    assert "\x1b" not in err and "RuntimeError: \\x1b[2Jengine" in err, err


@pytest.mark.parametrize(("error", "said"), [
    (PermissionError(13, "Permission denied", os.fsencode("café")), "café: Permission denied"),
    (OSError(18, "Invalid cross-device link", "a", None, "b"), "a -> b: Invalid cross-device link"),
    (OSError("no errno"), "no errno"),
], ids=["a path as bytes", "a rename's two paths", "no path"])
def test_an_os_error_names_its_files(error, said):
    """A path given as bytes reads as text, and a rename names both files
    (Vestige, DOOM Ants)."""
    assert str(cli._os_error(error)) == said


def test_text_opens_with_the_sentences(capsys):
    """The text form starts with the same sentences the JSON summary holds."""
    path = str(FIXTURES / "zero-wall.csv")
    assert cli.main(["check", "--json", path]) == 1
    summary = json.loads(capsys.readouterr().out)["summary"]
    assert cli.main(["check", path]) == 1
    text = capsys.readouterr().out.splitlines()
    assert text[: len(summary)] == summary
    assert any("wall" in line for line in text[len(summary):])


def test_selftest(capsys):
    assert cli.main(["--selftest"]) == 0
    capsys.readouterr()
    assert cli.main(["--selftest", "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert (out["command"], out["verdict"]) == ("selftest", "pass")


def test_a_check_that_raises_fails_alone(capsys, monkeypatch):
    """§ 4.7: --selftest exits 0 or 1. A check that raises, as a broken
    copy's can, fails by name, and the other checks still run."""
    def broken(data):
        raise ledger.LedgerError("a reader fault")

    monkeypatch.setattr(selftest, "_report", broken)
    assert cli.main(["--selftest", "--json"]) == 1
    out = json.loads(capsys.readouterr().out)
    failed = [c["name"] for c in out["result"]["checks"] if not c["pass"]]
    assert failed == ["a missing GPU result is left out, not counted as zero",
                      "the remainder subtracts depth-0 rows only"]
    assert len(out["result"]["checks"]) > len(failed)
    # The class names where to look and quotes no run file (UT Ants, DOOM Ants).
    assert "Self-test check failed: the remainder subtracts depth-0 rows only (raised LedgerError)." \
        in out["summary"]
    assert out["summary"][-1] == (f"2 of {len(out['result']['checks'])} self-test checks failed; "
                                  "this copy of frameledger is not working.")


def test_a_check_that_fails_without_raising_says_only_its_name(capsys, monkeypatch):
    """A check that returns a wrong answer, rather than raising, is named
    with no "(raised …)"."""
    monkeypatch.setattr(selftest, "_budget_verdict", lambda limit: "no such verdict")
    assert cli.main(["--selftest", "--json"]) == 1
    out = json.loads(capsys.readouterr().out)
    failed = [s for s in out["summary"] if s.startswith("Self-test check failed: ")]
    assert failed == ["Self-test check failed: a pass at its budget holds, and one over it fails."]


def test_directory_run_form():
    """`python3 -I src/frameledger` works: isolated mode still finds the modules."""
    done = subprocess.run(
        [sys.executable, "-I", str(ROOT / "src" / "frameledger"), "check", str(FIXTURES / "schema-1.csv")],
        capture_output=True, text=True, check=False,
    )
    assert done.returncode == 0, done.stderr



@pytest.fixture(scope="module")
def pyz(tmp_path_factory):
    """frameledger.pyz as the release builds it: what an engine runs."""
    outdir = tmp_path_factory.mktemp("release")
    subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "build_release.py"), str(outdir), "v0.0.0"],
                   capture_output=True, check=True)
    return outdir / "frameledger.pyz"


def headless(target, args):
    """Run `target` with no display, no terminal and no input: only PATH,
    and on Windows SYSTEMROOT, which Python needs to start; no LANG, so
    Python runs in the C locale."""
    env = {key: os.environ[key] for key in ("PATH", "SYSTEMROOT") if key in os.environ}
    return subprocess.run([sys.executable, "-I", str(target), *args], env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, encoding="utf-8", start_new_session=True,
                          check=False)


RUN = str(FIXTURES / "in-order.csv")
HEADLESS = [
    ["--selftest"],
    ["check", RUN],
    ["report", RUN],
    ["floor", RUN, "--fps", "60", "--warmup-s", "0"],
    ["compare", "--old", RUN, RUN, RUN, "--new", RUN, RUN, RUN],
    ["bisect", "--tested", RUN, "--measure", "frame/wall", "--kind", "view", "--bad-above", "15.999"],
    ["bisect", "--tested", RUN, "--measure", "frame/wall", "--kind", "view", "--bad-above", "15.999", "--json"],
    ["bisect", "--tested", RUN, "--measure", "frame/wall", "--kind", "view"],
]


@pytest.mark.parametrize("args", HEADLESS, ids=lambda args: " ".join(a for a in args if a != RUN))
def test_headless(capsys, pyz, args):
    """S20: run headless from the release's frameledger.pyz, each command
    gives the same output and exit code as it does in this process,
    reading real run files (DOOM Ants)."""
    code = cli.main(list(args))
    expected = capsys.readouterr()
    done = headless(pyz, args)
    assert (done.returncode, done.stdout, done.stderr) == (code, expected.out, expected.err)


def test_headless_results_are_whole(pyz):
    """The output is right, not only present: a sentence, a JSON result, and
    an error message all come through intact."""
    done = headless(pyz, ["check", RUN])
    assert (done.returncode, done.stdout) == (0, "The file meets the run-file format.\n")
    done = headless(pyz, HEADLESS[6])
    assert done.returncode == 1 and json.loads(done.stdout)["verdict"] == "bad"
    done = headless(pyz, HEADLESS[7])
    assert done.returncode == 128
    assert "give --bad-above X, or --good FILE... and --bad FILE..." in done.stderr


def test_headless_tree():
    """The tree runs headless too: `python3 -I src/frameledger`."""
    done = headless(ROOT / "src" / "frameledger", ["--selftest"])
    assert done.returncode == 0, done.stderr


BISECT = ["bisect", "--tested", RUN, "--measure", "frame/wall", "--kind", "view", "--bad-above", "15.999"]


def test_failed_write_closed_pipe():
    """INV-52: a write that fails never reads as a verdict: Python's own
    exit on a failed flush is 120, which git bisect run reads as bad. A
    fault would give the same codes, so the message is checked too.
    --help is printed by argparse, which drops a failed write of its own;
    unbuffered (-u), that write is the one that fails (FLED-0104)."""
    for python in ((), ("-u",)):
        for args, code in ((BISECT, 128), (["check", RUN], 3), (["bisect", "--help"], 128),
                           (["check", "--help"], 3), (["--help"], 3)):
            done = closed_pipe(args, python)
            assert done.returncode == code, (python, args)
            assert b"the output could not be written" in done.stderr, (python, args)


@pytest.mark.skipif(not os.path.exists("/dev/full"), reason="no /dev/full on this system")
def test_failed_write_dev_full():
    """INV-52, a full disk: the same, for text and for bytes."""
    for args, code in ((BISECT, 128), (["schema", "check"], 3)):  # text, then bytes (FLED-0089)
        with open("/dev/full", "w") as full:
            done = subprocess.run([sys.executable, "-I", str(ROOT / "src" / "frameledger"), *args],
                                  stdout=full, stderr=subprocess.PIPE, check=False)
        assert done.returncode == code, args
        assert b"the output could not be written" in done.stderr, args


def refused(*args):
    raise ledger.LedgerError("refused")


def bisect_stops(*args):
    raise SystemExit(2)


def faulty(*args):
    raise RuntimeError("a bug")


@pytest.mark.parametrize(("argv", "patch", "code"), [
    (["floor", "--fps", "0", "x.csv"], None, 3),  # a setup error and its usage, two lines
    (BISECT, ("_bisect", refused), 128),
    (BISECT, ("_bisect", bisect_stops), 128),  # "frameledger: stopped (2)"
    pytest.param(["check", "x.csv"], ("_dispatch", faulty), 3, marks=pytest.mark.fault),  # a fault's traceback
    pytest.param(BISECT, ("_bisect", faulty), 128, marks=pytest.mark.fault),
], ids=["setup error", "bisect setup error", "bisect stopped", "fault", "bisect fault"])
def test_a_dead_standard_error_keeps_the_exit_code(monkeypatch, argv, patch, code):
    """FLED-0106: a line on standard error that cannot be written is
    dropped, and the exit stays frameledger's own, never Python's 1."""
    if patch:
        monkeypatch.setattr(cli, *patch)
    monkeypatch.setattr(sys, "stderr", DeadStream())
    assert cli.main(argv) == code


def test_a_dead_standard_error_after_a_failed_write(monkeypatch):
    """FLED-0106: the failed write's own message cannot fail either. With
    no descriptor, neither stream can be pointed away, so the message
    meets the dead standard error."""
    monkeypatch.setattr(sys, "stdout", DeadStream())
    monkeypatch.setattr(sys, "stderr", DeadStream())
    assert cli.main(["check", RUN]) == 3


def test_a_failed_write_is_said_when_standard_output_cannot_be_pointed_away(capsys, monkeypatch):
    """FLED-0106: standard output with no descriptor cannot be pointed at
    the null device; the failed write is still said."""
    monkeypatch.setattr(sys, "stdout", DeadStream())
    assert cli.main(["check", RUN]) == 3
    assert "frameledger: the output could not be written" in capsys.readouterr().err


def test_a_closed_standard_error(monkeypatch):
    """FLED-0106: print to a closed stream raises ValueError, not OSError.
    No run of the analyser closes it, but a caller in-process can."""
    closed = io.StringIO()
    closed.close()
    monkeypatch.setattr(sys, "stderr", closed)
    assert cli.main(["floor", "--fps", "0", "x.csv"]) == 3


def test_no_standard_error_is_not_standard_output(capsys, monkeypatch):
    """With no standard error (None, as under pythonw), print would write
    a setup error to standard output; it is dropped instead (FLED-0106)."""
    monkeypatch.setattr(sys, "stderr", None)
    assert cli.main(["floor", "--fps", "0", "x.csv"]) == 3
    assert capsys.readouterr().out == ""


def opening_the_null_device(monkeypatch, opened):
    """os.open, with each descriptor it gives for the null device run
    through `opened`, which returns the descriptor to hand back."""
    real = os.open

    def open_(path, flags, *args):
        if path != os.devnull:
            return real(path, flags, *args)
        return opened(real(path, flags, *args))

    monkeypatch.setattr(os, "open", open_)


def test_no_null_device_keeps_the_exit_code(tmp_path, monkeypatch):
    """FLED-0106: out of descriptors, the null device cannot be opened;
    the exit is still frameledger's own."""
    def out_of_descriptors(null):
        os.close(null)
        raise OSError(errno.EMFILE, "Too many open files")

    with open(tmp_path / "stderr", "w") as kept:
        monkeypatch.setattr(sys, "stderr", DeadStream(kept.fileno()))
        opening_the_null_device(monkeypatch, out_of_descriptors)
        assert cli.main(["floor", "--fps", "0", "x.csv"]) == 3


def test_a_descriptor_that_cannot_be_replaced_keeps_the_exit_code(tmp_path, monkeypatch):
    """FLED-0106: pointing standard error at the null device can fail too;
    the exit is still frameledger's own. Only that descriptor is refused:
    pytest's capture calls os.dup2 as well."""
    real = os.dup2

    with open(tmp_path / "stderr", "w") as kept:
        number = kept.fileno()

        def refused(null, descriptor, *args):
            if descriptor == number:
                raise OSError(errno.EBADF, "Bad file descriptor")
            return real(null, descriptor, *args)

        monkeypatch.setattr(sys, "stderr", DeadStream(number))
        monkeypatch.setattr(os, "dup2", refused)
        assert cli.main(["floor", "--fps", "0", "x.csv"]) == 3


def test_no_descriptor_is_left_open(tmp_path, monkeypatch):
    """FLED-0106: each null device opened to point a stream away is
    closed again: standard error's on each failed line, and none for a
    standard output with no descriptor."""
    given = []

    def recorded(descriptor):
        given.append(descriptor)
        return descriptor

    with open(tmp_path / "stderr", "w") as kept:
        monkeypatch.setattr(sys, "stdout", DeadStream())
        monkeypatch.setattr(sys, "stderr", DeadStream(kept.fileno()))
        opening_the_null_device(monkeypatch, recorded)
        assert cli.main(["check", RUN]) == 3
        left = []
        for descriptor in given:
            try:
                os.fstat(descriptor)
                left.append(descriptor)
            except OSError:
                pass
    assert given and not left


def test_a_descriptor_the_null_device_took_is_kept(tmp_path, monkeypatch):
    """FLED-0106: with standard error's descriptor closed, opening the
    null device takes its number, so it is the null device already, and
    closing it would close standard error again (UT Ants)."""
    with open(tmp_path / "stderr", "w") as kept:
        descriptor = os.dup(kept.fileno())

    def same_number(null):  # what the system does when the descriptor was closed
        os.dup2(null, descriptor)
        os.close(null)
        return descriptor

    monkeypatch.setattr(sys, "stderr", DeadStream(descriptor))
    opening_the_null_device(monkeypatch, same_number)
    try:
        assert cli.main(["floor", "--fps", "0", "x.csv"]) == 3
        os.fstat(descriptor)  # still open
    finally:
        with contextlib.suppress(OSError):
            os.close(descriptor)


@pytest.mark.skipif(not os.path.exists("/dev/full"), reason="no /dev/full on this system")
@pytest.mark.parametrize(("args", "stdout_closed", "code"), [
    (["floor", "--fps", "0", "x.csv"], False, 3),
    (["bisect", "--bogus"], False, 128),
    (["check", RUN], True, 3),
    (BISECT, True, 128),
], ids=["setup error", "bisect setup error", "failed write", "bisect failed write"])
def test_standard_error_on_a_full_disk(args, stdout_closed, code):
    """FLED-0106: with standard error on a full disk, the text left in its
    buffer would fail again at exit, with Python's 120. The exit is
    frameledger's own. Two cases also close standard output, so the line
    that meets the full disk is the failed write's message."""
    reader, writer = os.pipe() if stdout_closed else (None, subprocess.DEVNULL)
    if stdout_closed:
        os.close(reader)
    try:
        with open("/dev/full", "w") as full:
            done = subprocess.run([sys.executable, "-I", str(ROOT / "src" / "frameledger"), *args],
                                  stdout=writer, stderr=full, stdin=subprocess.DEVNULL, check=False)
    finally:
        if stdout_closed:
            os.close(writer)
    assert done.returncode == code


@pytest.mark.parametrize(("args", "code"), [(["check", "--bogus"], 3), (["bisect", "--bogus"], 128)])
def test_standard_error_on_a_closed_pipe(args, code):
    """FLED-0118: `2>&1 | head` under git bisect run, the reader gone
    before the error is written. Python's 120 would read as bad."""
    reader, writer = os.pipe()
    os.close(reader)
    try:
        done = subprocess.run([sys.executable, "-I", str(ROOT / "src" / "frameledger"), *args],
                              stdout=subprocess.DEVNULL, stderr=writer, stdin=subprocess.DEVNULL, check=False)
    finally:
        os.close(writer)
    assert done.returncode == code


@pytest.mark.parametrize("command, code", (("check", 3), ("bisect", 128)))
def test_an_older_python_is_told_so(command, code):
    """The whole-codebase review of 2026-12-23: on Python 3.9 the first
    import ended in a traceback and exit 1, a regression to a caller and a
    bad commit to git bisect run."""
    main = Path(__file__).parent.parent / "src" / "frameledger" / "__main__.py"
    pretend = (f"import runpy, sys; sys.version_info = (3, 9, 0); sys.argv = ['frameledger', '--json', {command!r}]; "
               f"runpy.run_path({str(main)!r}, run_name='__main__')")
    done = subprocess.run([sys.executable, "-I", "-c", pretend], capture_output=True, text=True)
    assert (done.returncode, done.stdout) == (code, "")
    assert done.stderr.startswith("frameledger: Python 3.10 or newer is needed")


@pytest.mark.skipif(sys.platform == "win32", reason="a POSIX shell closes the stream")
@pytest.mark.parametrize("stream", ["2>&-", "2>/dev/full"])
def test_an_older_python_says_so_by_its_exit_code_alone(stream):
    """With nowhere to write, still 128: git bisect run reads 1 and 120 as a bad commit."""
    if "full" in stream and not Path("/dev/full").exists():
        pytest.skip("no /dev/full here")
    main = Path(__file__).parent.parent / "src" / "frameledger" / "__main__.py"
    pretend = (f"import runpy, sys; sys.version_info = (3, 9, 0); sys.argv = ['frameledger', 'bisect']; "
               f"runpy.run_path({str(main)!r}, run_name='__main__')")
    assert subprocess.run(["sh", "-c", f'"$0" -I -c "$1" {stream}', sys.executable, pretend]).returncode == 128
