"""`alternate`: run the old and new builds' commands in turn, each into its
own run file (docs/specs/FLED-0001-run-file-format.md § 4.15); or a base's
command and each named variant's (§ 4.16); or each step's of one setting
(§ 4.25). Each of those is a side.

This module only plans and runs the commands. It times nothing and reads
no run file: cli.py compares the files once every run has finished.
"""

from __future__ import annotations

import contextlib
import os
import re
import signal
import subprocess
import sys
import time
from typing import NamedTuple

import ledger
import standard_error

PLACEHOLDER = "{run}"
# The sides with a flag of their own; a variant's is --variant NAME. A side
# added here is a name variants.RESERVED must refuse.
FLAG_SIDES = ("old", "new", "base")
MOST_RUNS = 100  # the fewest is compare.FEWEST_RUNS
MOST_WARMUPS = 10
POSIX = os.name == "posix"
# A --out made of these needs no quoting in its shell. /bin/sh reads a
# backslash as an escape (UT Ants), and a leading ~ as home, so only
# Windows allows them; there ~ is in short names such as NAME~1 (Vestige).
SAFE_CHARS = "._-/:" if POSIX else "._-/\\:~"
SAFE_DIR = re.compile(f"[A-Za-z0-9{re.escape(SAFE_CHARS)}]+")
# Windows' Ctrl-Break arrives as SIGBREAK, which stops a run as Ctrl-C does.
# A hangup (a closed terminal, a dropped SSH session) stops one too: the
# command has its own session, so only alternate hears it.
STOP_SIGNALS = (signal.SIGINT, signal.SIGTERM) + tuple(
    getattr(signal, name) for name in ("SIGHUP", "SIGBREAK") if hasattr(signal, name))
# Windows has no SIGKILL, and KILL must differ from every stop signal there
# too (UT Ants), so it is None and _signal_windows_tree kills.
KILL = getattr(signal, "SIGKILL", None)
GRACE_S = 10  # how long a stopped command has to end before it is killed
POLL_S = 0.05  # how often a wait checks for a stop
SETTLE_S = 2  # how long a finished command's leftover processes have to end
# The codes a shell gives for a command it could not run. An engine may
# exit with one itself, so a reason gives the shell's reading beside it.
SHELL_CODES = {126: "it found but could not run", 127: "it could not find"} if POSIX else {
    9009: "it could not find"}


class Run(NamedTuple):
    name: str     # old-1, new-warmup-1, ...
    side: str     # old or new; or base, or a variant's name
    number: int   # 1 for old-1 and old-warmup-1
    timed: bool   # False for a warm-up, which is never compared
    path: str     # the run's own file, absolute


def plan(out: str, sides: list[str], runs: int, warmup: int) -> list[Run]:
    """Rounds of one run a side. Warm-up rounds first, the sides in the
    order given; then timed rounds, in that order in odd rounds and
    reversed in even ones, so a steady drift cancels over every two
    rounds, for every side. With old and new that is old-1, new-1, new-2,
    old-2, ...."""
    planned = []
    for number in range(1, warmup + 1):
        planned += [_run(out, side, number, False) for side in sides]
    for number in range(1, runs + 1):
        planned += [_run(out, side, number, True) for side in (sides if number % 2 else reversed(sides))]
    return planned


def _run(out: str, side: str, number: int, timed: bool) -> Run:
    name = f"{side}-{number}" if timed else f"{side}-warmup-{number}"
    return Run(name, side, number, timed, os.path.join(out, f"{name}.csv"))


def check_setup(commands: dict[str, str], out: str, planned: list[Run], flags: dict[str, str] | None = None) -> None:
    """Every setup error, found before any command starts. `commands` maps
    each side to its command; `flags` maps a side to the flag that gave it,
    where it is not --SIDE or --variant SIDE."""
    for side, command in commands.items():
        if PLACEHOLDER not in command:
            flag = (flags or {}).get(side) or (f"--{side}" if side in FLAG_SIDES else f"--variant {side}")
            raise ledger.LedgerError(f"{flag} must hold {PLACEHOLDER}, where its run file's path goes")
    if not os.path.isdir(out):
        raise ledger.LedgerError(f"--out {out} is not an existing folder")
    if not SAFE_DIR.fullmatch(out):
        raise ledger.LedgerError(f"--out {out} may hold only ASCII letters, digits and the characters "
                                 f"{' '.join(SAFE_CHARS)}, in every folder of its path, so it needs no "
                                 "quoting; pick a folder whose path holds only those")
    for run in planned:
        if os.path.lexists(run.path):
            raise ledger.LedgerError(f"{run.path} already exists, and no run file is overwritten; "
                                     "give a new --out, or remove its run files")


def run_all(commands: dict[str, str], planned: list[Run]) -> dict | None:
    """Run each command in turn. None when every run finished; otherwise
    § 4.15's `stopped`, after ending the failed command's processes and
    deleting its file, or naming it when it cannot be deleted.

    While the commands run, a stop signal is only recorded, never
    raised, so a stop cannot land between two steps; each wait checks
    for one (POLL_S). A signal already ignored stays ignored: nohup
    ignores SIGHUP so a closed terminal leaves the runs going (Vestige,
    UT Ants)."""
    stops: list[int] = []
    previous = {signum: signal.signal(signum, lambda signum, _frame: stops.append(signum))
                for signum in STOP_SIGNALS if signal.getsignal(signum) is not signal.SIG_IGN}
    try:
        for index, run in enumerate(planned, 1):
            command = commands[run.side].replace(PLACEHOLDER, run.path)
            if stops:  # it came between two runs
                exit_code, reason = None, _stopped_reason(stops[0])
            else:
                standard_error.say(f"alternate: running {run.name} ({index} of {len(planned)})")
                exit_code, reason = _run_one(command, run.path, stops)
            if reason:
                reason += _delete_failed_file(run.path)
                return {"run": run.name, "command": command, "reason": reason, "exit_code": exit_code,
                        "finished": [done.name for done in planned[:index - 1]]}
        return None
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)


def _run_one(command: str, path: str, stops: list[int]) -> tuple[int | None, str | None]:
    """(exit code, why the run failed), the reason None when it did not.
    The engine's output goes to standard error, so --json output is never
    mixed with it. Once standard error cannot be written, standard_error
    points it at the null device and the engine's output follows; nothing
    judged reads it. A command already running keeps the dead one, and if
    it dies of that, its run fails as any run does. The command gets its own process group, so a stop
    reaches every process it started, a wrapper's engine included; the
    terminal's Ctrl-C then reaches only this process, which passes it
    on."""
    # With no standard error at all (`2>&-`, pythonw) the engine writes to the null device. fileno() is
    # outside the try: a standard error with no descriptor is alternate's fault.
    out, err = (subprocess.DEVNULL, subprocess.DEVNULL) if sys.stderr is None else (sys.stderr.fileno(), None)
    try:
        process = subprocess.Popen(command, shell=True, stdout=out, stderr=err, start_new_session=POSIX,
                                   creationflags=0 if POSIX else subprocess.CREATE_NEW_PROCESS_GROUP)
    except OSError as error:  # the system would not start the shell, as when it is out of processes
        return None, f"the command could not be started ({_cause(error)})"
    code = _wait(process, stops)
    if code is None:
        return None, _stopped_reason(stops[0]) + _end_group(process, stops[0], stops)
    if code == 0 and POSIX and not _waited(process, lambda: bool(stops), SETTLE_S):
        # Left running, it would overlap the next run (UT Ants). SETTLE_S
        # lets a headless display finish tearing down first (DOOM Ants).
        # POSIX only: on Windows the group cannot be seen once the shell
        # has ended (_group_alive).
        if stops:
            return None, _stopped_reason(stops[0]) + _end_group(process, stops[0], stops)
        return None, "the command left processes running" + _end_group(process, signal.SIGTERM, stops)
    # A stop that came as the command exited is the reason, whatever else
    # the command did; after the last run, run_all's loop would not see it.
    # An exit of the command's own is kept beside it; a shell's 128 + N is
    # only the stop's echo. One in the instant left before run_all restores
    # the handlers is still missed (DOOM Ants: leave it).
    if stops:
        own = f"; the command had exited with code {code}" if 0 < code != 128 + stops[0] else ""
        return None, _stopped_reason(stops[0]) + own + _end_group(process, stops[0], stops)
    if code != 0:
        stuck = _end_group(process, signal.SIGTERM, stops)  # nothing left may write the file later
        return (None if code < 0 else code), _exit_reason(code) + stuck
    if not os.path.isfile(path):
        return None, f"the command wrote no file at {path}"
    return code, None


def _delete_failed_file(path: str) -> str:
    """Delete a failed run's file. Returns "" once it is gone or when none
    was written, or a clause saying it is still there, as on Windows while
    a process left behind holds it: DIR then holds a file no finished run
    names (§ 4.15)."""
    if not os.path.isfile(path):  # none was written; a directory there is not this run's to remove
        return ""
    try:
        os.remove(path)
    except OSError as error:
        return f"; its file {path} could not be deleted ({error.strerror or error}) and is still there"
    return ""


def _cause(error: OSError) -> str:
    """The system's words for `error`, and the file it names, if any: a
    missing /bin/sh or COMSPEC is then named."""
    cause = error.strerror or str(error)
    return f"{cause}: {os.fsdecode(error.filename)}" if error.filename is not None else cause


def _wait(process: subprocess.Popen, stops: list[int]) -> int | None:
    """The command's exit code, or None once a stop is recorded."""
    while (code := process.poll()) is None:
        if stops:
            return None
        time.sleep(POLL_S)
    return code


def _end_group(process: subprocess.Popen, signum: int, stops: list[int]) -> str:
    """Send `signum` to the command's processes, give them GRACE_S seconds
    to end, then kill them, and give that GRACE_S too. A further stop
    kills them at once. Returns "" once none is left, or a clause naming
    the group that would not die, as a process stuck in a GPU driver can
    (UT Ants), or the kill that could only end the shell."""
    seen = len(stops)
    _signal_group(process, signum)
    if not _waited(process, lambda: len(stops) > seen):
        partial = _signal_group(process, KILL)
        if not _waited(process, lambda: False):
            return f"; process group {process.pid} did not end after being killed" + partial
        return partial
    return ""


def _waited(process: subprocess.Popen, give_up, seconds: float = GRACE_S) -> bool:
    """True once the command's processes have all ended; False after
    `seconds`, or as soon as give_up() is true."""
    deadline = time.monotonic() + seconds
    while _group_alive(process):
        if give_up() or time.monotonic() >= deadline:
            return False
        time.sleep(POLL_S)
    return True


def _signal_group(process: subprocess.Popen, signum: int | None) -> str:
    """Send `signum` to the command's processes. "" but for a Windows kill
    that could end only cmd.exe: then a clause saying so."""
    if not POSIX:
        return _signal_windows_tree(process, signum)
    try:
        os.killpg(process.pid, signum)
    except (ProcessLookupError, PermissionError):  # none left, or none this process may signal: see _group_alive
        pass
    return ""


TASKKILL_FOUND_NONE = 128  # its exit code when the process has already ended


def _taskkill() -> str:
    """The system's own, by its whole path: a bare name would find one in
    the current folder first."""
    root = os.environ.get("SystemRoot")
    return os.path.join(root, "System32", "taskkill.exe") if root else "taskkill"


def _signal_windows_tree(process: subprocess.Popen, signum: int | None) -> str:
    """Windows has no signals to send a group (Vestige's review). A stop
    becomes CTRL_BREAK_EVENT, which reaches every process in the command's
    console process group; a kill becomes taskkill /T /F, which ends
    cmd.exe and every process it started that is still running. Both need
    cmd.exe alive: a process whose parent has exited is in no tree. If
    cmd.exe exits between poll() and taskkill, taskkill finds nothing:
    Popen's open handle keeps the id from being reused (DOOM Ants).
    taskkill is a process of its own, which the system may refuse to
    start, or not find; then only cmd.exe is ended, and the clause
    returned says so (Vestige)."""
    if process.poll() is not None:
        return ""
    if signum is KILL:
        try:
            code = subprocess.run([_taskkill(), "/PID", str(process.pid), "/T", "/F"], stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL, check=False).returncode
        except OSError as error:
            with contextlib.suppress(OSError):  # cmd.exe may have ended meanwhile
                process.kill()
            return (f"; taskkill could not be run ({_cause(error)}), so only cmd.exe was ended, "
                    "and what it started may still be running")
        if code not in (0, TASKKILL_FOUND_NONE):  # such as a process running as administrator
            return f"; taskkill ended with code {code}, so what the command started may still be running"
        return ""
    try:
        process.send_signal(signal.CTRL_BREAK_EVENT)
    except OSError:
        pass  # no console (a service, a scheduled task): the kill after GRACE_S ends it (UT Ants)
    return ""


def _group_alive(process: subprocess.Popen) -> bool:
    if process.poll() is None:  # poll also reaps the shell once it has ended
        return True
    if not POSIX:
        return False
    try:
        os.killpg(process.pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        # The group still has members, but none this process may signal.
        # On macOS that includes members that have ended and are not yet
        # collected, where Linux accepts the signal; once the system
        # collects them the answer is ProcessLookupError. They are not
        # gone, so the group is alive; each caller's wait has a deadline,
        # so this cannot hang (FLED-0038).
        pass
    return not _only_zombies(process.pid)


def _only_zombies(group: int) -> bool:
    """Whether Linux's /proc shows the group with no task still running: a
    parent that never collects orphans, as a container's first process may
    not, keeps its dead in the group for good. False where /proc cannot
    tell, as where it hides other users' processes, and on other systems.
    Two looks: one can miss a task started since its list was read."""
    if sys.platform != "linux" or _state_and_group("/proc/1/stat") is None:
        return False
    return _sees_only_zombies(group) and _sees_only_zombies(group)


def _sees_only_zombies(group: int) -> bool:
    seen = False
    try:
        processes = [name for name in os.listdir("/proc") if name.isdigit()]
    except OSError:
        return False
    for name in processes:
        state = _state_and_group(f"/proc/{name}/stat")
        if state is None or state[1] != group:
            continue
        seen = True
        # A main thread that has exited shows as a zombie while others run on.
        try:
            tasks = os.listdir(f"/proc/{name}/task")
        except OSError:  # it has just gone
            continue
        for task in tasks:
            found = _state_and_group(f"/proc/{name}/task/{task}/stat")
            if found is not None and found[0] not in (b"Z", b"X"):
                return False
    return seen


def _state_and_group(path: str) -> tuple[bytes, int] | None:
    """A /proc stat file's state and process group, which follow the name
    in brackets; None once the task has gone."""
    try:
        with open(path, "rb") as stream:
            fields = stream.read().rpartition(b")")[2].split()
        return fields[0], int(fields[2])
    except (OSError, IndexError, ValueError):
        return None


def _exit_reason(code: int) -> str:
    if code < 0:
        return f"the command was killed by signal {-code} ({_signal_name(-code)})"
    reason = f"the command exited with code {code}"
    if POSIX and 128 < code < 128 + signal.NSIG:  # how /bin/sh reports a killed command
        reason += f", as the shell reports a command killed by signal {code - 128} ({_signal_name(code - 128)})"
    elif SHELL_CODES.get(code):  # the shell's own words went to standard error, not into the reason
        reason += f", as the shell reports a command {SHELL_CODES[code]}"
    return reason


def _stopped_reason(signum: int) -> str:
    return f"alternate was stopped by {_signal_name(signum)} while it ran"


def _signal_name(signum: int) -> str:
    try:
        return signal.Signals(signum).name
    except ValueError:
        return f"signal {signum}"


def stopped_sentences(stopped: dict) -> list[str]:
    return [f"{stopped['run']} failed: {stopped['reason']}.", f"Its command was: {stopped['command']}"]
