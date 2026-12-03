"""The bench for alternating variants, `flags` to name them on a command
line, and `variant` to pick one variant's result. Used by
test_compare_variants and test_generated_frames.
"""

from alternate_bench import Bench


def flags(base: list[str], variants: dict[str, list[str]]) -> list[str]:
    args = ["--base", *base]
    for name, paths in variants.items():
        args += ["--variant", name, *paths]
    return args


def variant(out: dict, name: str) -> dict:
    return next(v for v in out["result"]["variants"] if v["name"] == name)


class VariantBench(Bench):
    """Bench with a base and variants a and b, all the same build."""

    def __init__(self, tmp_path):
        super().__init__(tmp_path)
        for name in ("base", "a", "b"):
            self.sources[name] = self.sources["old"]

    def args(self, *flags: str, sides=("base", "a", "b")) -> list[str]:
        args = ["alternate", "--out", str(self.out), "--runs", "3", *flags]
        for name in sides:
            args += ["--base" if name == "base" else "--variant", *([] if name == "base" else [name]),
                     self.command(name)]
        return args
