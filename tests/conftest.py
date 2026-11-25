"""Shared by every test file."""

import traceback

import pytest

import cli


@pytest.fixture(autouse=True)
def no_analyser_fault(request, monkeypatch):
    """A test fails when cli.main met a bug in the analyser, whatever exit
    code it asserted: the fault gives 3, or 128 on a bisect command line,
    as a refusal does. A test of that handler is marked `fault`."""
    if request.node.get_closest_marker("fault"):
        yield
        return
    faults = []
    real = cli._print_fault

    def recorded() -> None:
        faults.append(traceback.format_exc())
        real()

    monkeypatch.setattr(cli, "_print_fault", recorded)
    yield
    assert not faults, f"cli.main met a fault in the analyser:\n{faults[0]}"
