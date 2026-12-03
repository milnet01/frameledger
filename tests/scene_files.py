"""Runs laid out in files and scenes for compare's scene tests: `run_text`
builds a run, `Files` writes sets of them, `by_scene` compares them by scene. Used
by test_compare_scenes, test_baseline, test_compare_variants and
test_plain_text.
"""

import json

import cli
from compare_runs import HEADER, alike


FRAMES = 120  # per segment: above § 4.10's 100, so a noisy wall can make a scene inconclusive


def run_text(scene: str, run_id: str, started: str, segments: dict, **header) -> str:
    """A run of `scene`: for each segment, FRAMES frames (or the count
    given with its rows, as (rows, frames)) carrying its rows. A row's
    key is (category, name), at depth 0, or (category, name, depth). The
    last frame has no wall, as in a real run."""
    fields = {**HEADER, "scene": scene, "run_id": run_id, "started_utc": started, **header}
    lines = [f"# frameledger {json.dumps(fields)}", "run_id,segment,frame,category,name,depth,value"]
    frames = [segment for segment, spec in segments.items()
              for _ in range(spec[1] if isinstance(spec, tuple) else FRAMES)]
    for number, segment in enumerate(frames):
        spec = segments[segment]
        for (category, name, *deeper), value in (spec[0] if isinstance(spec, tuple) else spec).items():
            if (category, name) == ("frame", "wall") and number == len(frames) - 1:
                continue
            lines.append(f"{run_id},{segment},{number},{category},{name},{deeper[0] if deeper else 0},{value:.3f}")
    lines.append(f'# frameledger-close {{"rows_dropped":0,"frames":{len(frames)}}}')
    return "\n".join(lines) + "\n"


class Files:
    """Run files written to tmp_path, each started a minute after the last
    unless its start is given."""

    def __init__(self, tmp_path):
        self.tmp_path, self.count = tmp_path, 0

    def write(self, text: str) -> str:
        self.count += 1
        path = self.tmp_path / f"run-{self.count:02d}.csv"
        path.write_text(text, encoding="utf-8")
        return str(path)

    def run(self, scene: str, segments: dict, minute: int | None = None, **header) -> str:
        minute = self.count if minute is None else minute
        return self.write(run_text(scene, f"r{self.count}", f"2026-11-04T12:{minute:02d}:00Z", segments,
                                   **header))

    def runs(self, scene: str, opaques: list, **header) -> list[str]:
        """One run in view:1 per value of `opaques`, the gpu/opaque median."""
        return [self.run(scene, {"view:1": alike(o)}, **header) for o in opaques]


def by_scene(capsys, old, new, *flags) -> tuple[int, dict]:
    code = cli.main(["compare", "--by-scene", "--old", *old, "--new", *new, *flags, "--json"])
    out = json.loads(capsys.readouterr().out)
    assert out["exit_code"] == code
    return code, out


def scene(out: dict, name: str) -> dict:
    return next(s for s in out["result"]["scenes"] if s["scene"] == name)
