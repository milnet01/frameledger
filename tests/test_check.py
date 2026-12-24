"""The `check` command: does a run file meet the format spec?

Invariants from docs/specs/FLED-0001-run-file-format.md § 5. INV-1's
`report` and `floor` halves and INV-21's `report` half sit beside their
`check` halves.
"""

import gzip
import json
from pathlib import Path

import pytest

import cli

FIXTURES = Path(__file__).parent / "fixtures"


def run_check(capsys, *paths):
    code = cli.main(["check", "--json", *map(str, paths)])
    out = json.loads(capsys.readouterr().out)
    assert out["exit_code"] == code
    return code, out


def found(out, index=0):
    return [(b["line"], b["rule"]) for b in out["result"]["files"][index]["breaches"]]


def line_of(path, text):
    lines = path.read_text(encoding="utf-8").splitlines()
    return lines.index(text) + 1


def test_missing_header(capsys):
    """INV-1: a file whose first line is not the header fails check, exit 1,
    and report and floor, exit 3."""
    code, out = run_check(capsys, FIXTURES / "no-header.csv")
    assert (code, out["verdict"]) == (1, "fail")
    assert found(out) == [(1, "header")]

    assert cli.main(["report", "--json", str(FIXTURES / "no-header.csv")]) == 3
    out = json.loads(capsys.readouterr().out)
    assert out["verdict"] == "error" and "line 1" in out["summary"][0]

    assert cli.main(["floor", "--json", str(FIXTURES / "no-header.csv"), "--fps", "60"]) == 3
    out = json.loads(capsys.readouterr().out)
    assert out["verdict"] == "error" and "line 1" in out["summary"][0]


@pytest.mark.parametrize("data", [b"", b"\xef\xbb\xbf"], ids=["empty", "a byte-order mark alone"])
def test_an_empty_file(capsys, tmp_path, data):
    """§ 4.1: a byte-order mark is skipped, so one alone leaves an empty
    file, as for a budget or baseline file: one breach, not a first line
    that is neither header nor column line."""
    path = tmp_path / "run.csv"
    path.write_bytes(data)
    code, out = run_check(capsys, path)
    assert code == 1
    assert out["result"]["files"][0]["breaches"] == [{"line": 1, "rule": "header", "message": "the file is empty"}]


GZIP_BREACH = {"line": 1, "rule": "header", "message": "the file is gzip-compressed, not a run file: "
               "decompress it first (gunzip, or 7-Zip on Windows)"}


def test_a_gzip_file(capsys, tmp_path):
    """§ 4.1, FLED-0074: a gzip-compressed run is one breach saying so,
    not lines that are not UTF-8 and a run with no close line; under
    --expect too, with no differences, not exit 3 (ExperiRays)."""
    path = tmp_path / "run.csv.gz"
    path.write_bytes(gzip.compress((FIXTURES / "schema-1.csv").read_bytes()))
    code, out = run_check(capsys, path)
    assert code == 1
    assert out["result"]["files"][0]["breaches"] == [GZIP_BREACH]
    assert out["warnings"] == []

    code, out = run_check(capsys, "--expect", FIXTURES / "schema-1.csv", path)
    assert code == 1
    assert out["result"]["files"][0]["breaches"] == [GZIP_BREACH]
    assert out["result"]["expect"] == {"matches": False, "differences": []}


def test_schema_versions(capsys):
    """INV-2: a newer schema is an error naming both versions; schema 1 reads."""
    code, out = run_check(capsys, FIXTURES / "schema-99.csv")
    assert (code, out["verdict"]) == (3, "error")
    assert "schema 99" in out["summary"][0]
    assert "schema 1" in out["summary"][0]

    code, out = run_check(capsys, FIXTURES / "schema-1.csv")
    assert (code, out["verdict"]) == (0, "pass")
    assert found(out) == []


def test_value_format(capsys):
    """INV-6: a comma decimal point, or not three places, is a breach on its line."""
    path = FIXTURES / "comma-decimal.csv"
    code, out = run_check(capsys, path)
    assert code == 1
    assert sorted(found(out)) == [
        (line_of(path, 'r1,view:1,0,frame,gpu_span,0,"1,250"'), "value"),
        (line_of(path, "r1,view:1,0,gpu,shadows,0,1.25"), "value"),
    ]


def test_negative_and_last_wall(capsys):
    """INV-21: a negative gpu value is kept and named; wall <= 0 is a breach;
    the last frame's missing wall is neither."""
    path = FIXTURES / "negative-gpu.csv"
    code, out = run_check(capsys, path)
    assert (code, found(out)) == (0, [])
    negative_line = line_of(path, "r1,view:1,0,gpu,shadows,0,-0.004")
    assert any("negative" in s and f", line {negative_line}:" in s for s in out["summary"]), out["summary"]
    assert [w["code"] for w in out["warnings"]] == ["negative_value"]

    assert cli.main(["report", "--json", str(path)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert any("negative (-0.004) on frame 0" in s for s in report["summary"])
    assert not any("wall" in w["code"] for w in report["warnings"])

    path = FIXTURES / "zero-wall.csv"
    code, out = run_check(capsys, path)
    assert code == 1
    assert found(out) == [(line_of(path, "r1,view:1,0,frame,wall,0,0.000"), "wall")]


# Every other rule of § 4, each as one edit to schema-1.csv: replace the
# text in the first column, expect the breach in the third on the line
# holding the replacement (or the line given).
HEADER = (FIXTURES / "schema-1.csv").read_text(encoding="utf-8").splitlines()[0]
GOOD_ROW = "r1,view:1,1,cpu,scene,0,6.000"  # a cpu/scene row frame 1 lacks

BREACHES = [
    ("columns", "run_id,segment,frame,category,name,value", "columns"),
    ("row with six fields", "r1,view:1,1,cpu,scene,6.000", "row"),
    ("blank line", "", "row"),
    ("run_id differs", "r2,view:1,1,cpu,scene,0,6.000", "run_id"),
    ("segment without kind", "r1,view1,1,cpu,scene,0,6.000", "segment"),
    ("segment kind too long", f"r1,{'k' * 33}:1,1,cpu,scene,0,6.000", "segment"),
    ("negative frame", "r1,view:1,-1,cpu,scene,0,6.000", "frame"),
    ("unknown category", "r1,view:1,1,disk,scene,0,6.000", "category"),
    ("name with a space", "r1,view:1,1,cpu,scene pass,0,6.000", "name"),
    ("name of 65 bytes", f"r1,view:1,1,cpu,{'n' * 65},0,6.000", "name"),
    ("depth not a number", "r1,view:1,1,cpu,scene,x,6.000", "depth"),
    ("exponent value", "r1,view:1,1,cpu,scene,0,6e3", "value"),
    ("value too large", "r1,view:1,1,cpu,scene,0,1000000000.000", "value"),
    ("value too far below zero", "r1,view:1,1,ext.a,lag,0,-1000000000.000", "value"),
    ("value in Arabic digits", "r1,view:1,1,cpu,scene,0,\N{ARABIC-INDIC DIGIT ONE}.000", "value"),
    ("frame in Arabic digits", "r1,view:1,\N{ARABIC-INDIC DIGIT ONE},cpu,scene,0,6.000", "frame"),
    ("segment with an empty id", "r1,view:,1,cpu,scene,0,6.000", "segment"),
    ("segment with an empty kind", "r1,:1,1,cpu,scene,0,6.000", "segment"),
    ("segment id too long", f"r1,view:{'i' * 33},1,cpu,scene,0,6.000", "segment"),
    ("duplicate row", "r1,view:1,0,cpu,scene,0,6.000", "duplicate"),
    ("stray comment", "# a note", "comment"),
    ("unknown keyword line", "# frameledger-extra {}", "comment"),
]


@pytest.mark.parametrize(("text", "rule"), [b[1:] for b in BREACHES], ids=[b[0] for b in BREACHES])
def test_row_breaches(capsys, tmp_path, text, rule):
    lines = (FIXTURES / "schema-1.csv").read_text(encoding="utf-8").splitlines()
    at = 2 if rule == "columns" else lines.index("r1,view:1,1,frame,cpu_span,0,9.000") + 1
    if rule == "columns":
        lines[1] = text
    else:
        lines.insert(at, text)
    path = tmp_path / "run.csv"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    code, out = run_check(capsys, path)
    assert code == 1
    expected_line = 2 if rule == "columns" else at + 1
    assert found(out) == [(expected_line, rule)]


def run_with_row(tmp_path, row):
    lines = (FIXTURES / "schema-1.csv").read_text(encoding="utf-8").splitlines()
    lines.insert(lines.index("r1,view:1,1,frame,cpu_span,0,9.000") + 1, row)
    path = tmp_path / "run.csv"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


TWENTY, TWENTY_ONE, HUGE = "9" * 20, "9" * 21, "9" * 5000


@pytest.mark.parametrize("row", [
    f"r1,view:1,{TWENTY},frame,cpu_span,0,9.000",
    f"r1,view:1,1,cpu,extra,{TWENTY},6.000",
    f"r1,view:1,1,cpu,extra,0,{'0' * 19}6.000",
    f"r1,view:1,1,cpu,extra,0,-{'0' * 19}6.000",
], ids=["frame", "depth", "value", "negative value"])
def test_twenty_digits_are_read(capsys, tmp_path, row):
    """INV-64: 20 digits are within the format."""
    code, out = run_check(capsys, run_with_row(tmp_path, row))
    assert (code, found(out)) == (0, [])


@pytest.mark.parametrize("digits", [TWENTY_ONE, HUGE, "0" * 20 + "1", "0" * 5000 + "1"],
                         ids=["21 digits", "5000 digits", "21 with leading zeros", "5001 with leading zeros"])
@pytest.mark.parametrize(("template", "rule"), [
    ("r1,view:1,{},frame,cpu_span,0,9.000", "frame"),
    ("r1,view:1,1,cpu,scene,{},6.000", "depth"),
    ("r1,view:1,1,cpu,scene,0,{}.000", "value"),
    ("r1,view:1,1,cpu,scene,0,-{}.000", "value"),
], ids=["frame", "depth", "value", "negative value"])
def test_too_many_digits_is_a_breach(capsys, tmp_path, template, rule, digits):
    """INV-64: past 20 digits a number is a breach on its line, quoted
    short; never int()'s 4300-digit ValueError."""
    path = run_with_row(tmp_path, template.format(digits))
    code, out = run_check(capsys, path)
    assert code == 1
    assert found(out) == [(line_of(path, template.format(digits)), rule)]
    assert digits not in out["result"]["files"][0]["breaches"][0]["message"]


@pytest.mark.parametrize(("starts", "rule"), [
    ("# frameledger ", "header"), ("# frameledger-close ", "close"),
], ids=["header", "close"])
def test_json_nested_too_deep_is_a_breach(capsys, tmp_path, starts, rule):
    """FLED-0069, UT Ants: a line whose JSON nests too deep for the parser
    is a breach on its line, quoted short; never a traceback."""
    deep = starts + '{"schema":' + "[" * 200_000
    lines = (FIXTURES / "schema-1.csv").read_text(encoding="utf-8").splitlines()
    at = next(i for i, text in enumerate(lines) if text.startswith(starts))
    lines[at] = deep
    path = tmp_path / "run.csv"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    code, out = run_check(capsys, path)
    assert code == 1
    assert (at + 1, rule) in found(out)
    message = next(b["message"] for b in out["result"]["files"][0]["breaches"] if b["rule"] == rule)
    assert "nested too deep" in message and "[[[[" not in message


def test_static_nested_too_deep_to_check_is_a_breach(capsys, tmp_path):
    """FLED-0047, ExperiRays: a static line the parser reads, but nested
    too deep to check for JSON numbers, is a breach; never a traceback."""
    lines = (FIXTURES / "small-run.csv").read_text(encoding="utf-8").splitlines()
    assert lines[1].startswith("# frameledger-static ")
    lines[1] = "# frameledger-static " + '{"a":' * 900 + '"1"' + "}" * 900
    path = tmp_path / "run.csv"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    code, out = run_check(capsys, path)
    assert code == 1
    assert (2, "static") in found(out)
    message = next(b["message"] for b in out["result"]["files"][0]["breaches"] if b["rule"] == "static")
    assert "nested too deep" in message


def test_a_quoted_field_past_the_csv_limit_is_a_breach(capsys, tmp_path):
    """FLED-0047, ExperiRays: a quoted field longer than Python's csv
    module will read is a row breach, quoted short; never a traceback."""
    code, out = run_check(capsys, run_with_row(tmp_path, f'r1,"{"s" * 140_000}",1,cpu,extra,0,6.000'))
    breach = out["result"]["files"][0]["breaches"][0]
    assert (code, breach["rule"]) == (1, "row")
    assert len(breach["message"]) < 200


@pytest.mark.parametrize(("row", "rule"), [
    (f"{'r' * 5000},view:1,1,cpu,extra,0,6.000", "run_id"),
    (f"r1,{'s' * 5000},1,cpu,extra,0,6.000", "segment"),
    (f"r1,view:1,1,{'c' * 5000},extra,0,6.000", "category"),
    (f"r1,view:1,1,cpu,{'n' * 5000},0,6.000", "name"),
    ("r1,view:1,1,cpu,extra,0,123456789012345678.000", "value"),
], ids=["run_id", "segment", "category", "name", "value too large"])
def test_a_long_field_is_quoted_short(capsys, tmp_path, row, rule):
    """INV-64: a breach never repeats a long field whole (DOOM Ants)."""
    code, out = run_check(capsys, run_with_row(tmp_path, row))
    breach = out["result"]["files"][0]["breaches"][0]
    assert (code, breach["rule"]) == (1, rule)
    assert "..." in breach["message"]
    assert len(breach["message"]) < 200


@pytest.mark.parametrize("template", [
    "r1,view:1,{},frame,cpu_span,0,9.000",
    "r1,view:1,1,cpu,scene,{},6.000",
    "r1,view:1,1,cpu,scene,0,{}.000",
], ids=["frame", "depth", "value"])
def test_too_many_digits_stops_a_report(capsys, tmp_path, template):
    """INV-64: a command judging the file stops at 3, as for any breach."""
    assert cli.main(["report", str(run_with_row(tmp_path, template.format(HUGE)))]) == 3
    capsys.readouterr()


def header_with(**changes):
    fields = json.loads(HEADER.split(" ", 2)[2])
    for key, value in changes.items():
        if value is ...:
            del fields[key]
        else:
            fields[key] = value
    return "# frameledger " + json.dumps(fields)


HEADER_BREACHES = [
    ("not JSON", "# frameledger {schema:1}"),
    ("not an object", "# frameledger [1]"),
    ("missing field", header_with(device=...)),
    ("boolean as string", header_with(vsync="no")),
    ("integer field as boolean", header_with(frames_in_flight=True)),
    ("resolution of one number", header_with(resolution=[1920])),
    ("unknown display", header_with(display="window")),
    ("short hash", header_with(inputs=[{"name": "a", "hash": "sha256:ab", "bytes": 1}])),
    ("time without Z", header_with(started_utc="2026-10-24T12:00:00")),
    ("load without end", header_with(load={"start": 1.0})),
    ("a whole number too large for a float", header_with(gpu_clock_mhz={"start": 1, "end": 10 ** 400})),
    ("sanitizers as one string", header_with(sanitizers="address")),
    ("a sanitizer that is no string", header_with(sanitizers=["address", 1])),
    ("a sanitizer with no name", header_with(sanitizers=["address", ""])),
    ("a sanitizer named in spaces", header_with(sanitizers=["  "])),
    ("schema as text", header_with(schema="1")),
    ("schema 0", header_with(schema=0)),
    ("NaN", HEADER.replace('"render_scale":1.0', '"render_scale":NaN')),
]


@pytest.mark.parametrize("header", [b[1] for b in HEADER_BREACHES], ids=[b[0] for b in HEADER_BREACHES])
def test_header_breaches(capsys, tmp_path, header):
    lines = (FIXTURES / "schema-1.csv").read_text(encoding="utf-8").splitlines()
    lines[0] = header
    path = tmp_path / "run.csv"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    code, out = run_check(capsys, path)
    assert code == 1
    assert found(out) == [(1, "header")]


def copies(tmp_path, path: Path, count: int) -> list[str]:
    """`count` files with `path`'s content, each its own file."""
    paths = [tmp_path / f"copy-{i}.csv" for i in range(count)]
    for copy in paths:
        copy.write_bytes(path.read_bytes())
    return [str(copy) for copy in paths]


def edited(tmp_path, edit):
    lines = (FIXTURES / "schema-1.csv").read_text(encoding="utf-8").splitlines()
    edit(lines)
    path = tmp_path / "run.csv"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


NO_SUCH_TIMES = ["2026-13-01T12:00:00Z", "2026-00-10T12:00:00Z", "2026-01-00T12:00:00Z", "2026-02-30T12:00:00Z",
                 "2025-02-29T12:00:00Z", "2026-10-24T24:00:00Z", "2026-10-24T12:60:00Z", "2026-10-24T23:59:60Z",
                 "0000-01-01T00:00:00Z",
                 "2026-1-01T12:00:00Z", "2026-01-1T12:00:00Z", "2026-01-01T2:00:00Z",  # every part is zero-padded
                 pytest.param(f"2026-10-24T00:00:00.{'1' * 21}Z", id="21 fraction digits"),
                 pytest.param(f"2026-10-24T00:00:00.{'1' * 5000}Z", id="5000 fraction digits")]
REAL_TIMES = ["2024-02-29T23:59:59Z", "0001-01-01T00:00:00Z", "9999-12-31T23:59:59Z",
              "2026-10-24T00:00:00.12345678901234567890Z"]


def run_started(tmp_path, started):
    return edited(tmp_path, lambda ls: ls.__setitem__(0, header_with(started_utc=started)))


@pytest.mark.parametrize("started", NO_SUCH_TIMES)
def test_started_utc_is_a_real_time(capsys, tmp_path, started):
    """INV-102: a started_utc of the right shape that names no real date
    and time, or carries more than 20 fraction digits, is a header breach,
    so a command judging the file stops at 3 (DOOM Ants: compare ended in
    a traceback with exit 1)."""
    path = run_started(tmp_path, started)
    code, out = run_check(capsys, path)
    assert (code, found(out)) == (1, [(1, "header")])
    assert "started_utc" in out["result"]["files"][0]["breaches"][0]["message"]

    good = copies(tmp_path, FIXTURES / "schema-1.csv", 5)  # one file given twice in a set is refused
    assert cli.main(["compare", "--json", "--old", str(path), *good[:2], "--new", *good[2:]]) == 3
    assert json.loads(capsys.readouterr().out)["verdict"] == "error"
    assert cli.main(["compare", "--json", "--old", *good[:3], "--new", good[3], str(path), good[4]]) == 3
    assert json.loads(capsys.readouterr().out)["verdict"] == "error"
    assert cli.main(["report", "--json", str(path)]) == 3
    assert json.loads(capsys.readouterr().out)["verdict"] == "error"


@pytest.mark.parametrize("started", REAL_TIMES)
def test_real_started_utc_is_read(capsys, tmp_path, started):
    """INV-102: a leap day, the first and last years and 20 fraction
    digits are within the format."""
    code, out = run_check(capsys, run_started(tmp_path, started))
    assert (code, found(out)) == (0, [])


def test_static_line_rules(capsys, tmp_path):
    """§ 4.3: a static statistic is a JSON string, never a number."""
    path = edited(tmp_path, lambda ls: ls.insert(1, '# frameledger-static {"draws": "1520"}'))
    assert run_check(capsys, path)[0] == 0
    path = edited(tmp_path, lambda ls: ls.insert(1, '# frameledger-static {"draws": 1520}'))
    code, out = run_check(capsys, path)
    assert (code, found(out)) == (1, [(2, "static")])


def test_close_line_rules(capsys, tmp_path):
    """§ 4.5: the close line comes last and carries two counts."""
    path = edited(tmp_path, lambda ls: ls.append(GOOD_ROW))
    code, out = run_check(capsys, path)
    assert (code, found(out)) == (1, [(len(path.read_text().splitlines()), "close")])

    path = edited(tmp_path, lambda ls: ls.__setitem__(-1, '# frameledger-close {"frames": 2}'))
    code, out = run_check(capsys, path)
    assert (code, found(out)) == (1, [(len(path.read_text().splitlines()), "close")])


FORGIVEN = {
    "a static number past a double": lambda ls: ls.insert(1, '# frameledger-static {"p": {"draws": 1e400}}'),
    "a static number past a double, negative": lambda ls: ls.insert(1, '# frameledger-static {"draws": [-1e400]}'),
    "a static whole number past a double":
        lambda ls: ls.insert(1, '# frameledger-static {"draws": 1' + "0" * 400 + "}"),
    "a field with text after its closing quote": lambda ls: ls.insert(2, 'r1,"view:1"x,0,event,cut,0,1.000'),
    "a quote inside an unquoted field": lambda ls: ls.insert(2, 'r1,vi"ew:1,0,event,cut,0,1.000'),
    "a quote never closed": lambda ls: ls.insert(2, 'r1,view:1,0,event,cut,0,"1.000'),
}


@pytest.mark.parametrize("edit", FORGIVEN.values(), ids=FORGIVEN.keys())
def test_a_forgiven_breach_is_a_warning(capsys, tmp_path, edit):
    """FLED-0040 § 4.3 (FLED-0090): a file breaking § 4.3's or § 4.4's
    rule in a way earlier releases let pass gets the warning
    `forgiven_breach` on its line, exit 0, never a breach. Every result
    can still be written: a number past a double is kept as its text."""
    path = edited(tmp_path, edit)
    code, out = run_check(capsys, path)
    assert (code, found(out)) == (0, [])
    static = "static" in path.read_text().splitlines()[1]
    line, rule = (2, "static_number") if static else (3, "row_quoting")
    assert [(w["code"], w["rule"], w["message"].startswith(f"{path}, line {line}: ")) for w in out["warnings"]] == [
        ("forgiven_breach", rule, True)]
    assert cli.main(["report", "--json", str(path)]) == 0
    capsys.readouterr()


def with_run_id(run_id):
    """An edit giving schema-1.csv's header and every row `run_id`, where
    the fixture has `r1`."""
    def edit(lines):
        for index, line in enumerate(lines):
            if line.startswith("# frameledger {"):
                lines[index] = line.replace('"run_id":"r1"', json.dumps({"run_id": run_id})[1:-1])
            elif line.startswith("r1,"):
                lines[index] = run_id + line[2:]
    return edit


def forgiven_rules(out):
    return [(w["code"], w.get("rule"), w["message"].split(": ")[0]) for w in out["warnings"]]


@pytest.mark.parametrize("control", ["\t", "\x00", "\r", "\x1c", "\x1e", "\x1f", "\x7f", "\x80", "\x85", "\x9f"],
                         ids=["tab", "NUL", "CR", "U+001C", "U+001E", "U+001F", "DEL", "U+0080", "NEL", "U+009F"])
@pytest.mark.parametrize("segment", ["view:1{}", "vi{}ew:1"], ids=["in the id", "in the kind"])
def test_a_control_character_in_a_segment_is_forgiven(capsys, tmp_path, control, segment):
    """FLED-0128: § 4.4 forbids a control character in a segment, which
    releases before it read, so schema 1 warns `forgiven_breach`, rule
    `segment_control`, on the row's line; exit 0, and --strict fails."""
    path = edited(tmp_path, lambda ls: ls.insert(2, f"r1,{segment.format(control)},0,event,cut,0,1.000"))
    code, out = run_check(capsys, path)
    assert (code, found(out)) == (0, [])
    assert forgiven_rules(out) == [("forgiven_breach", "segment_control", f"{path}, line 3")]
    assert cli.main(["check", "--strict", str(path)]) == 1
    capsys.readouterr()


@pytest.mark.parametrize("character", [" ", "\xa0"], ids=["space", "U+00A0"])
def test_a_segment_without_a_control_character_is_not_warned(capsys, tmp_path, character):
    """FLED-0128: the range ends at U+009F; a space and U+00A0 are text."""
    path = edited(tmp_path, lambda ls: ls.insert(2, f"r1,view:1{character},0,event,cut,0,1.000"))
    code, out = run_check(capsys, path)
    assert (code, found(out), out["warnings"]) == (0, [], [])


def test_a_line_feed_in_a_segment_ends_the_row(capsys, tmp_path):
    """§ 4.4 (ExperiRays): a line feed ends the line, quoted or not, so a
    segment holding one is a breach, never `segment_control`."""
    path = edited(tmp_path, lambda ls: ls.insert(2, 'r1,"view:1\nx",0,event,cut,0,1.000'))
    code, out = run_check(capsys, path)
    assert code == 1
    assert {rule for _, rule in found(out)} == {"row"}
    assert [w for w in out["warnings"] if w.get("rule") == "segment_control"] == []


@pytest.mark.parametrize(("row", "rule"), [
    ("r1,view:1\t,1,frame,wall,0,0.000", "wall"),
    ("r1,view:1\t,1,event,generated,0,2.000", "generated"),
], ids=["a zero wall", "a generated value"])
def test_a_breached_row_is_not_also_warned_for_its_segment(capsys, tmp_path, row, rule):
    """§ 4.4 (Vestige): as for `row_quoting`, a row that breaches another
    rule is that breach alone."""
    path = edited(tmp_path, lambda ls: ls.insert(2, row))
    code, out = run_check(capsys, path)
    assert (code, found(out)) == (1, [(3, rule)])
    assert [w for w in out["warnings"] if w.get("rule") == "segment_control"] == []


def test_segment_control_is_counted_once_per_file(capsys, tmp_path):
    """§ 4.8: one warning for the file, with how many rows give it."""
    def edit(lines):
        lines.insert(2, "r1,view:1\t,0,event,cut,0,1.000")
        lines.insert(2, "r1,view:1\t,0,event,tic,0,1.000")
    code, out = run_check(capsys, edited(tmp_path, edit))
    assert code == 0
    assert [(w["code"], w.get("rule"), w.get("count")) for w in out["warnings"]] == [
        ("forgiven_breach", "segment_control", 2)]


@pytest.mark.parametrize("run_id", ["r" * 65, "\xe9" * 33, "r" * 63 + "\xe9"],
                         ids=["65 bytes", "33 two-byte characters", "63 bytes and a two-byte character"])
def test_a_run_id_over_64_bytes_is_forgiven(capsys, tmp_path, run_id):
    """FLED-0128: § 4.2 limits `run_id` to 64 bytes, which releases
    before it did not, so schema 1 warns `forgiven_breach`, rule
    `run_id_length`, once, on the header's line; exit 0, and --strict
    fails. Bytes are counted, not characters."""
    path = edited(tmp_path, with_run_id(run_id))
    code, out = run_check(capsys, path)
    assert (code, found(out)) == (0, [])
    assert forgiven_rules(out) == [("forgiven_breach", "run_id_length", f"{path}, line 1")]
    assert cli.main(["check", "--strict", str(path)]) == 1
    capsys.readouterr()


@pytest.mark.parametrize("run_id", ["r" * 64, "\xe9" * 32], ids=["64 bytes", "32 two-byte characters"])
def test_a_run_id_of_64_bytes_is_not_warned(capsys, tmp_path, run_id):
    """FLED-0128: 64 bytes is within the limit."""
    path = edited(tmp_path, with_run_id(run_id))
    code, out = run_check(capsys, path)
    assert (code, found(out), out["warnings"]) == (0, [], [])


@pytest.mark.parametrize(("edit", "shown"), [
    (FORGIVEN["a static number past a double"], {"p": {"draws": "1e400"}}),
    (FORGIVEN["a static whole number past a double"], {"draws": "1" + "0" * 400}),
], ids=["1e400", "10**400"])
def test_a_static_number_past_a_double_is_shown_as_its_digits(capsys, tmp_path, edit, shown):
    """Its digits as a JSON string (Vestige): JSON output holds no infinity."""
    path = edited(tmp_path, edit)
    assert cli.main(["report", "--json", str(path)]) == 0
    assert json.loads(capsys.readouterr().out)["result"]["static"] == shown


@pytest.mark.parametrize(("after", "row", "rule"), [
    (2, 'r1,vi"ew:1,0,event,cut,0', "row"),
    (2, 'r1,vi"ew:1,0,event,cut,0,1.0', "value"),
    (3, 'r1,vi"ew:1,0,frame,cpu_span,0,8.000', "duplicate"),
    (2, 'r1,vi"ew:1,1,frame,wall,0,0.000', "wall"),
], ids=["too few fields", "a bad value", "a duplicate", "a zero wall"])
def test_a_breached_row_is_not_also_forgiven(capsys, tmp_path, after, row, rule):
    """The quoting warning is for a row that is read; one breached, by any
    rule, is not also forgiven (Vestige; ExperiRays)."""
    path = edited(tmp_path, lambda ls: ls.insert(after, row))
    code, out = run_check(capsys, path)
    assert code == 1
    assert found(out) == [(after + 1, rule)]
    assert out["warnings"] == []



def test_a_frames_breach_leaves_its_rows_warning(capsys, tmp_path):
    """Spec § 4.4: a frame's rules are the frame's, judged at the end of the
    file, so a quoted row that breaks none of its own keeps its warning."""
    path = edited(tmp_path, lambda ls: ls.insert(3, 'r1,vi"ew:1,2,cpu,scene,0,1.000'))
    code, out = run_check(capsys, path)
    assert code == 1
    assert [rule for _, rule in found(out)] == ["cpu_span"]
    forgiven = [w for w in out["warnings"] if w["code"] == "forgiven_breach"]
    assert [(w["rule"], "line 4:" in w["message"]) for w in forgiven] == [("row_quoting", True)]

@pytest.mark.parametrize(("old", "new", "rule"), [
    ('"engine":"vestige"', '"engine":1e400', "header"),
    ('"run_id":"r1"', '"run_id":1e400', "header"),
    ('{"rows_dropped":0', '{"rows_dropped":1e400', "close"),
], ids=["a header string", "run_id", "a close count"])
def test_a_number_past_a_double_elsewhere_is_still_a_breach(capsys, tmp_path, old, new, rule):
    """Only the static line keeps such a number as its text (UT Ants,
    DOOM Ants): in a header string or a close count it stays a breach."""
    path = edited(tmp_path, lambda ls: ls.__setitem__(slice(None), [line.replace(old, new) for line in ls]))
    code, out = run_check(capsys, path)
    assert code == 1
    assert rule in [r for _, r in found(out)]


def test_a_close_line_in_place_of_the_column_line(capsys, tmp_path):
    """A close line where the column line belongs is a columns breach and
    still read as the close line, so the run is not called unfinished
    (FLED-0090)."""
    path = edited(tmp_path, lambda ls: ls.__delitem__(slice(1, -1)))
    code, out = run_check(capsys, path)
    assert (code, found(out)) == (1, [(2, "columns")])
    assert [w["code"] for w in out["warnings"]] == []


def test_frame_without_cpu_span(capsys, tmp_path):
    """§ 4.4: each frame has frame/cpu_span."""
    path = edited(tmp_path, lambda ls: ls.remove("r1,view:1,1,frame,cpu_span,0,9.000"))
    code, out = run_check(capsys, path)
    assert code == 1
    assert [rule for _, rule in found(out)] == ["cpu_span"]


def test_frame_without_cpu_span_after_drops(capsys, tmp_path):
    """When the writer dropped rows, a frame's cpu_span may be among them
    while its late GPU rows still landed: a warning, not a breach
    (Vestige, 2026-10-24)."""
    def edit(lines):
        lines.remove("r1,view:1,1,frame,cpu_span,0,9.000")
        lines[-1] = '# frameledger-close {"rows_dropped":1,"frames":2}'
    code, out = run_check(capsys, edited(tmp_path, edit))
    assert (code, found(out)) == (0, [])
    assert [w["code"] for w in out["warnings"]] == ["rows_dropped", "cpu_span_missing"]


def test_not_utf8(capsys, tmp_path):
    path = tmp_path / "run.csv"
    data = (FIXTURES / "schema-1.csv").read_bytes().replace(b"view:1,1,cpu", b"view:\xff,1,cpu")
    path.write_bytes(data)
    code, out = run_check(capsys, path)
    assert code == 1
    assert [rule for _, rule in found(out)] == ["encoding"]


def close_line(frames, dropped=0):
    return f'# frameledger-close {{"rows_dropped":{dropped},"frames":{frames}}}'


WARNINGS = [
    ("unfinished", lambda ls: ls.pop()),
    ("rows_dropped", lambda ls: ls.__setitem__(-1, '# frameledger-close {"rows_dropped":3,"frames":2}')),
    ("inputs_empty", lambda ls: ls.__setitem__(0, header_with(inputs=[]))),
    ("unknown_field", lambda ls: ls.__setitem__(0, header_with(colour="blue"))),
    ("wall_missing", lambda ls: ls.remove("r1,view:1,0,frame,wall,0,16.000")),
    ("unknown_frame_name", lambda ls: ls.insert(3, "r1,view:1,0,frame,swap,0,1.000")),
    ("frame_count", lambda ls: ls.__setitem__(-1, close_line(3))),
]


@pytest.mark.parametrize(("code_name", "edit"), WARNINGS, ids=[w[0] for w in WARNINGS])
def test_warnings_do_not_fail(capsys, tmp_path, code_name, edit):
    """Things a reader should know that do not break the format: exit 0,
    a warning, and an opening sentence."""
    code, out = run_check(capsys, edited(tmp_path, edit))
    assert (code, found(out)) == (0, [])
    assert [w["code"] for w in out["warnings"]] == [code_name]
    assert len(out["summary"]) == 2  # the warning's sentence, then the verdict


@pytest.mark.parametrize(("frames", "dropped", "no_wall", "hole", "warned"), [
    (2, 0, False, False, False),
    (1, 0, False, False, True),
    (2000, 0, False, False, True),
    (2000, 3, False, False, False),
    (1, 3, False, False, True),
    (2000, 0, True, False, False),
    (2, 0, False, True, False),
    (3, 0, False, True, True),
], ids=["equal", "too low", "too high", "too high, rows dropped", "too low, rows dropped",
        "no frame/wall", "a hole, counted", "a hole, its frame counted too"])
def test_frame_count_is_checked_against_the_rows(capsys, tmp_path, frames, dropped, no_wall, hole, warned):
    """FLED-0108 (the three engines, 2026-12-07): the close line's
    `frames` counts the frame numbers the rows name. A count that differs
    is a warning, never a breach, and only where the rows hold frame/wall.
    Dropped rows excuse a count too high, never one too low. schema-1.csv
    names frames 0 and 1, and only frame 0 has frame/wall, the last frame
    having none; `hole` renumbers frame 1 to 2, so the rows name two frames
    over a span of three."""
    def edit(lines):
        lines[-1] = close_line(frames, dropped)
        if no_wall:
            lines.remove("r1,view:1,0,frame,wall,0,16.000")
        if hole:
            lines[:] = [line.replace("r1,view:1,1,", "r1,view:1,2,") for line in lines]
    code, out = run_check(capsys, edited(tmp_path, edit))
    assert (code, found(out)) == (0, [])
    counts = [w["message"] for w in out["warnings"] if w["code"] == "frame_count"]
    assert len(counts) == (1 if warned else 0)
    if warned:
        assert f"counts {frames} frames" in counts[0] and "rows name 2 frames" in counts[0]


def per_row_faults(lines):
    """Both frames' gpu/shadows negative, and frame 1 an unknown frame name."""
    lines[lines.index("r1,view:1,0,gpu,shadows,0,4.000")] = "r1,view:1,0,gpu,shadows,0,-4.000"
    lines[lines.index("r1,view:1,1,gpu,shadows,0,5.000")] = "r1,view:1,1,gpu,shadows,0,-5.000"
    lines.insert(lines.index("r1,view:1,1,gpu,shadows,0,-5.000"), "r1,view:1,1,frame,swap,0,1.000")


def test_a_warning_given_per_row_is_given_once_per_file(capsys, tmp_path):
    """FLED-0105 (UT Ants; the three engines): a warning a file may give
    on many rows is one entry per file, code and rule: the first row's,
    with `count`, so one repeated fault cannot bury a rarer one. A count
    of 1 is left out."""
    path = edited(tmp_path, per_row_faults)
    code, out = run_check(capsys, path)
    assert (code, found(out)) == (0, [])
    first = line_of(path, "r1,view:1,0,gpu,shadows,0,-4.000")
    assert out["warnings"] == [
        {"code": "negative_value", "count": 2, "message": f"{path}, line {first}: gpu/shadows is negative "
         "(-4.000) on frame 0, which points to a clock fault (1 more like it)"},
        {"code": "unknown_frame_name", "message": f"{path}, line {line_of(path, 'r1,view:1,1,frame,swap,0,1.000')}: "
         "'frame/swap' is not a frame measure this format defines"}]
    assert out["summary"][0] == f"{out['warnings'][0]['message']}."

    assert cli.main(["check", str(path)]) == 0
    listed = capsys.readouterr().out.split("Warnings:\n")[1].splitlines()
    assert [line.endswith("(1 more like it) (negative_value)") for line in listed] == [True, False]

    assert cli.main(["report", "--json", str(path)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert [(w["code"], w.get("count"), w["message"].endswith("(1 more like it)"))
            for w in report["warnings"] if w["code"] not in ("too_few_frames", "too_few_for_low")] == [
        ("negative_value", 2, True), ("unknown_frame_name", None, False)]
    assert "Warning: gpu/shadows is negative (-4.000) on frame 0, which points to a clock fault " \
           "(1 more like it)." in report["summary"]


def test_a_compared_runs_warnings_keep_their_count_and_rule(capsys, tmp_path):
    """FLED-0105: a run's warning, named by its run in compare, keeps its
    `count`, and a forgiven_breach its `rule` (FLED-0001 § 4.8)."""
    def edit(lines):
        per_row_faults(lines)
        lines.insert(2, 'r1,vi"ew:1,0,event,cut,0,1.000')
    runs = copies(tmp_path, edited(tmp_path, edit), 6)
    assert cli.main(["compare", "--old", *runs[:3], "--new", *runs[3:], "--json"]) in (0, 2)
    warnings = json.loads(capsys.readouterr().out)["warnings"]
    shown = {(w["code"], w.get("count"), w.get("rule")) for w in warnings if w["message"].startswith("old-1: ")}
    assert shown >= {("negative_value", 2, None), ("forgiven_breach", None, "row_quoting")}


def frames_after(*frames):
    """An edit adding a frame/cpu_span and frame/wall row for each frame."""
    return lambda ls: ls.__setitem__(slice(-1, -1), [f"r1,view:1,{frame},frame,{name},0,{value}"
                                                    for frame in frames
                                                    for name, value in (("cpu_span", "8.000"), ("wall", "16.000"))])


def each(*edits):
    def edit(lines):
        for one in edits:
            one(lines)
    return edit


PER_ROW = {  # each code § 4.8 lists, given twice in one file
    ("negative_value", None): per_row_faults,
    ("unknown_frame_name", None): lambda ls: ls.__setitem__(slice(3, 3), [
        "r1,view:1,0,frame,swap,0,1.000", "r1,view:1,1,frame,swap,0,1.000"]),
    ("forgiven_breach", "row_quoting"): lambda ls: ls.__setitem__(slice(2, 2), [
        'r1,vi"ew:1,0,event,cut,0,1.000', 'r1,vi"ew:1,1,event,cut,0,1.000']),
    ("frame_missing", None): frames_after(3, 5),
    ("wall_missing", None): each(lambda ls: ls.remove("r1,view:1,0,frame,wall,0,16.000"), frames_after(2)),
    ("cpu_span_missing", None): each(lambda ls: ls.remove("r1,view:1,0,frame,cpu_span,0,8.000"),
                                     lambda ls: ls.remove("r1,view:1,1,frame,cpu_span,0,9.000"),
                                     dict(WARNINGS)["rows_dropped"]),
}


@pytest.mark.parametrize(("kind", "edit"), PER_ROW.items(), ids=[code for code, _ in PER_ROW])
def test_each_warning_given_per_row_is_counted(capsys, tmp_path, kind, edit):
    """FLED-0105, § 4.8: each code a file may give on many rows or frames
    is one entry, counted, and one sentence; a second file's are its own."""
    first = edited(tmp_path, edit)
    second = first.with_name("second.csv")
    second.write_bytes(first.read_bytes())
    out = run_check(capsys, first, second)[1]
    entries = [(w["message"].split(", line")[0], w.get("count"), w.get("rule")) for w in out["warnings"]
               if (w["code"], w.get("rule")) == kind]
    assert entries == [(str(first), 2, kind[1]), (str(second), 2, kind[1])]
    assert sum(s.endswith("(1 more like it).") for s in out["summary"]) == 2


def test_each_rule_has_its_own_sentence(capsys, tmp_path):
    """FLED-0105: a forgiven static number and two forgiven rows are two
    kinds of warning, so in check's and report's summaries the static
    line's sentence counts only itself."""
    rows, static = PER_ROW[("forgiven_breach", "row_quoting")], FORGIVEN["a static number past a double"]
    path = edited(tmp_path, each(rows, static))  # rows first: the static line moves them
    code, out = run_check(capsys, path)
    assert code == 0
    assert cli.main(["report", "--json", str(path)]) == 0
    for summary in (out["summary"], json.loads(capsys.readouterr().out)["summary"]):
        forgiven = [s for s in summary if "forgives it" in s]
        assert [s.endswith("(1 more like it).") for s in forgiven] == [False, True]


@pytest.mark.parametrize("ending", ["\n", "\r\n"], ids=["LF", "CRLF"])
def test_header_may_be_padded(capsys, tmp_path, ending):
    """INV-97 (Vestige): spaces after a `# frameledger` line's closing
    brace are ignored, so a writer can rewrite the header in place, at
    the same length, once the run's `end` and `peak` are known. The
    spaces sit before the line's ending, LF or CRLF (UT Ants)."""
    import ledger

    plain = FIXTURES / "schema-1.csv"
    lines = plain.read_text(encoding="utf-8").splitlines()
    padded = tmp_path / "padded.csv"
    padded.write_bytes("".join((line + " " * 200 if line.startswith("# frameledger") else line) + ending
                               for line in lines).encode())
    code, out = run_check(capsys, padded)
    assert (code, found(out), out["warnings"]) == (0, [], [])
    assert ledger.read(padded).header == ledger.read(plain).header
    assert ledger.read(padded).close == ledger.read(plain).close


def test_windows_paths_read():
    """S11: a header carrying Windows paths reads, backslashes intact."""
    import ledger

    run = ledger.read(FIXTURES / "schema-1.csv")
    assert run.header["scene"] == "C:\\Games\\Vestige\\scenes\\atrium.json"


def test_several_files(capsys, tmp_path):
    """One exit code for many files: a breach gives 1, an unreadable file 3."""
    good, bad = FIXTURES / "schema-1.csv", FIXTURES / "zero-wall.csv"
    assert run_check(capsys, good, good)[0] == 0
    code, out = run_check(capsys, good, bad)
    assert (code, [f["path"] for f in out["result"]["files"]]) == (1, [str(good), str(bad)])
    code, out = run_check(capsys, good, bad, tmp_path / "absent.csv")
    assert (code, out["verdict"]) == (3, "error")
    assert [w["code"] for w in out["warnings"]] == ["file_error"]


# Review findings A22 and A44 to A47

def with_static(tmp_path, expected: str, found: str) -> tuple[Path, Path]:
    """schema-1.csv twice, one edit each: the expected file and the FILE."""
    text = (FIXTURES / "schema-1.csv").read_text(encoding="utf-8")
    paths = tmp_path / "expected.csv", tmp_path / "found.csv"
    for path, static in zip(paths, (expected, found), strict=True):
        lines = text.split("\n")
        lines.insert(1, f"# frameledger-static {static}")
        path.write_text("\n".join(line for i, line in enumerate(lines)
                                  if i == 1 or not line.startswith("# frameledger-static")), encoding="utf-8")
    return paths


@pytest.mark.parametrize("expected, written", [("1e400", "1e500"), ('"5"', "1e400"), ("NaN", "1.0")])
def test_expect_keeps_a_number_that_is_not_finite_as_its_text(capsys, tmp_path, expected, written):
    paths = with_static(tmp_path, f'{{"tris":{expected}}}', f'{{"tris":{written}}}')
    code, out = run_check(capsys, "--expect", *paths)
    assert code == 1
    assert [d["where"] for d in out["result"]["expect"]["differences"]] == ["static.tris"]


def test_expect_names_an_empty_key_as_a_key(capsys, tmp_path):
    paths = with_static(tmp_path, '{"":"1"}', '{"":"2"}')
    code, out = run_check(capsys, "--expect", *paths)
    assert code == 1
    assert [d["where"] for d in out["result"]["expect"]["differences"]] == ["static."]
    assert any("the static line's ''" in s for s in out["summary"]), out["summary"]
    assert cli.main(["check", "--expect", *map(str, paths)]) == 1
    assert '  static.: expected "1", found "2"' in capsys.readouterr().out.splitlines()


@pytest.mark.parametrize("gzipped", [False, True])
def test_expect_that_cannot_be_read_gives_the_whole_result(capsys, tmp_path, gzipped):
    data = (FIXTURES / "schema-1.csv").read_bytes()
    path = tmp_path / "run.csv"
    path.write_bytes(gzip.compress(data) if gzipped else data)
    code, out = run_check(capsys, "--expect", tmp_path / "missing.csv", path)
    assert (code, out["verdict"]) == (3, "error")
    assert [w["code"] for w in out["warnings"]][-1] == "file_error"
    assert any("missing.csv" in s for s in out["summary"]), out["summary"]


@pytest.mark.parametrize("command, code", [(["check", "run.csv"], 3), 
    (["bisect", "--tested", "run.csv", "--measure", "frame/wall", "--kind", "view", "--bad-above", "1"], 128)])
def test_an_interrupt_is_a_sentence_not_a_traceback(capsys, monkeypatch, command, code):
    def interrupted(*_):
        raise KeyboardInterrupt

    monkeypatch.setattr(cli, "_check", interrupted)
    monkeypatch.setattr(cli, "_bisect", interrupted)
    assert cli.main(command) == code
    assert capsys.readouterr().err == "frameledger: stopped by an interrupt\n"
