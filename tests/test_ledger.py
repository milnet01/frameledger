"""ledger.read: one run file into a Run.

INV-3 and INV-4 compare both the Run, which every report is built from,
and the `report --json` output their clauses name.
"""

from pathlib import Path

import pytest

import cli
import ledger

FIXTURES = Path(__file__).parent / "fixtures"


def report_json(capsys, path):
    assert cli.main(["report", "--json", str(path)]) == 0
    return capsys.readouterr().out


def test_crlf_equals_lf(tmp_path, capsys):
    """INV-3: the same rows with LF and CRLF endings read the same."""
    # Both from the fixture's rows, whatever line ends a checkout gave it.
    rows = (FIXTURES / "small-run.csv").read_bytes().replace(b"\r\n", b"\n")
    lf, crlf = tmp_path / "small-run.csv", tmp_path / "small-run-crlf.csv"
    lf.write_bytes(rows)
    crlf.write_bytes(rows.replace(b"\n", b"\r\n"))
    assert b"\r" not in lf.read_bytes() and b"\r\n" in crlf.read_bytes()

    a, b = ledger.read(lf), ledger.read(crlf)
    assert a.breaches == [] and b.breaches == []
    assert a == b
    assert ("frame", "cpu_span") in b.frames[2]
    assert report_json(capsys, lf) == report_json(capsys, crlf)


def test_late_gpu_rows(capsys):
    """INV-4: rows join on (run_id, frame), whatever their order."""
    in_order = ledger.read(FIXTURES / "in-order.csv")
    late = ledger.read(FIXTURES / "gpu-late.csv")
    assert in_order.breaches == [] and late.breaches == []
    assert in_order.frames == late.frames
    assert late.frames[0][("frame", "gpu_span")].thousandths == 10_000
    assert late.frames[3][("gpu", "shadows")].thousandths == 7_000
    assert report_json(capsys, FIXTURES / "in-order.csv") == report_json(capsys, FIXTURES / "gpu-late.csv")


def test_values_are_exact():
    """Values are kept as integer thousandths, so the timeline sums exactly."""
    run = ledger.read(FIXTURES / "negative-gpu.csv")
    assert run.frames[0][("gpu", "shadows")].thousandths == -4
    assert run.frames[0][("frame", "wall")].thousandths == 16_000


def test_static_kept_as_written():
    run = ledger.read(FIXTURES / "small-run.csv")
    assert run.static == {"pipelines": {"draws": "1520", "primitives": "17436423623014656123"}}
    assert run.close == {"rows_dropped": 0, "frames": 3}


def test_unreadable_raises(tmp_path):
    with pytest.raises(ledger.LedgerError) as caught:
        ledger.read(tmp_path / "absent.csv")
    assert caught.value.path == str(tmp_path / "absent.csv")


def test_newer_schema_raises():
    """INV-2 at the reader: the error names the line and both versions."""
    with pytest.raises(ledger.LedgerError) as caught:
        ledger.read(FIXTURES / "schema-99.csv")
    assert caught.value.line == 1
    assert "schema 99" in str(caught.value) and "schema 1" in str(caught.value)


@pytest.mark.parametrize("notice", [
    ledger.Notice("forgiven_breach", "the row 'x' has a quote", 3, "row_quoting", count=3),
    ledger.Notice("negative_value", "gpu/x is negative", 5),
], ids=["counted, with a rule", "one"])
def test_a_notice_listed_under_another_name_keeps_its_rule_and_count(notice):
    """FLED-0105: scenes and variants list another command's warnings
    under a name of their own, through Notice.from_entry; the entry each
    then writes is the first's, renamed, its "(N more like it)" said once."""
    entry = notice.entry()
    renamed = ledger.Notice.from_entry(entry, f"scene: {entry['message']}").entry()
    assert renamed == {**entry, "message": f"scene: {entry['message']}"}
