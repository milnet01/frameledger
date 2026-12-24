"""Phase workloads (FLED-0137): a bake's phases timed as frames, a
segment kind a phase and a frame a repeat of it, judged by the best
repeat with :min.

Invariants INV-146 to INV-149 from docs/specs/FLED-0001-run-file-format.md
§ 5, the rules of § 4.10's `:min` and step 3, and § 4.11's
`--statistic min`. Each run is built here as text.
"""

import json

import cli
import ledger
from alternate_bench import Bench, analyser
from baseline_runs import write_baseline

HEADER = {"schema": 1, "engine": "bake", "tool": {"name": "by-hand", "version": "1"}, "build_type": "release",
          "commit": "abc1234", "dirty": False, "device": "GPU", "renderer": "GPU", "driver": "1.0",
          "api": "vulkan-1.3", "resolution": [1920, 1080], "render_scale": 1.0, "vsync": False,
          "pipelined": False, "display": "offscreen", "scene": "deck",
          "inputs": [{"name": "deck.map", "hash": "sha256:" + "a" * 64, "bytes": 1024}]}
PHASES = {"name": 2000.0, "shadow-mask": 5000.0, "lighting": 12000.0}
SPREAD = (1.0, 1.01, 1.02, 1.03, 1.05)  # each phase's repeats over its best: the median is 1.02 times it


def repeats(best: float, first: float | None = None, turn: int = 0) -> list[float]:
    """Five repeats, the best `best`; `first` replaces the best repeat.
    The best is repeat `turn` (counted round), so no rule taking the
    first repeat passes for the min."""
    times = [best * share for share in SPREAD]
    times[0] = best if first is None else first
    return times[-turn % len(times):] + times[:-turn % len(times)]


def run_text(run_id: str, phases: dict[str, list[float]], started: int, long_view: int = 0) -> str:
    """One run: each phase's repeats as frames of its kind, frame/wall and
    frame/cpu_span the repeat's time and cpu/bake the same; then
    `long_view` frames of view:1 at 10 ms."""
    header = {**HEADER, "run_id": run_id, "started_utc": f"2026-12-15T12:{started:02d}:00Z"}
    lines = ["# frameledger " + json.dumps(header, separators=(",", ":")), ledger.COLUMNS]
    frame = 0
    for phase, times in phases.items():
        for time in times:
            lines += [f"{run_id},{phase}:1,{frame},{category},{name},0,{time:.3f}"
                      for category, name in (("frame", "wall"), ("frame", "cpu_span"), ("cpu", "bake"))]
            frame += 1
    for _ in range(long_view):
        lines += [f"{run_id},view:1,{frame},frame,{name},0,10.000" for name in ("wall", "cpu_span")]
        frame += 1
    lines.append(f'# frameledger-close {{"rows_dropped":0,"frames":{frame}}}')
    return "\n".join(lines) + "\n"


def phase_set(tmp_path, side: str, scales=(1.0, 1.0, 1.0), phase: str = "shadow-mask", firsts=(None, None, None),
              long_view: int = 0) -> list[str]:
    """Three runs of PHASES, run i's best repeats i ms above PHASES', its
    `phase` scaled by scales[i] and its best repeat there firsts[i]."""
    paths = []
    for i, (scale, first) in enumerate(zip(scales, firsts, strict=True)):
        phases = {name: repeats((best + i) * (scale if name == phase else 1.0), first if name == phase else None,
                                turn=2 * i + 1)
                  for name, best in PHASES.items()}
        path = tmp_path / f"{side}{i + 1}.csv"
        started = 2 * i + (side != "old")
        path.write_text(run_text(f"{side}{i + 1}", phases, started, long_view), encoding="utf-8")
        paths.append(str(path))
    return paths


def run(capsys, *args: str, json_out: bool = True) -> tuple[int, dict | str]:
    code = cli.main([*args, "--json"] if json_out else list(args))
    out = capsys.readouterr().out
    return code, json.loads(out) if json_out else out


def entry(out: dict, kind: str, statistic: str = "min", name: str = "wall") -> dict:
    return next(m for m in out["result"]["measures"]
                if (m["segment_kind"], m["name"], m["statistic"]) == (kind, name, statistic))


def min_entries(value) -> list[dict]:
    """Every shadow-mask frame/wall min entry anywhere in a result."""
    if isinstance(value, dict):
        own = [value] if (value.get("statistic"), value.get("segment_kind"), value.get("name")) == \
            ("min", "shadow-mask", "wall") else []
        return own + [e for v in value.values() for e in min_entries(v)]
    if isinstance(value, list):
        return [e for v in value for e in min_entries(v)]
    return []


def statistics(value) -> set[str]:
    """Every `statistic` anywhere in a result."""
    if isinstance(value, dict):
        own = {value["statistic"]} if isinstance(value.get("statistic"), str) else set()
        return own.union(*map(statistics, value.values()))
    if isinstance(value, list):
        return set().union(*map(statistics, value))
    return set()


# INV-146 ------------------------------------------------------------------

def test_min_is_the_best_repeat(capsys, tmp_path):
    old = phase_set(tmp_path, "old")
    new = phase_set(tmp_path, "new", scales=(0.9, 0.9, 0.9))
    code, out = run(capsys, "compare", "--old", *old, "--new", *new, "--measure", "frame/wall:min")
    assert code == 0
    shadow = entry(out, "shadow-mask")
    assert shadow["suffixed"]  # named with a suffix (§ 4.10)
    assert (shadow["old"], shadow["old_centre"], shadow["verdict"]) == ([5000.0, 5001.0, 5002.0], 5001.0, "faster")
    assert shadow["old_medians"] == [5100.0, 5101.02, 5102.04]  # each run's median, 1.02 times its best
    assert shadow["new_medians"] == [4590.0, 4590.918, 4591.836]  # the new set's, at 0.9
    assert entry(out, "lighting")["verdict"] == "unchanged"
    assert statistics(out) == {"min"}

    code, text = run(capsys, "compare", "--old", *old, "--new", *new, "--measure", "frame/wall:min", json_out=False)
    assert "shadow-mask: frame/wall min" in text
    assert "5000.000 (median 5100.000)" in text  # each run's values, its median beside its min

    code, out = run(capsys, "compare", "--old", *old, "--new", *new)
    assert "min" not in statistics(out)  # only a suffix asks for it


def test_min_in_every_mode(capsys, tmp_path):
    """:min reaches --by-scene, variants, a baseline, alternate and bisect."""
    old = phase_set(tmp_path, "old")
    new = phase_set(tmp_path, "new", scales=(0.9, 0.9, 0.9))
    asked = ["--measure", "frame/wall:min"]
    baseline = write_baseline(tmp_path / "base.txt", old)
    for args in (["--by-scene", "--old", *old, "--new", *new], ["--base", *old, "--variant", "v", *new],
                 ["--baseline", baseline, "--new", *new]):
        code, out = run(capsys, "compare", *args, *asked)
        assert code == 0, args
        assert statistics(out) == {"min"}, args
        entries = min_entries(out)
        assert entries and all(e["old_centre"] == 5001.0 for e in entries), args  # the best repeats' median

    bench = Bench(tmp_path)
    done = analyser(bench.args("--measure", "gpu/opaque:min", "--json"))
    assert statistics(json.loads(done.stdout)) == {"min"}

    # The best repeats differ by 10% and the medians not at all, so only the min tells good from bad.
    good = phase_set(tmp_path, "good", firsts=(4500.0, 4501.0, 4502.0))
    bad = phase_set(tmp_path, "bad", firsts=(5000.0, 5001.0, 5002.0))
    bisect = ["bisect", "--measure", "frame/wall", "--kind", "shadow-mask", "--good", *good, "--bad", *bad]
    assert run(capsys, *bisect, "--statistic", "min", "--tested", *bad)[0] == 1  # bad
    code, out = run(capsys, *bisect, "--statistic", "min", "--tested", *good)
    assert code == 0
    assert out["result"]["measure"]["statistic"] == "min"
    assert run(capsys, *bisect, "--tested", *bad)[0] == 128  # the median cannot tell them apart


def test_min_refusals(capsys, tmp_path):
    old, new = phase_set(tmp_path, "old"), phase_set(tmp_path, "new")
    assert cli.main(["compare", "--old", *old, "--new", *new, "--measure", "mem/m:min"]) == 3
    assert "a mem measure is judged by its median, so it has no min" in capsys.readouterr().err
    assert cli.main(["bisect", "--measure", "mem/m", "--kind", "x", "--statistic", "min",
                     "--tested", *old, "--good", *old, "--bad", *new]) == 128  # bisect's stop
    assert "--statistic min is not for a mem measure" in capsys.readouterr().err
    # A budget's statistic stays median or p99: min would need budget schema 2.
    budget = tmp_path / "budget.csv"
    budget.write_text('# frameledger-budget {"schema":1}\ncategory,name,kind,depth,statistic,limit_ms\n'
                      "cpu,bake,lighting,,min,20000.000\n", encoding="utf-8")
    assert cli.main(["budget", old[0], "--budgets", str(budget)]) == 3
    assert "statistic 'min' must be median or p99" in capsys.readouterr().out


# INV-147 ------------------------------------------------------------------

def test_every_kind_short_is_judged(capsys, tmp_path):
    """Every kind under 100 frames: a noisy frame/wall makes the compare
    inconclusive. Beside a long kind, a short one is skipped as before."""
    old = phase_set(tmp_path, "old")
    new = phase_set(tmp_path, "new", scales=(0.9, 1.1, 1.0), phase="lighting")
    code, out = run(capsys, "compare", "--old", *old, "--new", *new)
    assert code == 2
    assert "The compare is inconclusive: frame/wall median in lighting segments moved" in " ".join(out["summary"])
    assert any(s.startswith("Every segment kind is short: some run has fewer than 100 frame/wall values in "
                            "lighting, name, shadow-mask segments, so none is skipped") for s in out["summary"])
    code, out = run(capsys, "compare", "--by-scene", "--old", *old, "--new", *new)
    assert code == 2  # its one scene is inconclusive

    old = phase_set(tmp_path, "old", long_view=150)
    new = phase_set(tmp_path, "new", scales=(0.9, 1.1, 1.0), phase="lighting", long_view=150)
    code, out = run(capsys, "compare", "--old", *old, "--new", *new)
    assert code == 0
    assert entry(out, "lighting", "median")["verdict"] == "noisy"
    assert any(s.startswith("Some run has fewer than 100 frame/wall values in lighting, name, shadow-mask "
                            "segments, so a noisy frame time there cannot") for s in out["summary"])


# INV-148 ------------------------------------------------------------------

def test_step_3_follows_the_kept_statistic(capsys, tmp_path):
    """The new runs' best lighting repeat scatters and their medians do
    not: step 3 judges frame/wall:min when only it is kept, the median
    when both are, and never a pass's min."""
    old = phase_set(tmp_path, "old", phase="lighting", firsts=(12000.0, 12001.0, 12002.0))
    new = phase_set(tmp_path, "new", phase="lighting", firsts=(10800.0, 11800.0, 12000.0))
    code, out = run(capsys, "compare", "--old", *old, "--new", *new, "--measure", "frame/wall:min")
    assert code == 2
    assert "The compare is inconclusive: frame/wall min in lighting segments moved" in " ".join(out["summary"])
    outliers = [w["message"] for w in out["warnings"] if w["code"] == "outlier_run"]
    assert len(outliers) == 1 and outliers[0].startswith("new-1")  # outlier_run follows the min
    code, out = run(capsys, "compare", "--old", *old, "--new", *new,
                    "--measure", "frame/wall", "--measure", "frame/wall:min")
    assert code == 0
    assert entry(out, "lighting")["verdict"] == "noisy"
    assert entry(out, "lighting", "median")["verdict"] == "unchanged"
    code, out = run(capsys, "compare", "--old", *old, "--new", *new, "--measure", "cpu/bake:min")
    assert code == 0
    assert entry(out, "lighting", name="bake")["verdict"] == "noisy"


# INV-149 ------------------------------------------------------------------

def test_min_far_below_median_warns(capsys, tmp_path):
    """A run whose min is under half its own median warns, once per run;
    a base run's warning is given once under variants."""
    old = phase_set(tmp_path, "old", phase="lighting", firsts=(5000.0, None, None))
    new = phase_set(tmp_path, "new")
    code, out = run(capsys, "compare", "--old", *old, "--new", *new, "--measure", "frame/wall:min")
    warned = [w for w in out["warnings"] if w["code"] == "min_far_below_median"]
    assert [w["message"] for w in warned] == [
        "old-1 has a frame/wall min in lighting segments of 5000.000 ms, under half its own median of "
        "12240.000 ms, so a repeat may have skipped its work"]
    code, out = run(capsys, "compare", "--old", *old, "--new", *new, "--measure", "frame/wall")
    assert not [w for w in out["warnings"] if w["code"] == "min_far_below_median"]  # only where min is judged
    half = phase_set(tmp_path, "half", phase="lighting", firsts=(6120.0, None, None))  # exactly half of 12240
    code, out = run(capsys, "compare", "--old", *half, "--new", *new, "--measure", "frame/wall:min")
    assert not [w for w in out["warnings"] if w["code"] == "min_far_below_median"]  # under half, not at it

    code, out = run(capsys, "compare", "--base", *old, "--variant", "a", *new, "--variant", "b", *new,
                    "--measure", "frame/wall:min")
    assert [w["code"] for w in out["warnings"]].count("min_far_below_median") == 1
