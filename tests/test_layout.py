"""The analyser's module rules from docs/design.md § The parts and
§ What may depend on what."""

import ast
import sys
from pathlib import Path

SRC = Path(__file__).parent.parent / "src" / "frameledger"
# The two entry points are run forms, not modules the others import.
MODULES = {p.stem for p in SRC.glob("*.py")} - {"__main__", "__init__"}

# Which analyser modules each may import. A module not listed may not
# exist yet; the test fails until it is given a row.
ALLOWED = {
    "quoting": set(),
    "ledger": {"quoting"},
    "stats": set(),
    "settling": set(),
    "trust": {"ledger", "stats", "quoting"},
    "run_report": {"trust", "stats", "ledger"},
    "floor_check": {"run_report", "trust", "ledger"},
    "generated": {"ledger"},
    "warmup": {"generated", "floor_check", "run_report", "ledger"},
    "compare": {"settling", "warmup", "generated", "floor_check", "run_report", "trust", "stats", "quoting", "ledger"},
    "bisecting": {"compare", "warmup", "floor_check", "run_report", "trust", "stats", "quoting", "ledger"},
    "budgeting": {"compare", "floor_check", "run_report", "trust", "stats", "quoting", "ledger"},
    "survey": {"generated", "floor_check", "run_report", "trust", "stats", "ledger"},
    "scenes": {"compare", "warmup", "run_report", "trust", "stats", "quoting", "ledger"},
    "pairing": {"baseline", "scenes", "settling", "compare", "run_report", "quoting", "ledger"},
    "variants": {"compare", "warmup", "run_report", "trust", "stats", "ledger"},
    "stepping": {"variants", "compare", "warmup", "run_report", "trust", "quoting", "ledger"},
    "alternate": {"ledger", "standard_error"},
    "baseline": {"quoting", "ledger"},
    "atomic": {"ledger"},
    "presentmon": {"atomic", "quoting", "ledger"},
    "expect": {"quoting", "ledger"},
    "kit": {"ledger"},
    "quiet": {"ledger"},
    "explain": {"floor_check", "run_report", "stats", "ledger"},
    "hitches": {"explain", "run_report", "ledger"},
    "schemas": {"ledger"},
    "strict": {"ledger", "stats", "quoting"},
    "render": set(),
    "standard_error": set(),
    "picture": {"render", "floor_check", "run_report", "stats", "ledger"},
    "selftest": MODULES - {"cli", "selftest", "render", "picture"},
    "cli": MODULES - {"cli"},
}


def imports_of(path):
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
    return names & MODULES


def test_no_module_shadows_the_standard_library():
    assert MODULES, "no analyser modules found"
    assert sorted(MODULES & set(sys.stdlib_module_names)) == []


def test_imports_run_one_way():
    for name in sorted(MODULES):
        assert name in ALLOWED, f"{name}.py has no row in ALLOWED"
        extra = imports_of(SRC / f"{name}.py") - ALLOWED[name]
        assert not extra, f"{name}.py imports {sorted(extra)}"
