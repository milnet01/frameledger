"""include/frameledger_gpu.h against a fake /proc and /sys.

Invariants from docs/specs/FLED-0001-run-file-format.md § 5: INV-152 and
INV-153, the rules of § 4.6.1. tests/writer/gpu_driver.c runs the calls
named on its command line, so files can change between two ticks of one
run; each build points FLED_GPU_PROC and FLED_GPU_SYS at this test's tree.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DRIVER = ROOT / "tests" / "writer" / "gpu_driver.c"
MS = 1_000_000  # nanoseconds
CARD = "0000:30:00.0"
OTHER_CARD = "0000:01:00.0"  # sorts first, so a pick by order reads it
UNSET = "finish 0 -1.000 - -1.000"  # the driver's sentinels, no output written

pytestmark = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the helper reads Linux's /proc")


def fdinfo(client_id: int, gfx_ms: int, compute_ms: int = 0, card: str = CARD) -> str:
    """A DRM file's fdinfo as amdgpu writes it: an engine line only once
    its time is above 0."""
    text = f"pos:\t0\ndrm-driver:\tamdgpu\ndrm-client-id:\t{client_id}\ndrm-pdev:\t{card}\n"
    for engine, ms in (("gfx", gfx_ms), ("compute", compute_ms)):
        if ms:
            text += f"drm-engine-{engine}:\t{ms * MS} ns\n"
    return text


class Tree:
    """A fake /proc and /sys under a test's tmp_path."""

    def __init__(self, base: Path):
        self.proc = base / "proc"
        self.sys = base / "sys"
        self.proc.mkdir()

    def stat(self, pid: int, parent: int, name: str) -> str:
        # A name holding ") (" misleads a parser that stops at the first ")".
        return f"{pid} ({name}) (x) S {parent} 1 1 0\n"

    def process(self, pid: int, parent: int, name: str) -> None:
        folder = self.proc / str(pid)
        (folder / "fd").mkdir(parents=True)
        (folder / "fdinfo").mkdir()
        (folder / "stat").write_text(self.stat(pid, parent, name), encoding="ascii")
        (folder / "comm").write_text(name.split(")")[0] + "\n", encoding="ascii")

    def client(self, pid: int, fd: int, text: str) -> Path:
        os.symlink("/dev/dri/renderD128", self.proc / str(pid) / "fd" / str(fd))
        path = self.proc / str(pid) / "fdinfo" / str(fd)
        path.write_text(text, encoding="ascii")
        return path

    def later(self, pid: int, parent: int, name: str, fd: int, text: str) -> list[str]:
        """Driver steps making a process with one client mid-run."""
        folder = self.proc / str(pid)
        return [f"mkdir:{folder}", f"mkdir:{folder / 'fd'}", f"mkdir:{folder / 'fdinfo'}",
                f"set:{folder / 'stat'}={self.stat(pid, parent, name)}", f"set:{folder / 'comm'}={name}\n",
                f"link:{folder / 'fd' / str(fd)}=/dev/dri/renderD128", f"set:{folder / 'fdinfo' / str(fd)}={text}"]

    def busy(self, percent: int, card: str = CARD) -> Path:
        path = self.sys / "bus" / "pci" / "devices" / card / "gpu_busy_percent"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{percent}\n", encoding="ascii")
        return path


def build(tmp_path: Path, tree: Tree, *defines: str) -> Path:
    compiler = shutil.which("cc") or shutil.which("gcc")
    assert compiler, "no C compiler, so the helper was NOT tested"
    binary = tmp_path / ("stub" if defines else "driver")
    subprocess.run([compiler, "-std=c99", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
                    f'-DFLED_GPU_PROC="{tree.proc}"', f'-DFLED_GPU_SYS="{tree.sys}"', *defines,
                    "-I", str(ROOT / "include"), str(DRIVER), "-o", str(binary)], check=True)
    return binary


def run(binary: Path, *steps: str) -> list[str]:
    return subprocess.run([str(binary), *steps], capture_output=True, text=True, check=True).stdout.splitlines()


def ticks(start_ms: int, stop_ms: int) -> list[str]:
    """A tick every 100 ms from start_ms, stop_ms not included."""
    return [f"tick:{t * MS}" for t in range(start_ms, stop_ms, 100)]


def finished(lines: list[str]) -> tuple[int, float, str, float]:
    word, bits, peak, name, ms = lines[-1].split()
    assert word == "finish"
    return int(bits), float(peak), name, float(ms)


@pytest.mark.parametrize("gfx_ms, compute_ms, want", [
    (200, 50, 35.0),  # busy 60 less own 25 (gfx 20 and compute 5)
    (850, 50, 0.0),  # own 90 above busy 60: clamped
])
def test_peak(tmp_path, gfx_ms, compute_ms, want):
    """INV-152. The run is script 50, its child cage 101 and grandchild
    engine 100; 200 is another program on CARD, 300 one on OTHER_CARD,
    whose busy file reads 100. The engine holds client 1 open twice."""
    tree = Tree(tmp_path)
    tree.process(50, 1, "run.sh")
    tree.process(101, 50, "cage")
    tree.process(100, 101, "engine) (x")
    tree.process(200, 1, "kwin_wayland")
    tree.process(300, 1, "elsewhere")
    own = tree.client(100, 3, fdinfo(1, 0))
    again = tree.client(100, 4, fdinfo(1, 0))
    cage = tree.client(101, 3, fdinfo(2, 0))
    other = tree.client(200, 3, fdinfo(3, 0))
    tree.client(300, 3, fdinfo(9, 500, card=OTHER_CARD))
    tree.busy(60)
    tree.busy(100, OTHER_CARD)
    out = run(build(tmp_path, tree), "start:0:50", *ticks(0, 1000),
              f"set:{own}={fdinfo(1, gfx_ms, compute_ms)}", f"set:{again}={fdinfo(1, gfx_ms, compute_ms)}",
              f"set:{cage}={fdinfo(2, 0)}", f"set:{other}={fdinfo(3, 300)}",
              f"tick:{1000 * MS}", f"finish:{1050 * MS}")
    assert out[0] == "start 1"
    assert finished(out) == (3, want, "kwin_wayland", 300.0)


def busiest_tree(tmp_path: Path) -> tuple[Tree, dict[str, Path]]:
    """The run is pid 100; 200 and 201 are other programs on CARD, each
    1000 ms of GPU time in before the start."""
    tree = Tree(tmp_path)
    tree.process(100, 1, "engine")
    tree.process(200, 1, "kwin_wayland")
    tree.process(201, 1, "Xwayland")
    files = {"own": tree.client(100, 3, fdinfo(1, 0)), "a": tree.client(200, 3, fdinfo(3, 1000)),
             "b": tree.client(201, 3, fdinfo(4, 1000)), "busy": tree.busy(0)}
    return tree, files


def test_busiest_and_no_reading(tmp_path):
    """INV-153."""
    tree, files = busiest_tree(tmp_path)
    binary = build(tmp_path, tree)
    grown = [f"set:{files['own']}={fdinfo(1, 500)}",  # the run's own grows most
             f"set:{files['a']}={fdinfo(3, 1030)}", f"set:{files['b']}={fdinfo(4, 1060, 20)}"]
    # Named by growth, not by whole time, and never the run's own.
    assert finished(run(binary, "start:0:100", *ticks(0, 1100), *grown, f"finish:{1100 * MS}")) == \
        (3, 0.0, "Xwayland", 80.0)

    # A process new since the start counts its whole time: 90 ms beats 80.
    late = tree.later(202, 1, "late", 3, fdinfo(5, 90))
    assert finished(run(binary, "start:0:100", *ticks(0, 1100), *grown, *late, f"finish:{1100 * MS}")) == \
        (3, 0.0, "late", 90.0)
    shutil.rmtree(tree.proc / "202")

    # No other growth: only the peak; the busiest outputs keep their sentinels.
    reset = [f"set:{files['a']}={fdinfo(3, 1000)}", f"set:{files['b']}={fdinfo(4, 1000)}"]
    assert run(binary, "start:0:100", *reset, *ticks(0, 1100), f"finish:{1100 * MS}")[-1] == \
        "finish 1 0.000 - -1.000"

    # No window closed: only the busiest; the peak keeps its sentinel.
    assert run(binary, "start:0:100", *grown, *ticks(0, 500), f"finish:{500 * MS}")[-1] == \
        "finish 2 -1.000 Xwayland 80.000"


def test_busy_read_at_most_every_100_ms(tmp_path):
    """INV-153: a busy file of 100 from 50 ms to 99 ms after a read is
    never read, so the window's mean is 0; a read on every tick, or at
    50 ms, gives a peak above 0. The read at exactly 100 ms sees 0."""
    tree, files = busiest_tree(tmp_path)
    out = run(build(tmp_path, tree), "start:0:100", "tick:0", f"set:{files['busy']}=100",
              f"tick:{50 * MS}", f"tick:{99 * MS}", f"set:{files['busy']}=0", *ticks(100, 1100),
              f"finish:{1100 * MS}")
    assert finished(out)[:2] == (1, 0.0)


def test_only_close_reads_own_time(tmp_path):
    """INV-153: fled_gpu_tick says when a window is due and closes none
    itself, so ticks alone set no peak; fled_gpu_close after them does."""
    tree, _ = busiest_tree(tmp_path)
    binary = build(tmp_path, tree)
    due = ["tick:0", *[f"due:{t * MS}" for t in range(100, 1200, 100)]]  # the first begins the window
    out = run(binary, "start:0:100", *due, f"finish:{1200 * MS}")
    assert out[1:-1] == ["due 0"] * 9 + ["due 1"] * 2
    assert out[-1] == UNSET
    assert finished(run(binary, "start:0:100", *due, f"tick:{1200 * MS}", f"finish:{1300 * MS}"))[:2] == (1, 0.0)


def test_device_and_highest_window(tmp_path):
    """INV-152: the run's clients have more GPU time on CARD, so its busy
    file is read, not OTHER_CARD's, which sorts first and reads 0; of three
    windows, 20, 60 and 30, the highest is kept."""
    tree = Tree(tmp_path)
    tree.process(100, 1, "engine")
    tree.client(100, 3, fdinfo(1, 5, card=OTHER_CARD))
    tree.client(100, 4, fdinfo(2, 50))
    tree.busy(0, OTHER_CARD)
    busy = tree.busy(20)
    out = run(build(tmp_path, tree), "start:0:100", *ticks(0, 1100), f"set:{busy}=60",
              *ticks(1100, 2100), f"set:{busy}=30", *ticks(2100, 3100), f"finish:{3100 * MS}")
    assert finished(out)[:2] == (1, 60.0)


def test_a_windows_peak_is_its_mean(tmp_path):
    """INV-152: the second window reads 0 nine times and then 100, so its
    mean is 10; its last reading alone would be 100."""
    tree, files = busiest_tree(tmp_path)
    out = run(build(tmp_path, tree), "start:0:100", *ticks(0, 2000), f"set:{files['busy']}=100",
              f"tick:{2000 * MS}", f"finish:{2000 * MS}")
    assert finished(out)[:2] == (1, 10.0)


def test_own_time_is_taken_off_one_window_at_a_time(tmp_path):
    """INV-152: the run keeps the GPU 50% busy in each of three windows, and
    another program adds 40 in the third."""
    tree, files = busiest_tree(tmp_path)
    tree.busy(50)
    steps = [*ticks(0, 1000), f"set:{files['own']}={fdinfo(1, 500)}", f"tick:{1000 * MS}",
             *ticks(1100, 2000), f"set:{files['own']}={fdinfo(1, 1000)}", f"tick:{2000 * MS}",
             f"set:{files['busy']}=90", *ticks(2100, 3000), f"set:{files['own']}={fdinfo(1, 1500)}",
             f"tick:{3000 * MS}"]
    out = run(build(tmp_path, tree), "start:0:100", *steps, f"finish:{3000 * MS}")
    assert finished(out)[:2] == (1, 40.0)


@pytest.mark.parametrize("closed", [0, 1])
def test_a_client_is_followed_past_a_closed_file(tmp_path, closed):
    """INV-152: the run holds one client in two files and closes one, either
    of them. Its 600 ms of work are still read, through the other."""
    tree = Tree(tmp_path)
    tree.process(100, 1, "engine")
    held = [tree.client(100, fd, fdinfo(1, 0)) for fd in (3, 4)]
    tree.busy(60)
    out = run(build(tmp_path, tree), "start:0:100", *ticks(0, 500), f"set:{held[closed]}=",
              f"set:{held[1 - closed]}={fdinfo(1, 600)}", *ticks(500, 1100), f"finish:{1100 * MS}")
    assert finished(out)[:2] == (1, 0.0)


def test_another_programs_clients_are_summed(tmp_path):
    """INV-153: the compositor holds two clients, one of them open twice. It
    grew 60 and 50 ms, so it is busier than the program that grew 80."""
    tree, files = busiest_tree(tmp_path)
    again = tree.client(200, 4, fdinfo(3, 1000))
    second = tree.client(200, 5, fdinfo(6, 1000))
    grown = [f"set:{files['a']}={fdinfo(3, 1060)}", f"set:{again}={fdinfo(3, 1060)}",
             f"set:{second}={fdinfo(6, 1050)}", f"set:{files['b']}={fdinfo(4, 1080)}"]
    out = run(build(tmp_path, tree), "start:0:100", *ticks(0, 1100), *grown, f"finish:{1100 * MS}")
    assert finished(out)[2:] == ("kwin_wayland", 110.0)


def test_more_clients_than_the_start_list_holds(tmp_path):
    """INV-153: with 513 other clients one is not in the 512 places of the
    start list, so its hour of GPU time is not growth. Two close before the
    finish, one of them inside the list, so the finish reaches that one."""
    tree = Tree(tmp_path)
    tree.process(100, 1, "engine")
    tree.client(100, 3, fdinfo(1, 0))
    tree.process(200, 1, "kwin_wayland")
    held = [tree.client(200, 3 + number, fdinfo(10 + number, 3_600_000)) for number in range(513)]
    tree.busy(0)
    out = run(build(tmp_path, tree), "start:0:100", *ticks(0, 1100), f"set:{held[0]}=", f"set:{held[1]}=",
              f"finish:{1100 * MS}")
    assert out[-1] == "finish 1 0.000 - -1.000"


def test_own_client_closing(tmp_path):
    """INV-152: an own client that closes mid-window, or whose file number
    is reused by another client, adds nothing; its share never goes below
    0, which would clamp the peak to 100. An own client with no engine
    line yet is still the run's own."""
    tree = Tree(tmp_path)
    tree.process(100, 1, "engine")
    own = tree.client(100, 3, fdinfo(1, 0))
    quiet = tree.client(100, 4, fdinfo(2, 0))
    tree.busy(60)
    binary = build(tmp_path, tree)
    grew = [f"set:{own}={fdinfo(1, 250)}", f"set:{quiet}={fdinfo(2, 100)}"]
    # Both grow over the first window: busy 60 less 35.
    assert finished(run(binary, "start:0:100", *ticks(0, 500), *grew, *ticks(500, 1100),
                        f"finish:{1100 * MS}"))[:2] == (1, 25.0)
    # The client closes, or its number is reused: nothing of it is read.
    for gone in (f"set:{own}=", f"set:{own}={fdinfo(7, 0)}"):
        out = run(binary, "start:0:100", *ticks(0, 500), gone, *ticks(500, 1100), f"finish:{1100 * MS}")
        assert finished(out)[:2] == (1, 60.0), gone


def test_whose_growth(tmp_path):
    """INV-153: a child of own_root started mid-run is another program's
    and can be named; a client handed to a new process counts only its
    growth since the start, under the process holding it at the finish."""
    tree, files = busiest_tree(tmp_path)
    binary = build(tmp_path, tree)
    child = tree.later(150, 100, "shader_cache", 3, fdinfo(6, 70))
    assert finished(run(binary, "start:0:100", *ticks(0, 1100), *child, f"finish:{1100 * MS}"))[1:] == \
        (0.0, "shader_cache", 70.0)
    shutil.rmtree(tree.proc / "150")
    handed = [*tree.later(205, 1, "heir", 3, fdinfo(3, 1030)), f"set:{files['a']}=",
              f"set:{files['b']}={fdinfo(4, 1020)}"]
    assert finished(run(binary, "start:0:100", *ticks(0, 1100), *handed, f"finish:{1100 * MS}"))[1:] == \
        (0.0, "heir", 30.0)


def test_no_reading(tmp_path):
    """INV-153: no busy file, no client of the run's, and the stub each
    give 0 from start and finish, and write no output."""
    tree, files = busiest_tree(tmp_path)
    grown = [f"set:{files['a']}={fdinfo(3, 1030)}"]
    files["busy"].unlink()
    binary = build(tmp_path, tree)
    assert run(binary, "start:0:100", *ticks(0, 1100), *grown, f"finish:{1100 * MS}") == ["start 0", UNSET]
    tree.busy(50)
    assert run(binary, "start:0:999", *ticks(0, 1100), *grown, f"finish:{1100 * MS}") == ["start 0", UNSET]
    stub = build(tmp_path, tree, "-DFLED_GPU_STUB")
    assert run(stub, "start:0:100", *ticks(0, 1100), *grown, f"finish:{1100 * MS}") == ["start 0", UNSET]


# The whole-codebase review of 2026-12-23.

def test_the_first_window_begins_after_the_scans(tmp_path):
    """INV-152: fled_gpu_start's scans take time of their own. A window
    begun before them spreads the readings of the time after over both, so
    the run's own work read as another program's."""
    tree = Tree(tmp_path)
    tree.process(100, 1, "engine")
    own = tree.client(100, 3, fdinfo(1, 0))
    tree.busy(95)
    out = run(build(tmp_path, tree), "start:0:100", f"set:{own}={fdinfo(1, 50)}", *ticks(300, 1300),
              f"set:{own}={fdinfo(1, 1000)}", f"tick:{1300 * MS}", f"finish:{1300 * MS}")
    assert finished(out)[:2] == (1, 0.0)


def test_zero_is_this_process_alone(tmp_path):
    """INV-152: with own_root 0, a child of this process is another program."""
    tree = Tree(tmp_path)
    tree.process(1000000, 1, "engine")
    tree.client(1000000, 3, fdinfo(1, 0))
    child = tree.proc / "2000000"
    tree.process(2000000, 1, "shader_cache")
    grown = tree.client(2000000, 3, fdinfo(2, 0))
    tree.busy(90)
    steps = ["start:0:0", *ticks(0, 1000), f"set:{grown}={fdinfo(2, 400)}", f"tick:{1000 * MS}", f"finish:{1000 * MS}"]
    # The shell's pid is the driver's after exec, so it names the engine's folder by it.
    script = f'mv {tree.proc}/1000000 {tree.proc}/$$ && echo "2000000 (x) S $$ 1 1 0" > {child}/stat && exec "$@"'
    out = subprocess.run(["sh", "-c", script, "sh", str(build(tmp_path, tree)), *steps], capture_output=True,
                         text=True, check=True).stdout.splitlines()
    assert finished(out) == (3, 90.0, "shader_cache", 400.0)


def test_many_files_of_one_client_leave_room(tmp_path):
    """INV-152: a compositor may hold one client open in as many files as are
    followed. The engine's own client still finds a place; with more
    clients than places, start gives no reading."""
    tree = Tree(tmp_path)
    tree.process(50, 1, "run.sh")
    tree.process(100, 50, "engine")
    held = [tree.client(100, fd, fdinfo(1, 0)) for fd in range(3, 40)]
    engine = tree.client(100, 40, fdinfo(2, 0))
    busy = tree.busy(97)
    binary = build(tmp_path, tree)
    out = run(binary, "start:0:50", *ticks(0, 1000), f"set:{engine}={fdinfo(2, 970)}", f"tick:{1000 * MS}",
              f"finish:{1000 * MS}")
    assert finished(out)[:2] == (1, 0.0)
    for number, path in enumerate(held):
        path.write_text(fdinfo(10 + number, 0), encoding="ascii")
    assert busy.exists() and run(binary, "start:0:50")[0] == "start 0"


def test_no_descriptor_left_at_a_close(tmp_path):
    """INV-152: with none left, the run's own time cannot be read. The window
    stays open for the next call, never closed as if the run did nothing."""
    tree = Tree(tmp_path)
    tree.process(100, 1, "engine")
    own = tree.client(100, 3, fdinfo(1, 0))
    tree.busy(60)
    out = run(build(tmp_path, tree), "start:0:100", *ticks(0, 1000), f"set:{own}={fdinfo(1, 660)}", "files:0",
              f"tick:{1000 * MS}", "files:64", f"tick:{1100 * MS}", f"finish:{1100 * MS}")
    assert finished(out)[:2] == (1, 0.0)


def test_no_descriptor_left_in_a_starting_scan(tmp_path):
    """INV-153: another program the second scan could not read has a time at
    the start that is unknown, so none of it is growth. One of the run's
    own missed by the first scan gives no reading."""
    tree = Tree(tmp_path)
    tree.process(100, 1, "engine")
    tree.client(100, 3, fdinfo(1, 0))
    tree.process(200, 1, "kwin_wayland")
    tree.client(200, 3, fdinfo(2, 3600))
    tree.busy(0)
    # Each scan opens /proc and then two processes: calls 0 to 2, and 3 to 5.
    for first, count, started, bits in ((4, 2, "start 1", 0), (2, 1, "start 0", 0)):
        out = run(build(tmp_path, tree, f"-DFAIL_FROM={first}", f"-DFAIL_COUNT={count}"), "start:0:100",
                  f"finish:{100 * MS}")
        assert (out[0], finished(out)[0]) == (started, bits)
