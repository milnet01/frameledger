"""Runs for the trust warnings: the passing fixture, `with_header` to
change its header, `run` to give it to a command, and `trust` to keep
the trust warnings of the result. Used by test_trust and
test_machine_state.
"""

import json
from pathlib import Path

import cli


FIXTURES = Path(__file__).parent / "fixtures"


PASSING = (FIXTURES / "passing-run.csv").read_text(encoding="utf-8")


TRUST = {"debug_build", "sanitizer_build", "software_renderer", "cpu_load", "gpu_load", "on_battery",
         "throttled", "settling_short", "too_few_frames", "cut_in_stretch"}


def with_header(text, **changes):
    """text with its header's fields changed; a value of None removes one."""
    first, rest = text.split("\n", 1)
    header = json.loads(first.removeprefix("# frameledger "))
    for name, value in changes.items():
        if value is None:
            header.pop(name, None)
        else:
            header[name] = value
    return f"# frameledger {json.dumps(header)}\n{rest}"


def run(capsys, tmp_path, command, text):
    path = tmp_path / "run.csv"
    path.write_text(text, encoding="utf-8")
    args = [command, "--json", str(path)] + (["--fps", "60"] if command == "floor" else [])
    code = cli.main(args)
    out = json.loads(capsys.readouterr().out)
    assert out["exit_code"] == code
    return out


def trust(out):
    return [w for w in out["warnings"] if w["code"] in TRUST]
