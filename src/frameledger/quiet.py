"""`quiet`: is the GPU quiet enough to start a timed run?
(docs/specs/FLED-0001-run-file-format.md § 4.22)

Reads what include/frameledger_gpu.h reads (§ 4.6.1): each device's
gpu_busy_percent, ten times a second, and /proc's DRM clients once
before and once after. Linux with a driver giving both, as amdgpu does;
elsewhere no device is found, which is a setup error. Nothing here is
timed, so the /proc scans' cost does not matter.
"""

from __future__ import annotations

import os
import time
from decimal import ROUND_HALF_UP, Decimal
from typing import NamedTuple

import ledger

READ_NS = 100_000_000  # a reading every 100 ms
READINGS = 10  # a window: one second
NAMED_MOST = 5  # processes named in a sentence; the JSON lists all
DRI = "/dev/dri/"


class Machine:
    """Where `quiet` reads, and its clock. The real machine by default;
    tests give a fake tree and clock, as FLED_GPU_PROC and FLED_GPU_SYS
    do for the C helper."""

    def __init__(self, proc: str = "/proc", sys_root: str = "/sys"):
        self.proc = proc
        self.devices_dir = os.path.join(sys_root, "bus", "pci", "devices")

    def now_ns(self) -> int:
        return time.monotonic_ns()

    def sleep_until(self, ns: int) -> None:
        wait = ns - self.now_ns()
        if wait > 0:
            time.sleep(wait / 1e9)

    def suspended(self, pdev: str) -> bool:
        """Whether the kernel has powered the device down. amdgpu then
        refuses to read gpu_busy_percent, though the device is idle."""
        try:
            with open(os.path.join(self.devices_dir, pdev, "power", "runtime_status"), encoding="ascii") as f:
                return f.read().strip() == "suspended"
        except OSError:
            return False

    def busy(self, pdev: str) -> int | None:
        """The device's busy percent, or None when the read fails."""
        try:
            with open(os.path.join(self.devices_dir, pdev, "gpu_busy_percent"), encoding="ascii") as f:
                value = int(f.read().strip())
        except (OSError, ValueError):
            return None
        return value if 0 <= value <= 100 else None


class Client(NamedTuple):
    pid: int  # the lowest pid holding it, so a client several processes share goes to one, the same each time
    ns: int  # its GPU time: drm-engine-gfx plus drm-engine-compute


class Scan(NamedTuple):
    clients: dict[tuple[str, str], Client]  # by (drm-pdev, drm-client-id)
    unreadable: int  # processes whose open files could not be listed


def devices(machine: Machine, wanted: str | None) -> list[str]:
    """Each device with a gpu_busy_percent file, by drm-pdev, or the one
    `wanted` names. `wanted` is only compared, never used as a path."""
    try:
        names = sorted(os.listdir(machine.devices_dir))
    except OSError:
        names = []
    found = [n for n in names if os.path.isfile(os.path.join(machine.devices_dir, n, "gpu_busy_percent"))]
    if not found:
        raise ledger.LedgerError("no device gives gpu_busy_percent (amdgpu on Linux does), so the GPU cannot be "
                                 "read")
    if wanted is None:
        return found
    if wanted not in found:
        raise ledger.LedgerError(f"--device {wanted} names no device giving gpu_busy_percent; there are "
                                 f"{', '.join(found)}")
    return [wanted]


def _fields(text: str) -> dict[str, str]:
    fields = {}
    for line in text.splitlines():
        key, colon, value = line.partition(":")
        if colon:
            fields[key.strip()] = value.strip()
    return fields


def _ns(value: str | None) -> int:
    """An engine line's time, "N ns"; a missing or unreadable line is 0,
    as amdgpu leaves out an engine whose time is still 0."""
    try:
        return int((value or "0").split()[0])
    except (ValueError, IndexError):
        return 0


def scan(machine: Machine) -> Scan:
    """Every DRM client in /proc this user can read, each once."""
    clients: dict[tuple[str, str], Client] = {}
    unreadable = 0
    try:
        pids = sorted(int(n) for n in os.listdir(machine.proc) if n.isascii() and n.isdigit())
    except OSError:
        return Scan({}, 0)
    for pid in pids:
        folder = os.path.join(machine.proc, str(pid))
        try:
            fds = os.listdir(os.path.join(folder, "fd"))
        except PermissionError:
            unreadable += 1
            continue
        except OSError:  # it ended
            continue
        for fd in fds:
            try:
                if not os.readlink(os.path.join(folder, "fd", fd)).startswith(DRI):
                    continue
                with open(os.path.join(folder, "fdinfo", fd), encoding="ascii", errors="replace") as f:
                    fields = _fields(f.read())
            except OSError:
                continue
            ident, pdev = fields.get("drm-client-id"), fields.get("drm-pdev")
            if ident and pdev and (pdev, ident) not in clients:
                ns = _ns(fields.get("drm-engine-gfx")) + _ns(fields.get("drm-engine-compute"))
                clients[(pdev, ident)] = Client(pid, ns)
    return Scan(clients, unreadable)


def _name(machine: Machine, pid: int) -> str:
    try:
        with open(os.path.join(machine.proc, str(pid), "comm"), encoding="utf-8", errors="replace") as f:
            return f.read().rstrip("\n")
    except OSError:
        return "?"


def processes(machine: Machine, before: Scan, after: Scan, pdev: str) -> list[dict]:
    """The processes whose GPU time on `pdev` grew between the scans,
    highest first: each client counted under the process holding it at
    the end, a new one with its whole time, a shrunken one as 0."""
    grown: dict[int, int] = {}
    for key, client in after.clients.items():
        if key[0] != pdev:
            continue
        old = before.clients.get(key)
        growth = client.ns - (old.ns if old else 0)
        if growth > 0:
            grown[client.pid] = grown.get(client.pid, 0) + growth
    ranked = sorted(grown.items(), key=lambda item: (-item[1], item[0]))
    return [{"pid": pid, "name": _name(machine, pid), "gpu_ms": round(ns / 1e6, 3)} for pid, ns in ranked]


def _quiet(window: Decimal | None, limit: Decimal) -> bool:
    return window is not None and window <= limit


def _sample(machine: Machine, pdevs: list[str], seconds: int, limit: Decimal, wait_s: int) -> dict[str, list]:
    """Each device's window percents, exact. Reading k is due k × 100 ms
    after the start; a late one is taken at once and keeps its place.
    Stops after S + T windows, or at the first S quiet in a row."""
    start = machine.now_ns()
    windows: dict[str, list[Decimal | None]] = {pdev: [] for pdev in pdevs}
    for w in range(seconds + wait_s):
        readings: dict[str, list[int]] = {pdev: [] for pdev in pdevs}
        for i in range(READINGS):
            machine.sleep_until(start + (w * READINGS + i) * READ_NS)
            for pdev in pdevs:
                value = _reading(machine, pdev)
                if value is not None:
                    readings[pdev].append(value)
        for pdev, values in readings.items():
            windows[pdev].append(Decimal(sum(values)) / len(values) if values else None)
        if w + 1 >= seconds and all(_quiet(x, limit) for ws in windows.values() for x in ws[-seconds:]):
            break
    return windows


def _reading(machine: Machine, pdev: str) -> int | None:
    """One reading: a suspended device reads as 0, since it is idle. Its
    status is read first, and its busy file left alone: on a kernel where
    that read takes a runtime-PM reference, it would wake the device
    every 100 ms (UT Ants, Vestige). A read that fails because the device
    suspended in between is 0 too."""
    if machine.suspended(pdev):
        return 0
    value = machine.busy(pdev)
    if value is None and machine.suspended(pdev):
        return 0
    return value


def _shown(value: Decimal | None) -> float | None:
    """One place, half up, as the project rounds elsewhere."""
    return None if value is None else float(value.quantize(Decimal("0.1"), ROUND_HALF_UP))


def _shown_pct(value: Decimal) -> str:
    return f"{_shown(value):g}%"


def _limit(limit: Decimal) -> str:
    """The limit as a plain number: 1e1 as given is 10."""
    return f"{limit.normalize():f}%"


def _named(entries: list[dict]) -> str:
    named = ", ".join(f"{p['name']} (pid {p['pid']}) {p['gpu_ms']:.3f} ms" for p in entries[:NAMED_MOST])
    rest = len(entries) - NAMED_MOST
    return named + (f"; {rest} more process{'es' if rest > 1 else ''}" if rest > 0 else "")


class Judged(NamedTuple):
    """One device over the judged windows."""
    pdev: str
    windows: int  # how many were judged: S
    over: int  # windows above the limit
    unread: int  # windows with no reading
    highest: Decimal | None  # the highest judged window, None when none had a reading
    processes: list[dict]  # processes() for the device

    @property
    def quiet(self) -> bool:
        return not self.over and not self.unread


def quiet(seconds: int, limit: Decimal, wait_s: int, device: str | None, machine: Machine | None = None) -> dict:
    """{"verdict", "summary", "warnings", "result"}: pass when every
    device was quiet for `seconds` windows in a row (§ 4.22)."""
    machine = machine or Machine()
    pdevs = devices(machine, device)
    before = scan(machine)
    windows = _sample(machine, pdevs, seconds, limit, wait_s)
    after = scan(machine)
    waited = len(windows[pdevs[0]]) - seconds
    judged = [_judge(pdev, windows[pdev][-seconds:], limit, processes(machine, before, after, pdev))
              for pdev in pdevs]
    summary = [said for device_judged in judged for said in _sentences(device_judged, limit, after.unreadable)]
    passed = all(j.quiet for j in judged)
    if wait_s and passed and waited:
        summary.append(f"It waited {waited} s for {seconds} quiet seconds in a row.")
    elif wait_s and not passed:
        summary.append(f"It waited {wait_s} s, and the GPU was not quiet for {seconds} s in a row.")
    if any(j.over for j in judged):
        summary.append("A desktop whose compositor effects keep the GPU a little busy may need --max-gpu-busy "
                       "raised.")
    summary.append("The GPU was quiet." if passed else "The GPU was not quiet.")
    entries = [{"pdev": j.pdev, "quiet": j.quiet, "windows": [_shown(x) for x in windows[j.pdev]],
                "highest_pct": _shown(j.highest), "processes": j.processes} for j in judged]
    return {"verdict": "pass" if passed else "fail", "summary": summary, "warnings": [],
            "result": {"seconds": seconds, "max_gpu_busy": float(limit), "wait_s": wait_s, "waited_s": waited,
                       "unreadable_processes": after.unreadable, "devices": entries}}


def _judge(pdev: str, judged: list[Decimal | None], limit: Decimal, listed: list[dict]) -> Judged:
    known = [x for x in judged if x is not None]
    return Judged(pdev, len(judged), sum(x > limit for x in known), len(judged) - len(known),
                  max(known) if known else None, listed)


def _sentences(j: Judged, limit: Decimal, unreadable: int) -> list[str]:
    """What the text says of one device (§ 4.22, *What the text names*)."""
    top = f"; the highest was {_shown_pct(j.highest)}" if j.highest is not None else ""
    if j.quiet:
        said = [f"{j.pdev} was quiet: at most {_shown_pct(j.highest)} busy in each of the last {j.windows} "
                f"one-second windows, against {_limit(limit)}."]
    elif j.over:
        unread = f", and {j.unread} had no reading" if j.unread else ""
        said = [f"{j.pdev} was busy: {j.over} of the last {j.windows} one-second windows were above "
                f"{_limit(limit)}{unread}{top}."]
    else:
        said = [f"{j.pdev} could not be judged: {j.unread} of the last {j.windows} one-second windows had no "
                f"reading{top}."]
    near = j.highest is not None and j.highest > limit / 2
    if j.processes and (not j.quiet or near):
        said.append(f"Its GPU time since the first reading grew most in: {_named(j.processes)}.")
    elif j.over:
        hidden = (f"; it may be one of the {unreadable} {'process' if unreadable == 1 else 'processes'} of other "
                  "users or root that this user cannot read") if unreadable else ""
        said.append(f"No process this user can read used {j.pdev} in that time{hidden}.")
    return said
