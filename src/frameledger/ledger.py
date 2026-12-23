"""Read one run file into a Run, listing every way it breaks the format.

The format is docs/specs/FLED-0001-run-file-format.md § 4. A file that
cannot be read at all, or whose schema is newer than this analyser's,
raises LedgerError. Anything else wrong with it is a Breach on the Run,
so `check` can list them all; other commands refuse a Run with any.

It also holds what every frameledger text file shares: raw_lines and
text_lines split one into lines, and keyword_header reads a keyword
file's first line (a baseline or budget file).
"""

from __future__ import annotations

import csv
import io
import json
import math
import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from typing import NamedTuple

import quoting

SCHEMA = 1
COLUMNS = "run_id,segment,frame,category,name,depth,value"
HEADER, STATIC, CLOSE = "# frameledger ", "# frameledger-static ", "# frameledger-close "
BOM = b"\xef\xbb\xbf"
NOT_UTF8 = "the line is not UTF-8 text"
GZIP_MAGIC = b"\x1f\x8b"  # the two bytes every gzip file starts with (RFC 1952)
GZIPPED = "the file is gzip-compressed, not a run file: decompress it first (gunzip, or 7-Zip on Windows)"

NAME_MAX = 64
RUN_ID_MAX = 64  # bytes; one over it warns forgiven_breach in schema 1, never a breach (FLED-0128)
PART_MAX = 32  # category; segment kind; segment id
VALUE_LIMIT = 1_000_000_000_000  # 1 000 000 000, in thousandths
DIGITS_MAX = 20  # any 64-bit counter fits, and int() raises past 4300 digits

FRAME_NAMES = {"cpu_span", "gpu_span", "wall", "fence_wait", "present_wait", "shown_interval"}
# § 4.4's shown frames (FLED-0132): a frame reached the screen with an
# interval, or was never shown.
SHOWN = ("frame", "shown_interval")
NOT_DISPLAYED = ("event", "not_displayed")
SIGNED_CATEGORIES = {"frame", "cpu", "gpu"}  # milliseconds, where a negative is a clock fault

NAME_RE = re.compile(r"[A-Za-z0-9_./-]+")
CATEGORY_RE = re.compile(r"frame|cpu|gpu|mem|event|ext\.[A-Za-z0-9_./-]+")
VALUE_RE = re.compile(rf"(-?)([0-9]{{1,{DIGITS_MAX}}})\.([0-9]{{3}})")
# U+0000-U+001F and U+007F-U+009F, a segment's forbidden characters (§ 4.4);
# not § 4.8's wider list of what plain text shows as an escape
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")
COUNT_RE = re.compile(rf"[0-9]{{1,{DIGITS_MAX}}}")
HASH_RE = re.compile(r"sha256:[0-9A-Fa-f]{64}|md5:[0-9A-Fa-f]{32}")
# A row as § 4.4 quotes it (RFC 4180): each field either quoted whole,
# with a quote inside written twice, or holding no quote at all.
_FIELD = r'(?:"[^"]*(?:""[^"]*)*"|[^,"]*)'
QUOTED_ROW_RE = re.compile(rf"{_FIELD}(?:,{_FIELD})*")
ROW_FIELD_RE = re.compile(rf"(?:\A|,)({_FIELD})")  # one field of a row QUOTED_ROW_RE matches
UTC_RE = re.compile(rf"[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}T[0-9]{{2}}:[0-9]{{2}}:[0-9]{{2}}(\.[0-9]{{1,{DIGITS_MAX}}})?Z")


class LedgerError(Exception):
    """A file or argument problem: what was wrong and where."""

    def __init__(self, message: str, path: str | None = None, line: int | None = None):
        where = path if line is None else f"{path}, line {line}"
        super().__init__(f"{where}: {message}" if path else message)
        self.reason, self.path, self.line = message, path, line


@dataclass(frozen=True)
class Breach:
    line: int
    rule: str
    message: str


@dataclass(frozen=True)
class Notice:
    """A warning: worth a reader's attention, but the file still conforms."""

    code: str
    message: str
    line: int | None = None
    rule: str | None = None  # forgiven_breach's rule (FLED-0040 § 4.3); None on every other warning
    count: int = 1  # how many rows or frames gave it, where one notice stands for them all (FLED-0105)

    def entry(self, message: str | None = None) -> dict:
        """The warning as a result lists it (§ 4.8), `message` in place of
        its own where given; `rule` only where there is one, and `count`
        only above 1, its message then ending "(N more like it)"."""
        entry = {"code": self.code, "message": self.message if message is None else message}
        if self.count > 1:
            entry.update(message=entry["message"] + more_like_it(self.count), count=self.count)
        return entry if self.rule is None else {**entry, "rule": self.rule}

    @classmethod
    def from_entry(cls, entry: dict, prefix: str = "") -> Notice:
        """The Notice an entry() came from, its message opening with
        `prefix`, so a command that lists another's warnings under a name
        of its own keeps their rule and count. The entry's message ends
        in entry()'s "(N more like it)", which is taken off, as entry()
        adds it back. Its line is not kept: an entry has none."""
        count = entry.get("count", 1)
        return cls(entry["code"], prefix + entry["message"].removesuffix(more_like_it(count)),
                   rule=entry.get("rule"), count=count)


def more_like_it(count: int) -> str:
    """What a warning standing for `count` rows or frames adds to its
    message, or to its sentence: " (2 more like it)" for 3, nothing for 1."""
    return f" ({count - 1} more like it)" if count > 1 else ""


class Stop(NamedTuple):
    """Where a run's timeline cannot be built further. As text it reads
    "frame 70 is missing", for a sentence to quote."""

    frame: int  # the first frame that cannot be placed in time
    why: str  # MISSING, NO_WALL, or one of floor_check's reasons on the shown timeline

    def __str__(self) -> str:
        return f"frame {self.frame} {self.why}"


MISSING = "is missing"
NO_WALL = "has no frame/wall row"


# A run holds one per row, and compare holds several runs, so slots, and not
# frozen, which more than triples the time to build one. Never assign to a
# field: generated.py shares a frame's rows between two runs, so use replace.
@dataclass(slots=True)
class Row:
    segment: str
    frame: int
    category: str
    name: str
    depth: int
    thousandths: int  # the value column as an exact integer; ms rows are microseconds
    line: int = field(compare=False)


class Warmup(NamedTuple):
    """The start of a run left out by --warmup-s (§ 4.24)."""
    us: int  # its length, in microseconds
    frames: dict[int, dict[tuple[str, str], Row]]  # the run's frames before any were left out for it
    # What stops the timeline inside it, so that frames after the stop may
    # have been left out by mistake; None when nothing does.
    unsure: Stop | None


@dataclass
class Run:
    path: str = field(compare=False)
    header: dict | None = None
    static: dict | None = None
    close: dict | None = None
    # Rows joined on (run_id, frame) whatever order they came in; one
    # run_id per file, so the key is the frame, then (category, name).
    frames: dict[int, dict[tuple[str, str], Row]] = field(default_factory=dict)
    breaches: list[Breach] = field(default_factory=list)
    notices: list[Notice] = field(default_factory=list)
    # § 4.20, set by generated.application_frames and empty on a run read as
    # written: the frame numbers left out as generated, so they are no hole;
    # when the timeline starts, after the generated frames before the first
    # frame kept; and why that start is unknown, or None. warmup.without sets
    # the last two again, for the first frame it keeps (§ 4.24).
    left_out: frozenset[int] = frozenset()
    start_us: int = 0
    start_unknown: Stop | None = None
    # The frames as written, where generated.application_frames or
    # warmup.without left some out; None when `frames` are them. § 4.9's shown_wall_mismatch reads
    # every frame, generated included.
    written_frames: dict[int, dict[tuple[str, str], Row]] | None = None
    # § 4.24, set by warmup.without; None when no warm-up was left out.
    warmup: Warmup | None = None
    # Figures worked out from the frames, kept so each is worked out once:
    # run_report.costs() keeps {"costs": {by_segment: Costs}} here. Nothing
    # changes a run's frames once read; code that ever does must clear this.
    # Not copied by dataclasses.replace, which builds a run with other
    # frames (generated.py).
    derived: dict = field(default_factory=dict, init=False, repr=False, compare=False)

    def after(self, frame: int) -> int:
        """The frame number that follows `frame`, past any left out as generated."""
        following = frame + 1
        while following in self.left_out:
            following += 1
        return following

    def before(self, frame: int) -> int:
        """The frame number that comes before `frame`, past any left out as generated."""
        preceding = frame - 1
        while preceding in self.left_out:
            preceding -= 1
        return preceding

    @property
    def unknown(self) -> frozenset[str]:
        """The fields the header lists in `unknown` (§ 4.18.1): each holds a
        stand-in, so no reader may compare, match or show its value."""
        return unknown_fields(self.header)


def read(path: str | Path) -> Run:
    """Read one run file. Raises LedgerError only when it cannot be judged."""
    try:
        with open(path, "rb") as stream:
            return read_bytes(stream.read(), str(path))
    except OSError as error:
        raise LedgerError(error.strerror or "cannot be read", str(path)) from error


def read_header(path: str | Path) -> Run:
    """Read a run file's header line alone, so the Run always has a breach
    for what follows it. Raises LedgerError as read() does."""
    try:
        with open(path, "rb") as stream:
            return read_bytes(stream.readline(), str(path))
    except OSError as error:
        raise LedgerError(error.strerror or "cannot be read", str(path)) from error


def read_bytes(data: bytes, path: str) -> Run:
    """Read a run file's contents; `path` names it in breaches and errors."""
    reader = _Reader(Run(path))
    if data.startswith(GZIP_MAGIC):  # refused whole, its lines unread (FLED-0074)
        reader.breach(1, "header", GZIPPED)
        return reader.run
    number = 0
    for number, raw in enumerate(raw_lines(data), start=1):
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            reader.breach(number, "encoding", NOT_UTF8)
            continue
        reader.line(number, text)
    reader.finish(number)
    return reader.run


def raw_lines(data: bytes) -> Iterator[bytes]:
    """A text file's lines, undecoded: a byte-order mark at the start
    skipped (some Windows editors add one), and each line's LF or CRLF
    taken off. A final line ending ends the last line; it does not start
    an empty one. read_bytes takes these, not text_lines, because a run
    file's line that is not UTF-8 is a breach to list, not an error.
    One at a time: a list of a big run's lines outweighs the file."""
    for line in io.BytesIO(data.removeprefix(BOM)):
        yield line.removesuffix(b"\n").removesuffix(b"\r")


def text_lines(data: bytes, path: str, replace: bool = False) -> list[str]:
    """raw_lines(), decoded. Raises LedgerError naming the first line
    that is not UTF-8, unless `replace`, when each invalid byte sequence
    reads as U+FFFD."""
    if replace:
        return [raw.decode("utf-8", errors="replace") for raw in raw_lines(data)]
    texts = []
    for number, raw in enumerate(raw_lines(data), start=1):
        try:
            texts.append(raw.decode("utf-8"))
        except UnicodeDecodeError:
            raise LedgerError(NOT_UTF8, path, number) from None
    return texts


def keyword_header(texts: list[str], path: str, keyword: str, schema: int) -> dict:
    """The JSON object after `keyword` on the first of a keyword file's
    `texts` (a baseline or budget file: § 4.17, § 4.12). Raises
    LedgerError unless there is a first line holding one object whose
    schema is `schema`."""
    wanted = f"'{keyword} {{\"schema\":{schema}}}'"
    if not texts:
        raise LedgerError(f"the file is empty; its first line must be {wanted}", path)
    found, _, rest = texts[0].partition(" {")
    if found != keyword:
        raise LedgerError(f"the first line must be {wanted}", path, 1)
    try:
        header = json.loads("{" + rest)
    except (ValueError, RecursionError):  # a huge integer is a plain ValueError; deep nesting recurses (UT Ants)
        raise LedgerError("the header is not one JSON object", path, 1) from None
    value = header.get("schema") if isinstance(header, dict) else None
    if type(value) is not int or value != schema:  # not True, not 1.0
        raise LedgerError(f"schema must be {schema}, not {json.dumps(value)}", path, 1)
    return header


class _Kind(NamedTuple):
    """What every row of one category, name and depth shares."""

    key: tuple[str, str]  # (category, name), one copy for all its rows
    depth: int
    lowest: int  # the values, in thousandths, that break no rule and give no warning
    highest: int


def _kind(category: str, name: str, depth: str) -> _Kind:
    """The _Kind of a row whose category, name and depth break no rule. Its
    lowest and highest are _read_row's rules on a value: change both together."""
    lowest, highest = 1 - VALUE_LIMIT, VALUE_LIMIT - 1
    if (category, name) == ("frame", "wall"):
        lowest = 1
    elif (category, name) == ("event", "generated"):
        lowest = highest = 1000
    elif category in SIGNED_CATEGORIES:
        lowest = 0
    return _Kind((category, name), int(depth), lowest, highest)


class _Reader:
    """One pass over the lines: header, optional static line, column line,
    rows in any order, then the close line.

    A run repeats a few kinds of row in a few segments, so a row whose
    kind and segment an earlier row proved goes to _usual_row, which checks
    only what is left. It turns away a row with anything to say about it;
    _read_row, which holds every rule and message, reads that one."""

    def __init__(self, run: Run):
        self.run = run
        self.expect = "header"  # then "static", "columns", "rows"
        self.run_id: str | None = None
        self.close_line = 0
        # row_notice's (code, rule): where its first notice is in run.notices,
        # which holds while notices are only appended, as they are while reading.
        self.first_index: dict[tuple[str, str | None], int] = {}
        # What _usual_row takes as proved, filled by _read_row. While kinds is
        # empty it takes no row: before the first row, and after the close line.
        self.kinds: dict[str, _Kind] = {}  # by the row's own text, "category,name,depth"
        self.segments: dict[str, str] = {}  # each segment, to its one shared copy
        # The last frame _usual_row read: its text, its number and its rows.
        # None, not "": a row's frame may be empty, which is a breach.
        self.frame_text: str | None = None
        self.frame = 0
        self.frame_rows: dict[tuple[str, str], Row] = {}

    def breach(self, line: int, rule: str, message: str) -> None:
        self.run.breaches.append(Breach(line, rule, message))

    def notice(self, code: str, message: str, line: int | None = None, rule: str | None = None) -> None:
        self.run.notices.append(Notice(code, message, line, rule))

    def row_notice(self, code: str, message: str, line: int, rule: str | None = None) -> None:
        """A warning a file may give on each of many rows or frames: the
        file's first is kept and the rest only counted, their lines
        dropped, so one repeated fault cannot bury a rarer one (FLED-0105)."""
        index = self.first_index.get((code, rule))
        if index is None:
            self.first_index[(code, rule)] = len(self.run.notices)
            self.notice(code, message, line, rule)
        else:
            self.run.notices[index] = replace(self.run.notices[index], count=self.run.notices[index].count + 1)

    def line(self, number: int, text: str) -> None:
        if self.kinds and self._usual_row(number, text):
            return
        if self.close_line:
            self.breach(number, "close", "a line follows the close line, which must come last")
            return
        if self.expect == "header":
            self.expect = "static"
            if text.startswith(HEADER):
                self.header(number, text[len(HEADER):])
                return
            self.breach(number, "header", "the first line must be the '# frameledger {...}' header")
        if self.expect == "static":
            self.expect = "columns"
            if text.startswith(STATIC):
                self.static(number, text[len(STATIC):])
                return
        if self.expect == "columns":
            self.expect = "rows"
            if text == COLUMNS:
                return
            self.breach(number, "columns", f"the column line must be exactly '{COLUMNS}'")
            # The line is read for what it is when that is plain, so a file
            # that left out its column line is judged on the rest: a close
            # line as the close line, a row-shaped line as the first row.
            # Anything else is dropped.
            row_shaped = text and not text.startswith("#") and text.count(",") == 6
            if not (row_shaped or text.startswith(CLOSE)):
                return
        if text.startswith(CLOSE):
            self.close(number, text[len(CLOSE):])
        elif text.startswith("#"):
            self.breach(number, "comment", "only the header, static and close lines may begin with '#'")
        else:
            self.row(number, text)

    def json_object(self, number: int, rule: str, text: str, large_as_text: bool = False) -> dict | None:
        """The line's JSON object, or None after a breach. `large_as_text`
        keeps a number past a double as TooLarge text: the static line's
        rule alone, since TooLarge is a str and would pass a header's
        string checks (UT Ants, DOOM Ants)."""
        parse_float, parse_int = (float_or_text, int_or_text) if large_as_text else (float, int)
        try:
            value = json.loads(text, parse_constant=_reject_constant, parse_float=parse_float,
                               parse_int=parse_int)
        except ValueError as error:
            self.breach(number, rule, f"not valid JSON: {error}")
            return None
        except RecursionError:  # brackets nested past what json.loads can follow (UT Ants)
            self.breach(number, rule, "not valid JSON: it is nested too deep to read")
            return None
        if not isinstance(value, dict):
            self.breach(number, rule, "must hold one JSON object")
            return None
        return value

    def header(self, number: int, text: str) -> None:
        header = self.json_object(number, "header", text)
        if header is None:
            return
        schema = header.get("schema")
        if _is_int(schema) and schema > SCHEMA:
            raise LedgerError(
                f"the file is schema {schema}, but this analyser reads schema {SCHEMA} and "
                "older; use a newer frameledger",
                self.run.path, number,
            )
        problems = _header_problems(header)
        for problem in problems:
            self.breach(number, "header", problem)
        for name in sorted(header.keys() - HEADER_FIELDS.keys()):
            self.notice("unknown_field", f"the header has a field this format does not define: "
                        f"'{quoting.quoted(name)}'", number)
        if "gpu_busiest_other" in header and gpu_busiest_other(header) is None:
            self.notice("busiest_other_shape", "the header's gpu_busiest_other is not "
                        '{"name": a non-empty string, "gpu_ms": a number above 0}, so it is read as absent',
                        number)
        if "must_match" in header and not _is_must_match(header["must_match"]):
            self.notice("must_match_shape", 'the header\'s must_match is not a list of names like "extra.timing", '
                        "each extra. and up to 64 ASCII letters, digits, points, hyphens or underscores; what is not "
                        "such a name is not checked", number)
        if "shown_clock" in header and not _is_string(header["shown_clock"]):
            self.row_notice("shown_rows", "the header's shown_clock is not a string, so it is read as absent",
                            number)
        listed = unknown_fields(header)
        if listed:
            self.notice("facts_unknown", _facts_unknown_message(listed), number)
        if header.get("inputs") == []:
            self.notice("inputs_empty", "the header lists no inputs, so no compare can tell whether the "
                        "same content was run", number)
        self.run.header = header
        if isinstance(header.get("run_id"), str):
            self.run_id = header["run_id"]
            if self.run_id.startswith("#"):  # only a quoted row can carry it
                self.notice("forgiven_breach", "the run_id begins with #, which a writer must not write; schema 1 "
                            "forgives it", number, "run_id_hash")
            # Releases before FLED-0128 read a longer one, so it warns, never a breach.
            # surrogatepass: JSON can hold a lone surrogate, which a CSV field cannot.
            if len(self.run_id.encode("utf-8", "surrogatepass")) > RUN_ID_MAX:
                self.notice("forgiven_breach", f"the run_id is over {RUN_ID_MAX} bytes, which a writer must not "
                            "write; schema 1 forgives it", number, "run_id_length")

    def static(self, number: int, text: str) -> None:
        static = self.json_object(number, "static", text, large_as_text=True)
        if static is None:
            return
        try:
            finite, too_large = _holds(static, _is_number), _holds(static, _is_too_large)
        except RecursionError:  # json.loads read it, but it nests too deep to walk (ExperiRays)
            self.breach(number, "static", "not valid JSON: it is nested too deep to read")
            return
        if finite:
            self.breach(number, "static", "a statistic must be a JSON string of its exact digits, "
                        "never a JSON number")
        elif too_large:  # releases before FLED-0090 let these pass, so schema 1 only warns
            self.notice("forgiven_breach", "the static line holds a JSON number too large for a double, "
                        "where a statistic must be a string of its digits; schema 1 forgives it, "
                        "and it is shown as its digits, in a JSON string", number, "static_number")
        self.run.static = static

    def close(self, number: int, text: str) -> None:
        self.close_line = number
        self.kinds = {}
        close = self.json_object(number, "close", text)
        if close is None:
            return
        for key in ("rows_dropped", "frames"):
            if not (_is_int(close.get(key)) and close[key] >= 0):
                self.breach(number, "close", f"'{key}' must be a whole number, 0 or more")
                return
        self.run.close = close
        if close["rows_dropped"]:
            self.notice("rows_dropped", f"the writer dropped {quoting.clip(str(close['rows_dropped']))} "
                        "rows because its buffer was full", number)

    def _usual_row(self, number: int, text: str) -> bool:
        """Read a row that breaks no rule and gives no warning, and whose
        kind and segment are proved. False, the run unchanged, for any
        other line. No quote gets past: the row that proved the kind held
        none, its run_id included, and the frame and value are digits."""
        parts = text.split(",", 3)
        if len(parts) != 4:
            return False
        run_id, segment, frame, rest = parts
        kind_text, _, value = rest.rpartition(",")
        kind, segment = self.kinds.get(kind_text), self.segments.get(segment)
        if kind is None or segment is None or run_id != self.run_id or not VALUE_RE.fullmatch(value):
            return False
        key, depth, lowest, highest = kind
        thousandths = int(value.replace(".", ""))
        if not lowest <= thousandths <= highest:
            return False
        if frame != self.frame_text:
            if not COUNT_RE.fullmatch(frame):
                return False
            self.frame_text, self.frame = frame, int(frame)
            self.frame_rows = self.run.frames.setdefault(self.frame, {})
        if key in self.frame_rows:
            return False
        self.frame_rows[key] = Row(segment, self.frame, key[0], key[1], depth, thousandths, number)
        return True

    def row(self, number: int, text: str) -> None:
        """Read one row line. A bad quote is forgiven only on a row that
        breaks no rule of its own; a frame's rules, judged at the end of
        the file, are not the row's."""
        before = len(self.run.breaches)
        self._read_row(number, text)
        if len(self.run.breaches) != before or '"' not in text:
            return
        if text.endswith("\r") and QUOTED_ROW_RE.fullmatch(text):
            # csv drops it here, where the same row unquoted would breach on it
            self.row_notice("forgiven_breach", f"the row '{quoting.clip(text, quoting.LONG_QUOTE)}' ends in a "
                            "carriage return beyond its line ending; schema 1 forgives it", number, "row_quoting")
        elif not QUOTED_ROW_RE.fullmatch(text):
            # read as releases before FLED-0090 read it
            self.row_notice("forgiven_breach", f"the row '{quoting.clip(text, quoting.LONG_QUOTE)}' has a quote "
                            "that RFC 4180 does not allow, outside a quoted field or after its closing quote; "
                            "schema 1 forgives it", number, "row_quoting")

    def _read_row(self, number: int, text: str) -> None:
        try:
            fields = _fields(text)
        except csv.Error as error:  # such as a field longer than csv's limit (ExperiRays)
            self.breach(number, "row", f"the row cannot be read as CSV: {quoting.clip(str(error), 60)}")
            return
        if len(fields) != 7:
            self.breach(number, "row", f"a row has 7 fields; this line has {len(fields) if text else 0}")
            return
        run_id, segment, frame, category, name, depth, value = fields
        problem, thousandths = _row_problem(run_id, segment, frame, category, name, depth, value, self.run_id)
        if problem:
            self.breach(number, *problem)
            return
        # Interned, every row of a kind shares one copy of each string.
        category, name, segment = sys.intern(category), sys.intern(name), sys.intern(segment)
        kind = _kind(category, name, depth)
        row = Row(segment, int(frame), category, name, kind.depth, thousandths, number)
        rows = self.run.frames.setdefault(row.frame, {})
        key = kind.key
        if '"' not in text:
            if category != "frame" or name in FRAME_NAMES:  # any other warns on every row
                self.kinds[f"{category},{name},{depth}"] = kind
            if not CONTROL_RE.search(segment):  # one with a control character warns on every row
                self.segments[segment] = segment
        if key in rows:
            self.breach(number, "duplicate", f"frame {row.frame} already has a {category}/{name} row, "
                        f"on line {rows[key].line}")
            return
        rows[key] = row
        breaches = len(self.run.breaches)
        # From here, a rule on the value is also _kind's lowest or highest, and
        # one that speaks on every row of a kind or segment keeps it from being
        # proved above: _usual_row reads a proved row past these.
        if category == "frame" and name not in FRAME_NAMES:
            self.row_notice("unknown_frame_name", f"'frame/{name}' is not a frame measure this format "
                            "defines", number)
        if category == "frame" and name == "wall" and row.thousandths <= 0:
            self.breach(number, "wall", "frame/wall must be above zero; the timeline cannot be built from it")
        elif (category, name) == ("event", "generated") and row.thousandths != 1000:
            self.breach(number, "generated", f"event/generated must be 1.000, not {value}")
        elif category in SIGNED_CATEGORIES and row.thousandths < 0:
            self.row_notice("negative_value", f"{category}/{name} is negative ({value}) on frame {row.frame}, "
                            "which points to a clock fault", number)
        # Releases before FLED-0128 read it, so it warns, never a breach; a
        # row that breaches is that breach alone, as for row_quoting.
        if len(self.run.breaches) == breaches and CONTROL_RE.search(segment):
            self.row_notice("forgiven_breach", f"the segment '{quoting.quoted(segment)}' holds a control "
                            "character, which a writer must not write; schema 1 forgives it", number,
                            "segment_control")

    def finish(self, line_count: int) -> None:
        if line_count == 0:
            self.breach(1, "header", "the file is empty")
            return
        if self.expect != "rows":
            self.breach(line_count, "columns", f"the column line '{COLUMNS}' is missing")
        last = max(self.run.frames, default=None)
        # A full buffer may drop a frame's CPU rows while its late GPU rows
        # still land, so with drops counted a missing cpu_span is expected.
        dropped = bool(self.run.close and self.run.close["rows_dropped"])
        shown = _ShownRules(self.run)
        previous = None
        for frame, rows in sorted(self.run.frames.items()):
            first_line = min(row.line for row in rows.values())
            if previous is not None and frame != previous + 1:
                missing = f"frame {previous + 1}" if frame == previous + 2 else \
                    f"frames {previous + 1} to {frame - 1}"
                self.row_notice("frame_missing", f"no row names {missing}, so the timeline has a hole "
                                "there", first_line)
            previous = frame
            if ("frame", "cpu_span") not in rows and dropped:
                self.row_notice("cpu_span_missing", f"frame {frame} has no frame/cpu_span row, "
                                "probably among the dropped rows", first_line)
            elif ("frame", "cpu_span") not in rows:
                self.breach(first_line, "cpu_span", f"frame {frame} has no frame/cpu_span row")
            # A wall runs to the next frame's start, so the last frame has none (§ 4.4).
            if ("frame", "wall") not in rows and frame != last:
                self.row_notice("wall_missing", f"frame {frame} has no frame/wall row, so the timeline "
                                "stops there", first_line)
            broken = shown.broken(frame, rows)
            if broken:
                self.row_notice("shown_rows", broken, first_line)
        if not self.close_line:
            self.notice("unfinished", "the file has no close line: the run did not finish, so the "
                        "engine crashed or was killed")
        self.check_frame_count()
        self.run.breaches.sort(key=lambda breach: breach.line)

    def check_frame_count(self) -> None:
        """Warn where the close line's `frames` differs from how many frame
        numbers the rows name (§ 4.5). A file with no frame/wall rows is not
        judged: its rows need not cover every frame. Dropped rows can take
        whole frames, so they excuse a count too high, never one too low."""
        close = self.run.close
        if not close:
            return
        if not any(("frame", "wall") in rows for rows in self.run.frames.values()):
            return
        named = len(self.run.frames)
        if close["frames"] < named or (close["frames"] > named and not close["rows_dropped"]):
            self.notice("frame_count", f"the close line counts {close['frames']} frames but rows name "
                        f"{named} frames", self.close_line)


def shown_clock(header: dict | None) -> str | None:
    """The header's shown_clock, or None when it is absent or not a string,
    which § 4.4 reads as absent."""
    value = (header or {}).get("shown_clock")
    return value if isinstance(value, str) else None


def is_extra_name(name: object) -> bool:
    """Whether `name` names a key of the header's extra, as must_match
    and --override write it: extra.timing."""
    return isinstance(name, str) and EXTRA_NAME.fullmatch(name) is not None


def must_match(header: dict | None) -> list[str]:
    """The extra keys the header's must_match names, as extra.timing; an
    item of another shape is left out, and check warns of it."""
    value = (header or {}).get("must_match")
    return [name for name in value if is_extra_name(name)] if isinstance(value, list) else []


def extra_value(run: Run, name: str) -> object:
    """The value of the extra key `name`, written extra.timing, names; None
    when it is absent or null. LedgerError for one no two runs can be
    compared on: the header's reader lets extra hold a number past a
    double, read as infinity, and any nesting json.loads can follow."""
    value = run.header.get("extra", {}).get(name.removeprefix("extra."))
    try:
        unusable = _holds(value, lambda item: isinstance(item, (int, float)) and not isinstance(item, bool)
                          and not _is_number(item))
    except RecursionError:
        unusable = True
    if unusable:
        raise LedgerError(f"the header's {name} holds a number too large to read, or nests too deep, so runs cannot "
                          "be compared on it", run.path, 1)
    return value


def gpu_busiest_other(header: dict | None) -> dict | None:
    """The header's gpu_busiest_other, or None when it is absent or of
    another shape, which § 4.2 reads as absent."""
    value = (header or {}).get("gpu_busiest_other")
    if (isinstance(value, dict) and isinstance(value.get("name"), str) and value["name"]
            and _is_number(value.get("gpu_ms")) and value["gpu_ms"] > 0):
        return value
    return None


def positive_interval(rows: dict) -> int | None:
    """A frame's frame/shown_interval in thousandths, or None: one of zero
    or less is no time a screen took, so it is warned shown_rows and left
    out of every shown figure (§ 4.8)."""
    row = rows.get(SHOWN)
    return row.thousandths if row is not None and row.thousandths > 0 else None


def first_shown(frames: dict) -> int | None:
    """§ 4.4's first shown frame: the lowest frame with neither
    frame/shown_interval nor event/not_displayed, below every frame with
    an interval; None when a frame with an interval comes before any such
    frame. With no interval at all, the lowest frame with neither row."""
    for number in sorted(frames):
        rows = frames[number]
        if SHOWN in rows:
            return None
        if NOT_DISPLAYED not in rows:
            return number
    return None


def last_shown_row(frames: dict) -> int | None:
    """The highest frame holding either shown row: the frames above it are
    still in flight (§ 4.4). None when no frame holds one."""
    return max((n for n, rows in frames.items() if SHOWN in rows or NOT_DISPLAYED in rows), default=None)


class _ShownRules:
    """§ 4.4's rules on each frame's shown rows, which warn shown_rows,
    never a breach. Built once the rows are all read, since a source may
    write a frame's row after later frames' (§ 4.1)."""

    def __init__(self, run: Run):
        self.clock = shown_clock(run.header)
        self.first = first_shown(run.frames)
        self.last_held = last_shown_row(run.frames)
        self.lowest_interval = min((n for n, rows in run.frames.items() if SHOWN in rows), default=None)

    def broken(self, frame: int, rows: dict) -> str | None:
        """The first rule `frame` breaks, as a warning's message, or None:
        one warning per frame, however many rules it breaks."""
        interval, dropped = rows.get(SHOWN), rows.get(NOT_DISPLAYED)
        has_interval, has_dropped = interval is not None, dropped is not None
        sourced = self.clock not in (None, "none")
        # Whatever shown_clock says but none, under which every row warns below.
        if self.clock != "none" and frame == self.lowest_interval and self.first is None:
            return (f"frame {frame} has the lowest frame/shown_interval, but no frame below it lacks both "
                    "shown rows, so the run has no first shown frame")
        if has_interval and has_dropped:
            return f"frame {frame} has both frame/shown_interval and event/not_displayed"
        if has_dropped and dropped.thousandths != 1000:
            return (f"frame {frame}'s event/not_displayed is {_text(dropped.thousandths)}, not 1.000; "
                    "it is still read as not shown")
        if has_interval and interval.thousandths <= 0:
            return (f"frame {frame}'s frame/shown_interval is {_text(interval.thousandths)}; an interval "
                    "is above zero")
        if self.clock == "none" and (has_interval or has_dropped):
            return f"frame {frame} has a shown row, but shown_clock is 'none', which writes none"
        in_flight = self.last_held is None or frame > self.last_held
        if sourced and not (has_interval or has_dropped) and frame != self.first and not in_flight:
            return (f"frame {frame} has neither frame/shown_interval nor event/not_displayed, so whether "
                    "it reached the screen is unknown")
        return None


def _text(thousandths: int) -> str:
    """A value as a row writes it: -1500 is "-1.500"."""
    sign = "-" if thousandths < 0 else ""
    whole, part = divmod(abs(thousandths), 1000)
    return f"{sign}{whole}.{part:03d}"


def frame_segment(rows: dict) -> str:
    """A frame's segment (§ 4.8): its frame/cpu_span row's, or else its
    first row's. `rows` is one entry of Run.frames; one left with no row,
    its only wall taken away (§ 4.20), has none."""
    row = rows.get(("frame", "cpu_span")) or min(rows.values(), key=lambda r: r.line, default=None)
    return "" if row is None else row.segment


def _row_problem(run_id, segment, frame, category, name, depth, value,
                 header_run_id) -> tuple[tuple[str, str] | None, int | None]:
    """((rule, message), None) for the first rule a row's fields break;
    otherwise (None, its value in thousandths). One function does both so
    the value is parsed once."""
    problem = _field_problem(run_id, segment, frame, category, name, depth, header_run_id)
    if problem:
        return problem, None
    parts = VALUE_RE.fullmatch(value)
    if not parts:
        return ("value", f"value '{quoting.clip(value)}' must be a decimal number of at most {DIGITS_MAX} whole "
                "digits, with '.' as the point and exactly three places after it"), None
    thousandths = _thousandths(parts)
    if abs(thousandths) >= VALUE_LIMIT:
        return ("value", f"value '{quoting.clip(value)}' must be below {VALUE_LIMIT // 1000} in size"), None
    return None, thousandths


def _field_problem(run_id, segment, frame, category, name, depth, header_run_id):
    """The first rule a row's fields other than its value break, as
    (rule, message), or None."""
    if header_run_id is not None and run_id != header_run_id:
        return "run_id", f"run_id '{quoting.clip(run_id)}' differs from the header's '{quoting.clip(header_run_id)}'"
    if segment:
        kind, colon, ident = segment.partition(":")
        if not (colon and kind and ident):
            return "segment", f"segment '{quoting.clip(segment)}' must be '<kind>:<id>' or empty"
        if len(kind.encode()) > PART_MAX or len(ident.encode()) > PART_MAX:
            return "segment", f"a segment's kind and id are at most {PART_MAX} bytes each"
    if not COUNT_RE.fullmatch(frame):
        return "frame", (f"frame '{quoting.clip(frame)}' must be a whole number, 0 or more, of at most "
                         f"{DIGITS_MAX} digits")
    if not CATEGORY_RE.fullmatch(category) or len(category) > PART_MAX:
        return "category", (f"category '{quoting.clip(category)}' must be frame, cpu, gpu, mem, event or "
                            f"ext.<engine>, at most {PART_MAX} bytes")
    if not NAME_RE.fullmatch(name) or len(name) > NAME_MAX:
        return "name", (f"name '{quoting.clip(name)}' must be 1 to {NAME_MAX} ASCII letters, digits "
                        "and '_ . / -'")
    if not COUNT_RE.fullmatch(depth):
        return "depth", (f"depth '{quoting.clip(depth)}' must be a whole number, 0 or more, of at most "
                         f"{DIGITS_MAX} digits")
    return None


def _thousandths(parts: re.Match) -> int:
    """A VALUE_RE match's value as an exact integer of thousandths."""
    sign, whole, places = parts.groups()
    magnitude = int(whole) * 1000 + int(places)
    return -magnitude if sign else magnitude


def _fields(text: str) -> list[str]:
    """A row line's fields. csv refuses a NUL (before 3.11) or an inner
    carriage return that a row without a quote may hold, so a well quoted
    row holding one is split here."""
    if '"' not in text:
        return text.split(",")
    body = text.rstrip("\r")
    if ("\r" in body or "\x00" in body) and QUOTED_ROW_RE.fullmatch(body):
        return [field[1:-1].replace('""', '"') if field.startswith('"') else field
                for field in ROW_FIELD_RE.findall(body)]
    return next(csv.reader([text]))


def _reject_constant(name: str) -> None:
    raise ValueError(f"{name} is not a JSON number")


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value) -> bool:
    if not (_is_int(value) or isinstance(value, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:  # a whole number too large for a float, such as 10**400 (DOOM Ants)
        return False


class TooLarge(str):
    """A JSON number past a double's range, such as 1e400, kept as its
    text: a result's JSON has no infinity to write it as (FLED-0090)."""


def float_or_text(text: str) -> float | TooLarge:
    value = float(text)
    return value if math.isfinite(value) else TooLarge(text)


def int_or_text(text: str) -> int | TooLarge:
    """A whole number, or TooLarge past a double's range, such as 10**400.
    int() still refuses past 4300 digits, which json.loads reports."""
    value = int(text)
    return value if _is_number(value) else TooLarge(text)


def _is_too_large(value) -> bool:
    return isinstance(value, TooLarge)


def _holds(value, test) -> bool:
    """Whether any value in `value`, at any depth, passes `test`."""
    if isinstance(value, dict):
        return any(_holds(item, test) for item in value.values())
    if isinstance(value, list):
        return any(_holds(item, test) for item in value)
    return test(value)


def _is_schema(value) -> bool:
    return _is_int(value) and value >= 1


def _is_string(value) -> bool:
    return isinstance(value, str)


def _is_names(value) -> bool:
    """A list of strings, none empty or all spaces: such a name says nothing
    (Vestige, DOOM Ants)."""
    return isinstance(value, list) and all(_is_string(item) and item.strip() for item in value)


def _is_bool(value) -> bool:
    return isinstance(value, bool)


def _is_object(value) -> bool:
    return isinstance(value, dict)


def _is_tool(value) -> bool:
    return isinstance(value, dict) and all(isinstance(value.get(k), str) for k in ("name", "version"))


def _is_resolution(value) -> bool:
    return isinstance(value, list) and len(value) == 2 and all(_is_int(v) and v > 0 for v in value)


def _is_display(value) -> bool:
    return value in ("onscreen", "headless", "offscreen")


def _is_power(value) -> bool:
    return value in ("mains", "battery")


def _is_input(value) -> bool:
    return (isinstance(value, dict) and isinstance(value.get("name"), str)
            and isinstance(value.get("hash"), str) and bool(HASH_RE.fullmatch(value["hash"]))
            and _is_int(value.get("bytes")) and value["bytes"] >= 0)


def _is_inputs(value) -> bool:
    return isinstance(value, list) and all(_is_input(item) for item in value)


def start_time(utc: str) -> tuple[datetime, Fraction]:
    """A started_utc as a sortable value: the whole seconds, then the
    fraction. ValueError when it is not § 4.2's shape or names no real date
    and time, such as month 13 or second 60.

    UTC_RE must run first: strptime alone accepts "2026-1-1", spaces and
    non-ASCII digits. Up to DIGITS_MAX fraction digits, which Python 3.10's
    fromisoformat does not read."""
    if not UTC_RE.fullmatch(utc):
        raise ValueError("not the shape YYYY-MM-DDTHH:MM:SS, optional fraction digits, Z")
    whole, _, fraction = utc.rstrip("Z").partition(".")
    return datetime.strptime(whole, "%Y-%m-%dT%H:%M:%S"), Fraction(f"0.{fraction or 0}")  # no fraction: 0


def _is_utc(value) -> bool:
    if not isinstance(value, str):
        return False
    try:
        start_time(value)
    except ValueError:  # start_time raises it for a wrong shape and for an impossible date alike (Vestige)
        return False
    return True


def _is_span(value) -> bool:
    return isinstance(value, dict) and all(_is_number(value.get(k)) for k in ("start", "end"))


def _is_rate(value) -> bool:
    """A number above 0, such as a display's refresh rate."""
    return _is_number(value) and value > 0


def _is_peaked_span(value) -> bool:
    """A span that may also carry a `peak` (§ 4.2, FLED-0030)."""
    return _is_span(value) and ("peak" not in value or _is_number(value["peak"]))


# A key of the header's extra, whole and not nested. The characters are
# those that need no quoting in a sentence or on a command line.
EXTRA_NAME = re.compile(r"extra\.[A-Za-z0-9_.-]{1,64}")


def _is_must_match(value) -> bool:
    return isinstance(value, list) and all(is_extra_name(name) for name in value)


# § 4.18.1: the required fields a header may list in `unknown`. An optional
# field is never listed, since leaving it out already says it is unknown.
UNKNOWABLE = ("commit", "dirty", "build_type", "device", "renderer", "driver", "api", "resolution",
              "render_scale", "vsync", "pipelined", "display", "scene")


def unknown_fields(header: dict | None) -> frozenset[str]:
    """The fields `header` lists in `unknown`; none when the list is absent
    or breaks the format, so a bad list never hides a value."""
    value = (header or {}).get("unknown")
    return frozenset(value) if _is_unknown(value) else frozenset()


def _facts_unknown_message(listed: frozenset[str]) -> str:
    """facts_unknown's message, naming the § 4.9 warnings trust.py skips
    on a listed field."""
    names = [name for name in UNKNOWABLE if name in listed]
    skipped = ["debug_build"] if "build_type" in listed else []
    unseen = [field for field in ("renderer", "device") if field in listed]
    if unseen:
        skipped.append("software_renderer" + ("" if len(unseen) == 2 else f" on the {unseen[0]}"))
    message = f"the header does not know its {quoting.listed_names(names)}; each holds a stand-in"
    if skipped:
        message += f", so {quoting.listed_names(skipped)} {'is' if len(skipped) == 1 else 'are'} not judged"
    return message


def _is_unknown(value) -> bool:
    return (isinstance(value, list) and all(isinstance(name, str) and name in UNKNOWABLE for name in value)
            and len(set(value)) == len(value))


# Each header field: (required, test, what the test wants), per § 4.2.
HEADER_FIELDS = {
    "schema": (True, _is_schema, "a whole number, 1 or more"),
    "run_id": (True, _is_string, "a string"),
    "engine": (True, _is_string, "a string"),
    "tool": (True, _is_tool, 'an object {"name": string, "version": string}'),
    "build_type": (True, _is_string, "a string"),
    "commit": (True, _is_string, "a string"),
    "dirty": (True, _is_bool, "true or false"),
    "device": (True, _is_string, "a string"),
    "renderer": (True, _is_string, "a string"),
    "driver": (True, _is_string, "a string"),
    "api": (True, _is_string, "a string"),
    "resolution": (True, _is_resolution, "[width, height] in whole pixels"),
    "render_scale": (True, _is_number, "a number"),
    "vsync": (True, _is_bool, "true or false"),
    "pipelined": (True, _is_bool, "true or false"),
    "display": (True, _is_display, "onscreen, headless or offscreen"),
    "scene": (True, _is_string, "a string"),
    "inputs": (True, _is_inputs, 'a list of {"name", "hash": "sha256:<hex>" or "md5:<hex>", "bytes"}'),
    "started_utc": (True, _is_utc, "a real UTC date and time, written as 2026-10-24T12:00:00Z"),
    "tier": (False, _is_string, "a string"),
    "ray_tracing": (False, _is_bool, "true or false"),
    "frames_in_flight": (False, _is_int, "a whole number"),
    "settling_frames": (False, _is_int, "a whole number"),
    "settled_frames": (False, _is_int, "a whole number"),
    "pinned": (False, _is_object, "an object"),
    "gpu_tick_ns": (False, _is_number, "a number"),
    "load": (False, _is_peaked_span, '{"start": number, "end": number}, and an optional "peak": number'),
    "gpu_busy_pct": (False, _is_peaked_span,
                     '{"start": number, "end": number}, and an optional "peak": number'),
    "gpu_clock_mhz": (False, _is_span, '{"start": number, "end": number}'),
    "os": (False, _is_string, "a string"),
    "sanitizers": (False, _is_names, "a list of strings, none empty or blank"),
    "cpu_governor": (False, _is_string, "a string"),
    "turbo": (False, _is_bool, "true or false"),
    "power": (False, _is_power, "mains or battery"),
    "cpu_clock_mhz": (False, _is_span, '{"start": number, "end": number}'),
    "cpu_temp_c": (False, _is_peaked_span, '{"start": number, "end": number}, and an optional "peak": number'),
    "gpu_temp_c": (False, _is_peaked_span, '{"start": number, "end": number}, and an optional "peak": number'),
    "throttled": (False, _is_bool, "true or false"),
    # Any value: one of another shape warns busiest_other_shape and reads as absent (§ 4.2).
    "gpu_busiest_other": (False, lambda value: True, 'any value; only {"name", "gpu_ms"} names a program'),
    # Any value: one of another shape warns must_match_shape (§ 4.2).
    "must_match": (False, lambda value: True, "any value; only a list of names like extra.timing is checked"),
    # Any value: one that is not a string warns shown_rows and reads as absent (§ 4.4).
    "shown_clock": (False, lambda value: True, "any value; only a string names a source"),
    "present_mode": (False, _is_string, "a string"),
    "refresh_hz": (False, _is_rate, "a number above 0"),
    "unknown": (False, _is_unknown, "a list of field names, none twice, from: " + ", ".join(UNKNOWABLE)),
    "extra": (False, _is_object, "an object"),
}


def _header_problems(header: dict) -> list[str]:
    problems = []
    for name, (required, test, wanted) in HEADER_FIELDS.items():
        if name not in header:
            if required:
                problems.append(f"the header has no '{name}' field")
        elif not test(header[name]):
            problems.append(f"the header's '{name}' must be {wanted}")
    return problems
