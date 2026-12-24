"""`alternate`: old and new runs in turn, each into its own file (S21).

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-78 to
INV-81 and INV-95, the rules of § 4.15. Each test runs the analyser from the tree as
a subprocess, as a user would, with tests/fixtures/alternate/fake_engine.py
standing in for the engine.
"""

import contextlib
import io
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

import alternate
from dead_streams import DeadStream
from alternate_bench import Bench, ROOT, analyser, command_line, without_added


TIMED = ["old-1", "new-1", "new-2", "old-2", "old-3", "new-3"]


@pytest.mark.parametrize("warmup", [0, 1])
def test_alternates_and_compares(tmp_path, warmup):
    """INV-78: runs go in pairs, old first in odd pairs and new first in even
    ones, each into its own file, warm-ups first and never compared; the
    timed files are judged exactly as `compare` judges them."""
    bench = Bench(tmp_path)
    done = analyser(bench.args("--warmup", str(warmup), "--json"))
    warmups = ["old-warmup-1", "new-warmup-1"] if warmup else []
    assert bench.order() == [name.split("-")[0] for name in warmups + TIMED]
    assert bench.files() == sorted(f"{name}.csv" for name in warmups + TIMED)
    out = json.loads(done.stdout)
    assert out["result"]["warmup"] == warmup and out["result"]["stopped"] is None
    assert out["result"]["out"] == str(bench.out)

    paths = {side: [str(bench.out / f"{side}-{n}.csv") for n in (1, 2, 3)] for side in ("old", "new")}
    compared = analyser(["compare", "--old", *paths["old"], "--new", *paths["new"], "--json"])
    assert done.returncode == compared.returncode == 1  # the new opaque pass is slower
    assert without_added(out) == without_added(json.loads(compared.stdout))


@pytest.mark.parametrize("flags, table", [
    ((), "Runs:"),
    (("--measure", "gpu/opaque"), "Each run's value of each named measure"),  # UT Ants
])
def test_text_is_compares(tmp_path, flags, table):
    """INV-78: the text is compare's text over the same files, tables and all."""
    bench = Bench(tmp_path)
    done = analyser(bench.args(*flags))
    paths = {side: [str(bench.out / f"{side}-{n}.csv") for n in (1, 2, 3)] for side in ("old", "new")}
    compared = analyser(["compare", "--old", *paths["old"], "--new", *paths["new"], *flags])
    assert table in compared.stdout  # compare's tables are there to be matched
    assert done.stdout == compared.stdout


SETUP_ERRORS = {  # each case, and what its error message must name
    "no placeholder": "must hold {run}", "runs 2": "from 3 to 100", "runs 101": "from 3 to 100",
    "warmup 11": "from 0 to 10", "missing dir": "is not an existing folder",
    "space in dir": "may hold only", "existing run file": "new-2.csv already exists",
    "existing warm-up file": "new-warmup-1.csv already exists",
}
if alternate.POSIX:  # a POSIX shell reads a backslash as an escape (UT Ants)
    SETUP_ERRORS["backslash in dir"] = "the characters . _ - / :, in"


@pytest.mark.parametrize("case", SETUP_ERRORS)
def test_setup_errors_run_nothing(tmp_path, case):
    """INV-79: each setup error gives exit 3 before any command starts, and an
    existing run file is left byte for byte as it was. The message is checked
    too, since an unknown command would also exit 3 and run nothing."""
    bench = Bench(tmp_path)
    args = bench.args()
    existing = None
    if case == "no placeholder":
        args[2] = args[2].replace(" {run}", "")
    elif case.startswith(("runs", "warmup")):
        flag, value = case.split()
        args += [f"--{flag}", value]
    elif case == "missing dir":
        args[6] = str(tmp_path / "nowhere")
    elif case in ("space in dir", "backslash in dir"):
        unsafe = tmp_path / ("a b" if case == "space in dir" else "a\\b")
        unsafe.mkdir()
        args[6] = str(unsafe)
    else:
        name = "new-2.csv" if case == "existing run file" else "new-warmup-1.csv"
        existing = bench.out / name
        existing.write_bytes(b"keep me\r\n")
        if case == "existing warm-up file":
            args += ["--warmup", "1"]
    done = analyser(args)
    assert done.returncode == 3, done.stderr
    assert SETUP_ERRORS[case] in done.stderr
    assert bench.order() == []
    if existing:
        assert existing.read_bytes() == b"keep me\r\n"


def test_a_failed_warmup_stops_the_rest(tmp_path):
    """§ 4.15: a warm-up fails as any run does."""
    bench = Bench(tmp_path)
    done = analyser(bench.args("--json", "--warmup", "1"), env={"FAKE_ENGINE": "new-warmup-1=exit4"})
    assert done.returncode == 3, done.stderr
    stopped = json.loads(done.stdout)["result"]["stopped"]
    assert (stopped["run"], stopped["finished"]) == ("new-warmup-1", ["old-warmup-1"])
    assert bench.order() == ["old", "new"]


@pytest.mark.parametrize("status", [0, 4])
def test_a_folder_at_the_runs_path_is_left_alone(tmp_path, status):
    """§ 4.15: it is not a run file the failed run wrote, so no delete is tried."""
    planned = alternate.plan(str(tmp_path), ["old"], 1, 0)
    stopped = alternate.run_all({"old": f"mkdir {{run}} && exit {status}"}, planned)
    assert stopped is not None and "could not be deleted" not in stopped["reason"], stopped
    assert (tmp_path / "old-1.csv").is_dir()


@pytest.mark.parametrize("mode", ["exit4", "nofile"])
def test_failed_run_stops(tmp_path, mode):
    """INV-80: a failing run stops the rest; only finished runs' files remain."""
    bench = Bench(tmp_path)
    done = analyser(bench.args("--json"), env={"FAKE_ENGINE": f"new-2={mode}"})
    assert done.returncode == 3
    out = json.loads(done.stdout)
    stopped = out["result"]["stopped"]
    assert stopped["run"] == "new-2" and stopped["finished"] == ["old-1", "new-1"]
    assert bench.order() == ["old", "new", "new"]
    assert bench.files() == ["new-1.csv", "old-1.csv"]
    assert "measures" not in out["result"]
    if mode == "exit4":
        assert stopped["exit_code"] == 4
        assert out["summary"][0] == "new-2 failed: the command exited with code 4."
    else:
        assert stopped["exit_code"] is None
        assert str(bench.out / "new-2.csv") in out["summary"][0]
    assert out["summary"][1] == f"Its command was: {stopped['command']}"
    assert str(bench.out / "new-2.csv") in stopped["command"]


def test_stopped_text_is_its_sentences(tmp_path):
    """INV-80: a stopped run's text is its two sentences and nothing of
    compare's, since no run was compared (DOOM Ants)."""
    bench = Bench(tmp_path)
    done = analyser(bench.args(), env={"FAKE_ENGINE": "new-2=exit4"})
    assert done.returncode == 3
    lines = done.stdout.splitlines()
    assert lines[0] == "new-2 failed: the command exited with code 4."
    assert lines[1].startswith("Its command was: ")
    assert len(lines) == 2


@pytest.mark.skipif(sys.platform == "win32", reason="signals and /bin/sh's exec and $? are POSIX (Vestige)")
@pytest.mark.parametrize("shell_stays, reason", [
    (False, "the command was killed by signal 9 (SIGKILL)"),
    (True, "the command exited with code 137, as the shell reports a command killed by signal 9 (SIGKILL)"),
])
def test_killed_command_names_its_signal(tmp_path, shell_stays, reason):
    """INV-80: a command killed by a signal is named by the signal. With
    `exec` the shell becomes the engine, so the analyser sees the signal;
    with the shell still running after it, the shell reports 128 + 9,
    which is decoded."""
    bench = Bench(tmp_path)
    shape = {"suffix": "; exit $?"} if shell_stays else {"prefix": "exec "}
    done = analyser(bench.args("--json", **shape), env={"FAKE_ENGINE": "new-2=killself"})
    assert done.returncode == 3
    out = json.loads(done.stdout)
    assert out["result"]["stopped"]["exit_code"] == (137 if shell_stays else None)
    assert out["summary"][0] == f"new-2 failed: {reason}."


@pytest.mark.skipif(sys.platform == "win32", reason="process groups are POSIX")
def test_brief_leftover_is_waited_for(tmp_path):
    """INV-80: a process that ends within SETTLE_S of its command, as a
    headless display tearing down does, fails nothing (DOOM Ants)."""
    bench = Bench(tmp_path)
    done = analyser(bench.args("--json"), env={"FAKE_ENGINE": "new-2=background:0.3"})
    assert json.loads(done.stdout)["result"]["stopped"] is None
    assert done.returncode == 1  # all six ran and were compared; the new build is slower


@pytest.mark.skipif(sys.platform == "win32", reason="process groups are POSIX")
def test_left_processes_fail_the_run(tmp_path):
    """INV-80: a command that exits 0 but leaves a process running past
    SETTLE_S fails, and the process is ended, so it cannot overlap the
    next run."""
    bench = Bench(tmp_path)
    try:
        done = analyser(bench.args("--json"), env={"FAKE_ENGINE": "new-2=background:30"})
        assert done.returncode == 3
        out = json.loads(done.stdout)
        assert out["summary"][0] == "new-2 failed: the command left processes running."
        assert out["result"]["stopped"]["exit_code"] is None  # § 4.15: exited 0, yet no code is its
        assert bench.files() == ["new-1.csv", "old-1.csv"]
        assert engine_ended(int(Path(str(bench.log) + ".pid").read_text(encoding="utf-8")))
    finally:
        kill_named(bench)


def engine_ended(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    return False


def kill_named(bench: Bench) -> None:
    """End the process the fake engine wrote to LOG.pid, if it still runs.
    alternate starts each command in a session of its own, so a test that
    fails, or an analyser that leaves it, would otherwise leave it running."""
    pid_file = Path(str(bench.log) + ".pid")
    if pid_file.exists():
        with contextlib.suppress(ProcessLookupError):
            os.kill(int(pid_file.read_text(encoding="utf-8")), signal.SIGKILL)


@pytest.mark.skipif(sys.platform == "win32", reason="process groups are POSIX")
def test_a_group_that_refuses_a_signal_is_waited_for(monkeypatch):
    """INV-80: macOS refuses a signal to a group whose processes have ended
    and are not yet collected, where Linux accepts it (FLED-0038). The
    group is waited for as one still ending, and the run goes on."""
    process = subprocess.Popen([sys.executable, "-c", "pass"], start_new_session=True)
    process.wait()
    refusals = [PermissionError] * 3  # to the signal itself, then to two looks at the group
    asked = []

    def killpg(_pid, signum):
        asked.append(signum)
        raise refusals.pop() if refusals else ProcessLookupError

    monkeypatch.setattr(alternate.os, "killpg", killpg)
    assert alternate._end_group(process, signal.SIGTERM, []) == ""
    assert asked == [signal.SIGTERM, 0, 0, 0]  # never the kill: the group ended in time


@pytest.mark.skipif(sys.platform == "win32", reason="process groups are POSIX")
def test_a_group_that_always_refuses_is_reported(monkeypatch):
    """INV-80: a group that refuses every signal is killed after the grace
    period and then named as one that did not end, so the wait has an end
    (Vestige)."""
    process = subprocess.Popen([sys.executable, "-c", "pass"], start_new_session=True)
    process.wait()
    asked = []

    def killpg(_pid, signum):
        asked.append(signum)
        raise PermissionError

    monkeypatch.setattr(alternate.os, "killpg", killpg)
    monkeypatch.setattr(alternate._waited, "__defaults__", (0.2,))  # GRACE_S, cut so the test is quick
    assert alternate._end_group(process, signal.SIGTERM, []) == \
        f"; process group {process.pid} did not end after being killed"
    assert signal.SIGKILL in asked


@pytest.mark.skipif(sys.platform != "darwin", reason="what macOS answers; Linux accepts the signal")
def test_macos_refuses_a_signal_to_an_ended_group():
    """The premise of the test above, asked of macOS itself: a group whose
    one process has ended and is not yet collected refuses a signal."""
    process = subprocess.Popen([sys.executable, "-c", "pass"], start_new_session=True)
    try:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            try:
                os.killpg(process.pid, 0)
            except PermissionError:
                return
            time.sleep(0.01)
        pytest.fail("macOS accepted a signal to the ended group for 30 seconds")
    finally:
        process.wait()


def engine_pid(bench: Bench) -> int:
    """The process id the fake engine writes, whole, once it is waiting."""
    pid_file = Path(str(bench.log) + ".pid")
    deadline = time.monotonic() + 30
    while not pid_file.exists():
        if time.monotonic() >= deadline:
            pytest.fail("the engine wrote no process id in 30 seconds")
        time.sleep(0.05)
    return int(pid_file.read_text(encoding="utf-8"))


@pytest.mark.skipif(sys.platform == "win32", reason="process groups and SIGTERM are POSIX")
@pytest.mark.parametrize("target, stop", [("group", signal.SIGINT), ("analyser", signal.SIGINT),
                                          ("analyser", signal.SIGTERM),
                                          ("analyser", getattr(signal, "SIGHUP", None))])  # Windows has none
def test_interrupted_run_stops(tmp_path, target, stop):
    """INV-80: a stop during new-2 ends it as a failure would, whether the
    signal went to the terminal's whole group (Ctrl-C) or to the analyser
    alone (kill, timeout, a service manager, a closed terminal). The command is compound, so
    the shell stays between the analyser and the engine; the engine must
    still end, and its file, written before the stop, be deleted."""
    bench = Bench(tmp_path)
    process = subprocess.Popen([sys.executable, "-I", str(ROOT / "src" / "frameledger"),
                                *bench.args("--json", prefix="cd . && ")],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                               text=True, start_new_session=True,
                               env={**os.environ, "FAKE_ENGINE": "new-2=wait"})
    try:
        engine = engine_pid(bench)
        if target == "group":
            os.killpg(process.pid, stop)
        else:
            process.send_signal(stop)
        stdout, stderr = process.communicate(timeout=30)
        assert process.returncode == 3, stderr
        assert stdout, stderr
        stopped = json.loads(stdout)["result"]["stopped"]
        assert stopped["run"] == "new-2" and stopped["exit_code"] is None
        assert signal.Signals(stop).name in stopped["reason"]
        assert stopped["finished"] == ["old-1", "new-1"]
        assert bench.files() == ["new-1.csv", "old-1.csv"]
        assert engine_ended(engine)
    finally:  # a failure above must not leave the analyser, its shell or the engine running past the test
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
        kill_named(bench)


def windows_process_ended(pid: int) -> bool:
    """os.kill(pid, 0) would end the process on Windows, so ask tasklist.
    taskkill /F can return before its target has gone, and alternate
    waits only for cmd.exe, so ask for up to 5 seconds (DOOM Ants)."""
    deadline = time.monotonic() + 5
    while True:
        listing = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                                 text=True, check=False).stdout
        if str(pid) not in listing.split():
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.1)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows process groups and Ctrl-Break")
@pytest.mark.parametrize("mode", ["wait", "stubborn"])
def test_windows_stop_ends_the_tree(tmp_path, mode):
    """INV-95: Ctrl-Break during new-2 ends the engine behind cmd.exe.
    `wait` ends on the Ctrl-Break passed on to its group; `stubborn`
    ignores it, so only taskkill /T /F, after GRACE_S, can end it. The
    analyser runs in its own group, so the Ctrl-Break sent to it reaches
    nothing else, and the engine is in a third group of its own.

    The time from Ctrl-Break to exit tells the two apart (DOOM Ants):
    without it, a stop never passed on would pass `wait` too, ended by
    the kill. The engine ends by itself after 60 seconds, and the test
    waits for that, since the engine holds the analyser's standard
    error. So `stubborn` has an upper bound too, and the reason must not
    say the kill failed: without them a kill never sent passes
    (Vestige's Windows run)."""
    import alternate

    bench = Bench(tmp_path)
    process = subprocess.Popen([sys.executable, "-I", str(ROOT / "src" / "frameledger"),
                                *bench.args("--json", prefix="cd . && ")],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                               text=True, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
                               env={**os.environ, "FAKE_ENGINE": f"new-2={mode}"})
    engine = engine_pid(bench)
    time.sleep(0.5)  # let the engine reach its sleep
    sent = time.monotonic()  # before the signal, so a pause after it cannot shorten the time taken
    process.send_signal(signal.CTRL_BREAK_EVENT)
    stdout, _ = process.communicate(timeout=60)
    took = time.monotonic() - sent
    assert process.returncode == 3
    if mode == "wait":
        assert took < alternate.GRACE_S
    else:
        assert alternate.GRACE_S <= took < 3 * alternate.GRACE_S
    stopped = json.loads(stdout)["result"]["stopped"]
    assert stopped["run"] == "new-2" and "SIGBREAK" in stopped["reason"]
    assert "did not end" not in stopped["reason"]
    assert stopped["finished"] == ["old-1", "new-1"]
    assert bench.files() == ["new-1.csv", "old-1.csv"]
    assert windows_process_ended(engine)


class FakeWindowsCommand:
    """A running cmd.exe as _signal_windows_tree sees it, recording what
    it was sent; `console=False` raises as GenerateConsoleCtrlEvent does
    without a console."""

    pid = 4242

    def __init__(self, console: bool = True):
        self.console, self.sent, self.killed = console, [], False

    def kill(self):
        self.killed = True

    def poll(self):
        return None

    def send_signal(self, signum):
        if not self.console:
            raise OSError("The handle is invalid")
        self.sent.append(signum)


@pytest.mark.parametrize("stop", [signal.SIGINT, signal.SIGTERM])
@pytest.mark.parametrize("console", [True, False])
def test_windows_stop_is_never_a_kill(monkeypatch, stop, console):
    """INV-95 (UT Ants): every stop, SIGTERM included, is passed on as
    Ctrl-Break and waits out the grace; only the kill runs taskkill. With
    no console, Ctrl-Break cannot be sent and the stop goes on to the
    kill instead of crashing. Runs anywhere: it calls the Windows branch
    directly, with taskkill recorded rather than run."""
    import alternate

    monkeypatch.setattr(alternate.signal, "CTRL_BREAK_EVENT", "ctrl-break", raising=False)
    killed = []

    def run(args, **_):
        killed.append(args)
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(alternate.subprocess, "run", run)
    monkeypatch.setenv("SystemRoot", "/windows")
    command = FakeWindowsCommand(console)
    alternate._signal_windows_tree(command, stop)
    assert killed == [] and command.sent == (["ctrl-break"] if console else [])
    alternate._signal_windows_tree(command, alternate.KILL)
    assert killed == [[os.path.join("/windows", "System32", "taskkill.exe"), "/PID", "4242", "/T", "/F"]]


@pytest.mark.parametrize("code, clause", [
    (1, "; taskkill ended with code 1, so what the command started may still be running"),
    (128, ""),  # it found nothing: the command had already ended
    (0, ""),
])
def test_a_windows_kill_that_failed_is_said(monkeypatch, code, clause):
    """Runs anywhere, as the test above."""
    import alternate

    monkeypatch.setattr(alternate.subprocess, "run", lambda args, **_: subprocess.CompletedProcess(args, code))
    assert alternate._signal_windows_tree(FakeWindowsCommand(), alternate.KILL) == clause


@pytest.mark.parametrize("refusal", [FileNotFoundError(2, "The system cannot find the file specified"),
                                     OSError(1455, "The paging file is too small")], ids=["no taskkill", "refused"])
def test_windows_kill_without_taskkill_ends_cmd(monkeypatch, refusal):
    """INV-95: when taskkill cannot be run, as when it is not on PATH or
    the system is out of processes, the kill ends cmd.exe alone and says
    what it started may still be running, rather than escaping (Vestige,
    UT Ants, DOOM Ants, ExperiRays). Runs anywhere, as the test above."""
    def refuse(args, **_):
        raise refusal

    monkeypatch.setattr(alternate.subprocess, "run", refuse)
    expected = (f"; taskkill could not be run ({refusal.strerror}), so only cmd.exe was ended, "
                "and what it started may still be running")
    command = FakeWindowsCommand()
    assert alternate._signal_windows_tree(command, alternate.KILL) == expected
    assert command.killed
    # The clause reaches the reason: the stop's grace runs out, the kill ends cmd.exe.
    monkeypatch.setattr(alternate, "POSIX", False)
    waits = iter([False, True])
    monkeypatch.setattr(alternate, "_waited", lambda *_: next(waits))
    monkeypatch.setattr(alternate.signal, "CTRL_BREAK_EVENT", "ctrl-break", raising=False)
    assert alternate._end_group(FakeWindowsCommand(), signal.SIGTERM, []) == expected


def test_windows_kill_is_no_stop_signal(monkeypatch):
    """INV-95 (UT Ants): on a system without SIGKILL, as Windows is, the
    kill still differs from every stop signal, so a SIGTERM stop is never
    taken for the kill."""
    import importlib

    import alternate

    monkeypatch.delattr(signal, "SIGKILL", raising=False)  # Windows has none to delete (Vestige)
    try:
        windows_like = importlib.reload(alternate)
        assert windows_like.KILL not in windows_like.STOP_SIGNALS
    finally:
        monkeypatch.undo()
        importlib.reload(alternate)


def test_engine_output_to_stderr(tmp_path):
    """INV-81: the engine's output never reaches standard output."""
    bench = Bench(tmp_path)
    done = analyser(bench.args("--json"), env={"FAKE_ENGINE_SAY": "1"})
    json.loads(done.stdout)  # one JSON object and nothing else
    assert "engine says hi" not in done.stdout
    assert "engine says hi" in done.stderr
    assert "alternate: running new-2 (3 of 6)" in done.stderr


@pytest.fixture
def sigterm_caught():
    """These tests send SIGTERM to their own process, pytest or the xdist
    worker running them, for run_all to handle. One run_all fails to
    handle lands here instead of ending that process and every result
    after it, and the test reports an error at teardown."""
    missed = []
    previous = signal.signal(signal.SIGTERM, lambda signum, frame: missed.append(signum))
    yield
    signal.signal(signal.SIGTERM, previous)
    assert not missed, "run_all did not handle the SIGTERM"


@pytest.mark.skipif(sys.platform == "win32", reason="process groups and SIGTERM are POSIX")
def test_stop_while_starting(tmp_path, capfd, monkeypatch, sigterm_caught):
    """INV-80: a stop that lands while the command is being started, after
    it exists but before the analyser holds it, still ends it."""
    import alternate

    started = []
    real_popen = subprocess.Popen

    def popen_then_stop(*args, **kwargs):
        process = real_popen(*args, **kwargs)
        started.append(process)
        os.kill(os.getpid(), signal.SIGTERM)  # handled before Popen returns
        return process

    monkeypatch.setattr(alternate.subprocess, "Popen", popen_then_stop)
    planned = alternate.plan(str(tmp_path), ["old", "new"], 3, 0)
    stopped = alternate.run_all({"old": "sleep 30; : {run}", "new": "sleep 30; : {run}"}, planned)
    assert stopped["run"] == "old-1" and "SIGTERM" in stopped["reason"]
    assert started[0].poll() is not None  # the shell was ended and reaped, not left running


@pytest.mark.skipif(sys.platform == "win32", reason="process groups and SIGTERM are POSIX")
def test_a_stop_as_the_last_run_exits_fails_it(tmp_path, monkeypatch, sigterm_caught):
    """INV-80: a stop that arrives as the last run's command exits fails
    that run, as one during it would; nothing after it would catch it."""
    real_wait = alternate._wait

    def wait_then_stop(process, stops):
        code = real_wait(process, stops)
        os.kill(os.getpid(), signal.SIGTERM)  # recorded, not raised: the command has already exited
        return code

    monkeypatch.setattr(alternate, "_wait", wait_then_stop)
    planned = alternate.plan(str(tmp_path), ["old"], 1, 0)
    stopped = alternate.run_all({"old": "echo x > {run}"}, planned)
    assert stopped is not None and stopped["run"] == "old-1" and "SIGTERM" in stopped["reason"]
    assert stopped["exit_code"] is None
    assert list(tmp_path.iterdir()) == []  # its file is deleted, as a stopped run's is


@pytest.mark.skipif(sys.platform == "win32", reason="process groups and SIGTERM are POSIX")
@pytest.mark.parametrize(("command", "also"), [
    ("true", None),
    ("exit 4", "the command had exited with code 4"),
    ("exit 143", None),  # 128 + SIGTERM: a shell's echo of the stop itself
], ids=["no file", "a failing exit", "the stop's echo"])
def test_a_stop_as_the_command_exits_is_named_first(tmp_path, monkeypatch, command, also, sigterm_caught):
    """INV-80: a stop that arrives as the command exits is the reason given,
    whatever else the command did; an exit of its own is kept beside it."""
    real_wait = alternate._wait

    def wait_then_stop(process, stops):
        code = real_wait(process, stops)
        os.kill(os.getpid(), signal.SIGTERM)
        return code

    monkeypatch.setattr(alternate, "_wait", wait_then_stop)
    stopped = alternate.run_all({"old": command}, alternate.plan(str(tmp_path), ["old"], 1, 0))
    assert stopped is not None and stopped["reason"].startswith("alternate was stopped by SIGTERM"), stopped
    assert stopped["exit_code"] is None
    assert (also in stopped["reason"]) if also else ("exited" not in stopped["reason"])


@pytest.mark.skipif(sys.platform == "win32", reason="SIGHUP is POSIX")
def test_an_ignored_hangup_stays_ignored(tmp_path):
    """INV-80: under nohup, SIGHUP starts ignored, so a closed terminal must
    not stop the runs; alternate leaves an ignored signal ignored."""
    planned = alternate.plan(str(tmp_path), ["old"], 1, 0)
    previous = signal.signal(signal.SIGHUP, signal.SIG_IGN)
    try:
        command = f"{command_line(['kill', '-HUP', str(os.getpid())])}; echo x > {{run}}"
        assert alternate.run_all({"old": command}, planned) is None
        assert signal.getsignal(signal.SIGHUP) is signal.SIG_IGN  # restored as it was
    finally:
        signal.signal(signal.SIGHUP, previous)
    assert [p.name for p in tmp_path.iterdir()] == ["old-1.csv"]


@pytest.mark.parametrize(("refusal", "cause"), [
    (BlockingIOError(11, "Resource temporarily unavailable"), "Resource temporarily unavailable"),
    (FileNotFoundError(2, "No such file or directory", "/bin/sh"), "No such file or directory: /bin/sh"),
], ids=["out of processes", "no shell"])
def test_a_command_that_cannot_start_fails_its_run(tmp_path, monkeypatch, refusal, cause):
    """INV-80: a command the system will not start, as when it is out of
    processes, fails its run like any other: its reason carries the
    system's own cause, and the file it names, and the runs before it
    stay (UT Ants)."""
    real_popen = subprocess.Popen

    def refuse_new_2(command, **kwargs):
        if "new-2.csv" in command:
            raise refusal
        return real_popen(command, **kwargs)

    monkeypatch.setattr(alternate.subprocess, "Popen", refuse_new_2)
    planned = alternate.plan(str(tmp_path), ["old", "new"], 2, 0)
    stopped = alternate.run_all({"old": "echo x > {run}", "new": "echo x > {run}"}, planned)
    assert stopped == {"run": "new-2", "command": f"echo x > {tmp_path / 'new-2.csv'}",
                       "reason": f"the command could not be started ({cause})",
                       "exit_code": None, "finished": ["old-1", "new-1"]}
    assert sorted(p.name for p in tmp_path.iterdir()) == ["new-1.csv", "old-1.csv"]


def test_a_standard_error_with_no_descriptor_is_not_the_commands_fault(tmp_path, monkeypatch):
    """INV-80: alternate's own standard error having no file descriptor,
    as under an IDE or pythonw, is alternate's error, never a run that
    could not be started (DOOM Ants, UT Ants, Vestige, ExperiRays)."""
    monkeypatch.setattr(sys, "stderr", io.StringIO())
    with pytest.raises(io.UnsupportedOperation):
        alternate.run_all({"old": "echo x > {run}"}, alternate.plan(str(tmp_path), ["old"], 1, 0))


def test_a_dead_standard_error_leaves_the_runs_going(tmp_path, monkeypatch):
    """FLED-0106: a progress line that cannot be written is dropped, and
    the runs go on."""
    with open(tmp_path / "stderr", "w") as kept:
        monkeypatch.setattr(sys, "stderr", DeadStream(kept.fileno()))
        planned = alternate.plan(str(tmp_path), ["old"], 2, 0)
        assert alternate.run_all({"old": "echo x > {run}"}, planned) is None
    assert all(os.path.exists(run.path) for run in planned)


@pytest.mark.skipif(not os.path.exists("/dev/full"), reason="no /dev/full on this system")
def test_standard_error_on_a_full_disk_during_alternate(tmp_path):
    """FLED-0106: with standard error on a full disk, every run still goes
    and the exit is the compare's, never Python's 1 or 120."""
    bench = Bench(tmp_path)
    with open("/dev/full", "w") as full:
        done = subprocess.run([sys.executable, "-I", str(ROOT / "src" / "frameledger"), *bench.args("--json")],
                              stdout=subprocess.PIPE, stderr=full, stdin=subprocess.DEVNULL, check=False)
    assert bench.order() == [name.split("-")[0] for name in TIMED]
    assert done.returncode == 1  # the new opaque pass is slower
    assert json.loads(done.stdout)["result"]["stopped"] is None


@pytest.mark.parametrize(("posix", "code", "reading"), [
    (True, 127, "it could not find"),
    (True, 126, "it found but could not run"),
    (False, 9009, "it could not find"),
    (True, 9009, None),
    (False, 127, None),
], ids=["sh 127", "sh 126", "cmd 9009", "sh 9009", "cmd 127"])
def test_a_shells_could_not_run_code_is_read(monkeypatch, code, posix, reading):
    """INV-80: the codes a shell gives for a command it could not find or
    run are read beside the code, since the shell's own words go to
    standard error and never into the reason (UT Ants)."""
    import importlib

    monkeypatch.setattr(os, "name", "posix" if posix else "nt")
    try:
        shell = importlib.reload(alternate)
        expected = f"the command exited with code {code}"
        if reading:
            expected += f", as the shell reports a command {reading}"
        assert shell._exit_reason(code) == expected
    finally:
        monkeypatch.undo()
        importlib.reload(alternate)


def test_a_file_that_cannot_be_deleted_is_named(tmp_path, monkeypatch):
    """INV-80: when a failed run's file cannot be deleted, as on Windows
    while a left-behind engine holds it, the reason says the file is still
    there, since the folder then holds a run `finished` does not name."""
    def refuse(path):
        raise PermissionError(13, "Permission denied", path)

    monkeypatch.setattr(alternate.os, "remove", refuse)
    planned = alternate.plan(str(tmp_path), ["old"], 1, 0)
    stopped = alternate.run_all({"old": "echo x > {run} && exit 4"}, planned)
    path = tmp_path / "old-1.csv"
    assert stopped is not None and stopped["reason"] == (
        f"the command exited with code 4; its file {path} could not be deleted (Permission denied) "
        "and is still there")
    assert stopped["exit_code"] == 4 and stopped["finished"] == []
    assert path.is_file()


# Review findings A28 to A30

@pytest.mark.skipif(sys.platform != "linux", reason="a zombie is read from /proc")
def test_a_group_of_zombies_has_ended():
    """A parent that never collects orphans keeps the dead in the group."""
    leader = subprocess.Popen(["sleep", "30"], preexec_fn=os.setpgrp)
    member = subprocess.Popen(["true"], preexec_fn=lambda: os.setpgid(0, leader.pid))
    try:
        os.waitid(os.P_PID, member.pid, os.WEXITED | os.WNOWAIT)  # ended, and left uncollected
        leader.kill()
        leader.wait()
        assert not alternate._group_alive(leader)
    finally:
        leader.kill()
        leader.wait()
        member.wait()


def test_no_standard_error_leaves_the_runs_going(tmp_path, monkeypatch):
    path = str(tmp_path / "run.csv")
    monkeypatch.setattr(sys, "stderr", None)
    command = command_line([sys.executable, "-c", "import sys; open(sys.argv[1], 'w').close()", path])
    assert alternate._run_one(command, path, []) == (0, None)


def test_a_folder_at_the_runs_path_is_no_run_file(tmp_path):
    path = str(tmp_path / "run.csv")
    command = command_line([sys.executable, "-c", "import os, sys; os.mkdir(sys.argv[1])", path])
    assert alternate._run_one(command, path, []) == (None, f"the command wrote no file at {path}")


@pytest.mark.skipif(sys.platform != "linux", reason="a zombie is read from /proc")
def test_a_group_is_not_called_ended_on_less_than_proc_can_show(monkeypatch):
    """/proc hiding other users' processes may hide a live one; and a
    second look finds a process the first look's list was too old for."""
    looks = iter([True, False])
    monkeypatch.setattr(alternate, "_sees_only_zombies", lambda _: next(looks))
    assert not alternate._only_zombies(1234)
    monkeypatch.setattr(alternate, "_sees_only_zombies", lambda _: True)
    assert alternate._only_zombies(1234)
    monkeypatch.setattr(alternate, "_state_and_group", lambda path: None)
    assert not alternate._only_zombies(1234)
