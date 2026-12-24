"""`quiet` against a fake /proc, /sys and clock.

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-154 to
INV-157, the rules of § 4.22. The fake clock jumps to each reading's due
time, so a 15 s call takes no time, and a reading's busy percent is a
function of its index k, due k × 100 ms after the start.
"""

import contextlib
import io
import itertools
import json
import os
import sys
from decimal import Decimal
from pathlib import Path

import pytest
from test_gpu_helper import CARD, MS, OTHER_CARD, Tree, fdinfo

import cli
import ledger
import quiet

pytestmark = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the fake /proc uses Linux links")


class FakeMachine(quiet.Machine):
    """A Machine reading a test's Tree. Reading k of a device gives
    `percent(pdev, k)`, None a failed read; `on_read(k)` runs first, so
    files can change mid-call."""

    def __init__(self, tree: Tree, percent, on_read=None):
        super().__init__(str(tree.proc), str(tree.sys))
        self.percent = percent
        self.on_read = on_read
        self.ns = 0
        self.read_at: list[int] = []

    def now_ns(self) -> int:
        return self.ns

    def sleep_until(self, ns: int) -> None:
        self.ns = max(self.ns, ns)

    def busy(self, pdev: str):
        k = self.ns // quiet.READ_NS
        self.read_at.append(self.ns)
        if self.on_read:
            self.on_read(k)
        return self.percent(pdev, k)


class Machines:
    """A new Tree and FakeMachine in a folder of their own for each call."""

    def __init__(self, base: Path):
        self.base = base
        self.count = itertools.count()

    def __call__(self, percent, cards=(CARD,), on_read=None) -> tuple[Tree, FakeMachine]:
        folder = self.base / f"m{next(self.count)}"
        folder.mkdir()
        tree = Tree(folder)
        for card in cards:
            tree.busy(0, card)
        return tree, FakeMachine(tree, percent, on_read)


@pytest.fixture
def machines(tmp_path):
    return Machines(tmp_path)


def judge(m, seconds=15, limit=10, wait_s=0, device=None) -> dict:
    return quiet.quiet(seconds, Decimal(limit), wait_s, device, m)


def device(built: dict, pdev: str = CARD) -> dict:
    return next(d for d in built["result"]["devices"] if d["pdev"] == pdev)


def said(built: dict) -> str:
    return " ".join(built["summary"])


def test_windows_and_verdict(machines):
    _, m = machines(lambda pdev, k: 10)
    built = judge(m)
    assert built["verdict"] == "pass"
    assert device(built)["windows"] == [10.0] * 15
    assert m.read_at == [k * quiet.READ_NS for k in range(150)]  # the fixed schedule

    # One reading of 11 among ten: window 3's mean is 10.1, above 10.
    built = judge(machines(lambda pdev, k: 11 if k == 34 else 10)[1])
    assert built["verdict"] == "fail"
    assert device(built)["windows"][3] == 10.1
    assert f"{CARD} was busy: 1 of the last 15 one-second windows were above 10%" in said(built)

    # A window whose ten reads all fail is null, and not quiet.
    built = judge(machines(lambda pdev, k: None if 50 <= k < 60 else 0)[1])
    assert built["verdict"] == "fail"
    assert device(built)["windows"][5] is None
    assert f"{CARD} could not be judged: 1 of the last 15 one-second windows had no reading" in said(built)
    assert "compositor" not in said(built)  # no window was above the limit

    # Ten readings of 100 straddling windows 0 and 1: each window holds
    # five of them, so each is 50, and 50 passes where the highest
    # reading, 100, would not.
    def straddle(pdev, k):
        return 100 if 5 <= k < 15 else 0
    built = judge(machines(straddle)[1], limit=50)
    assert device(built)["windows"][:3] == [50.0, 50.0, 0.0]
    assert built["verdict"] == "pass"
    assert judge(machines(straddle)[1], limit=49)["verdict"] == "fail"


def test_late_reading_keeps_its_place(machines):
    """A reading taken late is taken at once, and the next is still due
    on the schedule fixed at the start."""
    _, m = machines(lambda pdev, k: 0)
    late = m.sleep_until

    def slow(ns):
        late(ns + (250 * MS if ns == 3 * quiet.READ_NS else 0))
    m.sleep_until = slow
    judge(m, seconds=1)
    assert m.read_at[:6] == [0, 100 * MS, 200 * MS, 550 * MS, 550 * MS, 550 * MS]
    assert m.read_at[6:] == [600 * MS, 700 * MS, 800 * MS, 900 * MS]


def test_wait(machines):
    def busy_then_idle(pdev, k):
        return 50 if k < 40 else 0
    _, m = machines(busy_then_idle)
    built = judge(m, seconds=3, wait_s=10)
    assert built["verdict"] == "pass"
    assert len(device(built)["windows"]) == 7
    assert built["result"]["waited_s"] == 4
    assert len(m.read_at) == 70  # nothing read past the pass
    assert "It waited 4 s for 3 quiet seconds in a row." in said(built)

    _, m = machines(busy_then_idle)
    built = judge(m, seconds=3, wait_s=2)
    assert built["verdict"] == "fail"
    assert len(device(built)["windows"]) == 5
    assert built["result"]["waited_s"] == 2

    # Quiet windows not in a row never pass: busy every other second.
    built = judge(machines(lambda pdev, k: 50 if (k // 10) % 2 else 0)[1], seconds=2, wait_s=8)
    assert built["verdict"] == "fail"
    assert len(device(built)["windows"]) == 10

    # A window with no reading is not quiet, so a wait goes on past it.
    built = judge(machines(lambda pdev, k: None if k < 30 else 0)[1], seconds=2, wait_s=5)
    assert built["verdict"] == "pass"
    assert built["result"]["waited_s"] == 3

    # Without a wait it reads exactly S windows.
    _, m = machines(lambda pdev, k: 0)
    assert judge(m, seconds=4)["result"]["waited_s"] == 0
    assert len(m.read_at) == 40


def test_a_wait_goes_on_while_any_device_is_busy(machines):
    """INV-154: the second device, busy for two seconds, holds the wait."""
    def second_busy(pdev, k):
        return 50 if pdev == CARD and k < 20 else 0
    built = judge(machines(second_busy, cards=(OTHER_CARD, CARD))[1], seconds=2, wait_s=10)
    assert built["verdict"] == "pass"
    assert built["result"]["waited_s"] == 2


def test_the_busy_file_as_the_machine_reads_it(tmp_path):
    """§ 4.22: a whole number from 0 to 100; anything else is a failed read."""
    tree = Tree(tmp_path)
    machine = quiet.Machine(str(tree.proc), str(tree.sys))
    for written, read in ((0, 0), (100, 100), (101, None), (-1, None), ("junk", None)):
        tree.busy(written)
        assert machine.busy(CARD) == read, written
    assert machine.busy(OTHER_CARD) is None  # no file


def test_processes(machines):
    tree, _ = machines(lambda pdev, k: 0)
    for pid, name in ((100, "kwin_wayland"), (150, "same_id"), (200, "game"), (300, "other"), (400, "shrinks"),
                      (500, "parent"), (600, "child")):
        tree.process(pid, 1, name)
    files = {
        100: tree.client(100, 5, fdinfo(1, 10)),
        150: tree.client(150, 5, fdinfo(2, 400, card=OTHER_CARD)),  # game's id, another device
        200: tree.client(200, 5, fdinfo(2, 0)),
        300: tree.client(300, 5, fdinfo(3, 0, card=OTHER_CARD)),
        400: tree.client(400, 5, fdinfo(4, 50)),
        500: tree.client(500, 5, fdinfo(5, 100)),
    }
    second = tree.client(200, 6, fdinfo(6, 0))  # game holds two clients

    def change(k):
        if k != 1:
            return
        files[100].write_text(fdinfo(1, 30), encoding="ascii")  # +20 ms
        files[200].write_text(fdinfo(2, 400, compute_ms=100), encoding="ascii")  # +500 ms
        second.write_text(fdinfo(6, 30), encoding="ascii")  # +30 ms, summed with it
        files[300].write_text(fdinfo(3, 900, card=OTHER_CARD), encoding="ascii")  # another device
        files[400].write_text(fdinfo(4, 40), encoding="ascii")  # shrank
        os.remove(tree.proc / "500" / "fd" / "5")  # client 5 handed to pid 600 at 300 ms
        tree.client(600, 7, fdinfo(5, 300))
        tree.process(700, 1, "new")
        tree.client(700, 3, fdinfo(7, 5))  # new since the start: its whole 5 ms

    m = FakeMachine(tree, lambda pdev, k: 50, change)
    built = judge(m, seconds=1)
    assert device(built)["processes"] == [
        {"pid": 200, "name": "game", "gpu_ms": 530.0},
        {"pid": 600, "name": "child", "gpu_ms": 200.0},
        {"pid": 100, "name": "kwin_wayland", "gpu_ms": 20.0},
        {"pid": 700, "name": "new", "gpu_ms": 5.0},
    ]
    assert ("Its GPU time since the first reading grew most in: game (pid 200) 530.000 ms, "
            "child (pid 600) 200.000 ms") in said(built)


def test_unreadable_processes_counted(machines):
    if os.geteuid() == 0:
        pytest.skip("root reads every process's files")
    tree, _ = machines(lambda pdev, k: 50)
    tree.process(800, 1, "root_owned")
    (tree.proc / "800" / "fd").chmod(0)
    try:
        built = judge(FakeMachine(tree, lambda pdev, k: 50), seconds=1)
    finally:
        (tree.proc / "800" / "fd").chmod(0o755)
    assert built["result"]["unreadable_processes"] == 1
    assert "it may be one of the 1 process of other users or root that this user cannot read" in said(built)


def test_named_when(machines):
    def with_process(highest):
        tree, _ = machines(lambda pdev, k: 0)
        tree.process(100, 1, "compositor")
        path = tree.client(100, 5, fdinfo(1, 10))

        def grow(k):
            if k == 1:
                path.write_text(fdinfo(1, 20), encoding="ascii")
        return judge(FakeMachine(tree, lambda pdev, k: highest if k < 10 else 0, grow), seconds=2)

    near = with_process(6)
    assert near["verdict"] == "pass"
    assert "Its GPU time since the first reading grew most in: compositor (pid 100) 10.000 ms." in said(near)
    clear = with_process(5)
    assert clear["verdict"] == "pass"
    assert "grew most" not in said(clear)
    assert device(clear)["processes"] == [{"pid": 100, "name": "compositor", "gpu_ms": 10.0}]  # the JSON lists it


def test_devices(machines):
    def busy_card(pdev, k):
        return 50 if pdev == CARD else 0
    _, m = machines(busy_card, cards=(CARD, OTHER_CARD))
    built = judge(m, seconds=2)
    assert built["verdict"] == "fail"
    assert [d["pdev"] for d in built["result"]["devices"]] == [OTHER_CARD, CARD]
    assert f"{CARD} was busy" in said(built)
    assert f"{OTHER_CARD} was quiet" in said(built)

    built = judge(machines(busy_card, cards=(CARD, OTHER_CARD))[1], seconds=2, device=OTHER_CARD)
    assert built["verdict"] == "pass"
    assert [d["pdev"] for d in built["result"]["devices"]] == [OTHER_CARD]

    with pytest.raises(ledger.LedgerError, match="--device card1 names no device"):
        judge(machines(busy_card)[1], device="card1")
    with pytest.raises(ledger.LedgerError, match="no device gives gpu_busy_percent"):
        judge(machines(busy_card, cards=())[1])


def test_no_device_through_the_cli(machines, monkeypatch):
    """No device is exit 3 with nothing on standard output, whatever card
    the machine running the test has."""
    _, m = machines(lambda pdev, k: 0, cards=())
    monkeypatch.setattr(quiet, "Machine", lambda: m)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        assert cli.main(["quiet", "--json"]) == cli.ERROR
    assert out.getvalue() == ""


def test_the_commands_own_defaults(machines, monkeypatch, capsys):
    """INV-154: 15 seconds, a limit of 10 and no wait, when no flag says."""
    _, m = machines(lambda pdev, k: 10)
    monkeypatch.setattr(quiet, "Machine", lambda: m)
    assert cli.main(["quiet", "--json"]) == 0
    result = json.loads(capsys.readouterr().out)["result"]
    assert (result["seconds"], result["max_gpu_busy"], result["wait_s"]) == (15, 10, 0)
    assert len(m.read_at) == 150


def test_suspended_device_is_idle(machines):
    """amdgpu refuses to read a device the kernel has powered down, which
    is idle: such a failed read is 0. Any other failed read is none."""
    tree, m = machines(lambda pdev, k: None, cards=(CARD, OTHER_CARD))
    status = tree.sys / "bus" / "pci" / "devices" / CARD / "power" / "runtime_status"
    status.parent.mkdir()
    status.write_text("suspended\n", encoding="ascii")
    asked = []
    percent = m.percent
    m.percent = lambda pdev, k: asked.append(pdev) or percent(pdev, k)
    built = judge(m, seconds=2)
    assert device(built)["windows"] == [0.0, 0.0]
    assert device(built, OTHER_CARD)["windows"] == [None, None]
    assert CARD not in asked  # its busy file is never read, which could wake it
    status.write_text("active\n", encoding="ascii")
    assert device(judge(machines(lambda pdev, k: None)[1], seconds=1))["windows"] == [None]


def test_a_device_suspended_during_a_read_is_idle(machines):
    """The kernel can power a device down between the check and the read."""
    tree, m = machines(lambda pdev, k: None)
    status = tree.sys / "bus" / "pci" / "devices" / CARD / "power" / "runtime_status"
    status.parent.mkdir()
    # Awake at each check, and powered down by the time the busy file is read.
    wait = m.sleep_until

    def wake(ns):
        wait(ns)
        status.write_text("active\n", encoding="ascii")
    m.sleep_until = wake
    m.on_read = lambda k: status.write_text("suspended\n", encoding="ascii")
    built = judge(m, seconds=1)
    assert device(built)["windows"] == [0.0]
    assert built["verdict"] == "pass"


def test_sentences(machines):
    """The limit as a plain number, values rounded half up, and a window
    above the limit and one with no reading counted apart."""
    def pattern(pdev, k):  # window 0: 10.25 from four readings; window 1: none
        return (10, 10, 10, 11)[k] if k < 4 else None if k < 20 else 0
    built = judge(machines(pattern)[1], seconds=3, limit=Decimal("1e1"))
    assert device(built)["windows"] == [10.3, None, 0.0]
    assert (f"{CARD} was busy: 1 of the last 3 one-second windows were above 10%, and 1 had no reading; "
            "the highest was 10.3%.") in said(built)


@pytest.mark.parametrize("flags", [["--seconds", "0"], ["--seconds", "3601"], ["--wait-s", "-1"],
                                   ["--wait-s", "86401"], ["--max-gpu-busy", "101"], ["--seconds", "1.5"],
                                   ["--device", "no-such-device"]])
def test_refusals_print_nothing(flags, machines, monkeypatch):
    """A bad flag, and a --device naming none, are exit 3 with nothing on
    standard output, on a machine with one idle device, so only the flag
    can be refused."""
    _, m = machines(lambda pdev, k: 0)
    monkeypatch.setattr(quiet, "Machine", lambda: m)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        assert cli.main(["quiet", "--seconds", "1", *flags, "--json"]) == cli.ERROR
    assert out.getvalue() == ""


def test_interrupt_is_exit_3(monkeypatch):
    def interrupted(*args):
        raise KeyboardInterrupt
    monkeypatch.setattr(quiet, "quiet", interrupted)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        assert cli.main(["quiet"]) == cli.ERROR
    assert out.getvalue() == ""
