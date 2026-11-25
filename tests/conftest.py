"""Shared by every test file."""

import traceback

import pytest

import cli


@pytest.fixture(autouse=True)
def no_analyser_fault(request, monkeypatch):
    """A test fails when cli.main met a bug in the analyser, whatever exit
    code it asserted. A bug exits as a refusal does, so the code alone
    cannot tell them apart. A test that causes a bug on purpose is marked
    `fault`; any other reports an error at teardown.

    It sees only cli.main called inside pytest's own process. A test that
    runs the analyser as a program checks its standard error itself."""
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
