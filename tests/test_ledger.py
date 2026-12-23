"""ledger.read: one run file into a Run.

INV-3 and INV-4 compare both the Run, which every report is built from,
and the `report --json` output their clauses name.
"""

import json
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


EXT, GENERATED = "r1,view:1,{},ext.a,lag,0,{}", "r1,view:1,{},event,generated,0,{}"
CPU, WALL = "r1,view:1,{},cpu,scene,0,{}", "r1,view:1,{},frame,wall,0,{}"
# Row lines put after rows that prove their kinds and segment: one edge each
# of what _usual_row must still check.
AFTER_PROOF = {
    "a value of two places": [CPU.format(3, "1.00")],
    "a value with an underscore": [CPU.format(3, "1_0.000")],
    "a value in Arabic digits": [CPU.format(3, "\N{ARABIC-INDIC DIGIT ONE}.000")],
    "a value after a space": [CPU.format(3, " 1.000")],
    "a value of 21 digits": [CPU.format(3, "0" * 20 + "1.000")],
    "no value": [CPU.format(3, "")],
    "the largest value": [CPU.format(3, "999999999.999")],
    "a value at the limit": [CPU.format(3, "1000000000.000")],
    "a negative time": [CPU.format(3, "-0.001"), CPU.format(4, "-0.001")],
    "minus zero": [CPU.format(3, "-0.000")],
    "a zero wall": [WALL.format(3, "0.000")],
    "a negative wall": [WALL.format(3, "-1.000")],
    "the smallest wall": [WALL.format(3, "0.001")],
    "negatives where they are allowed": [EXT.format(3, "1.000"), EXT.format(4, "-1.000"),
                                         EXT.format(5, "-999999999.999"), EXT.format(6, "-1000000000.000")],
    "a generated mark not 1.000": [GENERATED.format(3, "1.000"), GENERATED.format(4, "1.001"),
                                   GENERATED.format(5, "0.999")],
    "an unknown frame name": ["r1,view:1,3,frame,odd,0,1.000", "r1,view:1,4,frame,odd,0,1.000"],
    "a negative frame": [CPU.format(-1, "1.000")],
    "a frame with an underscore": [CPU.format("1_0", "1.000")],
    "a frame in Arabic digits": [CPU.format("\N{ARABIC-INDIC DIGIT THREE}", "1.000")],
    "a frame of 21 digits": [CPU.format("0" * 20 + "3", "1.000")],
    "no frame": [CPU.format("", "1.000")],
    "one frame written two ways": [CPU.format("3", "1.000"), WALL.format("03", "1.000"), CPU.format("003", "1.000")],
    "a duplicate": [CPU.format(2, "1.000")],
    "a duplicate at once": [CPU.format(3, "1.000"), CPU.format(3, "1.000")],
    "a bad value on a new frame": [CPU.format(3, "x"), CPU.format(5, "1.000")],
    "another run_id": ["r2,view:1,3,cpu,scene,0,1.000"],
    "a new segment": ["r1,view:2,3,cpu,scene,0,1.000", "r1,view:2,4,cpu,scene,0,1.000"],
    "a segment with no colon": ["r1,view,3,cpu,scene,0,1.000", "r1,view,4,cpu,scene,0,1.000"],
    "a control character": ["r1,view:\x01,3,cpu,scene,0,1.000", "r1,view:\x01,4,cpu,scene,0,1.000"],
    "a quoted segment": ['r1,"view:1",3,cpu,scene,0,1.000', 'r1,"view:1",4,cpu,scene,0,1.000'],
    "a quote in a segment": ['r1,view:"1,3,cpu,scene,0,1.000', 'r1,view:"1,4,cpu,scene,0,1.000'],
    "a quoted kind": ['r1,view:1,3,cpu,"scene",0,1.000', 'r1,view:1,4,cpu,"scene",0,1.000'],
    "another depth": ["r1,view:1,3,cpu,scene,1,1.000", "r1,view:1,4,cpu,scene,01,1.000"],
    "too few fields": ["r1,view:1,3", "r1,view:1,3,cpu,scene,0", ""],
    "too many fields": [CPU.format(3, "1.000,"), CPU.format("3,3", "1.000")],
    "a row after the close line": ['# frameledger-close {"rows_dropped":0,"frames":3}', CPU.format(3, "1.000")],
    "a row after a broken close line": ["# frameledger-close {", CPU.format(3, "1.000")],
}


def everything_read(data: bytes) -> tuple:
    """All a Run holds, each row's line number too, which == leaves out."""
    run = ledger.read_bytes(data, "run")
    rows = [(frame, key, row, row.line) for frame, held in run.frames.items() for key, row in held.items()]
    return rows, run.breaches, run.notices, run.header, run.static, run.close


def assert_same_by_either_path(monkeypatch, data: bytes) -> bool:
    """`data` reads the same with _usual_row as when every row goes to
    _read_row. Returns whether _usual_row read any row."""
    found, usual = [], ledger._Reader._usual_row

    def watched(*args):
        found.append(usual(*args))
        return found[-1]

    with monkeypatch.context() as patched:
        patched.setattr(ledger._Reader, "_usual_row", watched)
        with_it = everything_read(data)
        patched.setattr(ledger._Reader, "_usual_row", lambda *args: False)
        assert with_it == everything_read(data)
    return any(found)


@pytest.mark.parametrize("lines", AFTER_PROOF.values(), ids=AFTER_PROOF)
def test_a_row_of_a_proved_kind_is_checked_as_the_first_was(monkeypatch, lines):
    """FLED-0140: _usual_row, the short path, changes no answer: every row,
    breach, warning and line number is what _read_row alone gives."""
    before = (FIXTURES / "small-run.csv").read_text(encoding="utf-8").splitlines()[:-1]  # all but the close line
    assert assert_same_by_either_path(monkeypatch, "\n".join([*before, *lines, ""]).encode())
    # And after frame 0 alone: its rows, each the first of its kind, prove
    # them all, and _usual_row has read none yet.
    proving = [line for line in before if not line.startswith(("r1,view:1,1,", "r1,view:1,2,"))]
    assert not assert_same_by_either_path(monkeypatch, "\n".join([*proving, ""]).encode())
    assert_same_by_either_path(monkeypatch, "\n".join([*proving, *lines, ""]).encode())


@pytest.mark.parametrize("run_id", ["#r1", 'r"1'], ids=["opening with #", "holding a quote"])
def test_no_row_is_read_short_under_a_run_id_that_needs_care(monkeypatch, run_id):
    """FLED-0140: a line opening with '#' is a comment, and one holding a
    quote is read as CSV and may be warned, so no such row proves a kind."""
    header, static, columns, *rows, _ = (FIXTURES / "small-run.csv").read_text(encoding="utf-8").splitlines()
    header = header.replace('"run_id":"r1"', f'"run_id":{json.dumps(run_id)}')
    data = "\n".join([header, static, columns, *(row.replace("r1", run_id, 1) for row in rows)]) + "\n"
    assert not assert_same_by_either_path(monkeypatch, data.encode())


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
    renamed = ledger.Notice.from_entry(entry, "scene: ").entry()
    assert renamed == {**entry, "message": f"scene: {entry['message']}"}


# Review findings A35 to A39

def read_with(header: dict, rows: list[str], close: str | None = None) -> ledger.Run:
    """small-run.csv's header with `header`'s fields, then `rows`."""
    first, _, columns, *_ = (FIXTURES / "small-run.csv").read_text(encoding="utf-8").splitlines()
    fields = {**json.loads(first.split(" ", 2)[2]), **header}
    lines = [f"# frameledger {json.dumps(fields)}", columns, *rows,
             close or '# frameledger-close {"rows_dropped":0,"frames":1}']
    return ledger.read_bytes(("\n".join(lines) + "\n").encode(), "run.csv")


def forgiven(run: ledger.Run) -> list:
    assert run.breaches == []
    return [n.rule for n in run.notices if n.code == "forgiven_breach"]


@pytest.mark.parametrize("seed", [10 ** 400, -(10 ** 400)])
def test_a_whole_number_past_a_double_cannot_be_compared(seed):
    run = read_with({"extra": {"seed": seed}}, ["r1,,0,frame,cpu_span,0,1.000"])
    with pytest.raises(ledger.LedgerError, match="too large"):
        ledger.extra_value(run, "extra.seed")


@pytest.mark.parametrize("odd", ["\r", "\x00"])
def test_a_quoted_row_with_an_odd_segment_is_read_as_the_unquoted_one_is(odd):
    run = read_with({"run_id": 'a,"b'}, [f'"a,""b",view:x{odd}y,0,frame,cpu_span,0,1.000'])
    assert forgiven(run) == ["segment_control"]
    assert run.frames[0][("frame", "cpu_span")].segment == f"view:x{odd}y"


@pytest.mark.parametrize("row", ['r1,"view:1",0,frame,cpu_span,0,1.000\r', 'r1,view:1,0,frame,cpu_span,0,"1.000"\r'])
def test_a_quoted_row_ending_in_a_carriage_return_is_forgiven(row):
    # A CRLF after it, so the row keeps the one carriage return.
    assert forgiven(read_with({}, [row + "\r"])) == ["row_quoting"]


def test_a_run_id_opening_with_a_hash_is_forgiven():
    run = read_with({"run_id": "#r1"}, ['"#r1",,0,frame,cpu_span,0,1.000'])
    assert forgiven(run) == ["run_id_hash"]


def test_a_huge_count_of_dropped_rows_is_cut_short():
    run = read_with({}, ["r1,,0,frame,cpu_span,0,1.000"],
                    close=f'# frameledger-close {{"rows_dropped":{"9" * 4000},"frames":1}}')
    (notice,) = [n for n in run.notices if n.code == "rows_dropped"]
    assert len(notice.message) < 120
