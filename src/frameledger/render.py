"""Turn a command's result into plain text, Markdown or JSON.

All three come from the one result dict cli.py builds, so they cannot
disagree: text and Markdown open with the result's `summary` sentences,
in order. Each command's body is a list of blocks, a line of prose or a
Table, which the text and the Markdown each lay out in their own way
(docs/specs/FLED-0001-run-file-format.md § 4.8).
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from decimal import ROUND_CEILING, Decimal

# § 4.8: no text line wider than this. The list layouts fit to it; nothing
# fits a column table to it, so a column widened by hand can break the rule.
WIDTH = 100
GAP = 2  # spaces between a per-run table's columns
MEASURE_WIDTH = 40  # a compare's measure column, unless a long verdict needs some of it
STATIC_LINES = 20  # the text lists this many static facts; --json lists every one
UNCHANGED_LINES = 20  # a compare's unchanged measures shown per unit; --json has every one
RUN_COLUMN = 8  # a run name's width in the text, as wide as tested-1; bisect widens it for tested-10 on
SLOW_FRAMES = 10  # the text lists this many; --json lists every one
MOST_RUNS = 100  # settling.MOST_RUNS, the most a set may have under --settle; this file imports no other
MOVED_PAIRS = 10  # the pairs --pair-by's text lists; --json lists every one
WINDOW_SEGMENTS = 64  # a failing window's segments: what floor's three columns before it leave of WIDTH


def _same(text: str) -> str:
    return text


@dataclass
class Column:
    header: str
    width: int = 0  # the text pads the column to this; 0 leaves it unpadded
    right: bool = False  # aligned right, in text and in Markdown
    fit: Callable[[str], str] = _same  # how the text shortens a long cell


@dataclass
class Table:
    title: str | None
    columns: list[Column]
    rows: list[list[str]]
    # The text's own layout of the rows, for a table it prints as a list
    # rather than in columns. None lays the text out in columns, header first.
    # Markdown ignores it: every table is a pipe table there.
    text_layout: Callable[[Table], list[str]] | None = None


Block = str | Table  # a str is one line of prose; "" is a blank line in the text


def to_json(result: dict) -> str:
    """Raises ValueError on a NaN or an infinity: JSON holds neither, and
    json.dumps would print one as a word no parser reads."""
    return json.dumps(result, indent=2, allow_nan=False) + "\n"


# What a terminal obeys or hides instead of showing: Unicode's control
# characters, its line and paragraph separators, the marks that set text
# direction, which can show a line's letters in another order than they
# were written (Vestige, UT Ants), and the invisible characters no script
# needs: the zero-width space, the word joiner and its neighbours, and the
# byte-order mark. The zero-width joiner and non-joiner stay: Persian and
# emoji are written with them.
_UNPRINTED = re.compile("[\x00-\x1f\x7f-\x9f\u061c\u200b\u200e\u200f\u2028\u2029\u202a-\u202e"
                        "\u2060-\u2064\u2066-\u2069\ufeff]")
_SHORT_ESCAPES = {"\n": "\\n", "\r": "\\r", "\t": "\\t"}


def visible(line: str) -> str:
    """One line of plain text with each character a terminal would obey
    shown as an escape, `\\n`, `\\x1b` or `\\u202e`, so text from a run file
    or a path cannot start a line of its own, clear the screen or reorder
    what is read (§ 4.8, DOOM Ants). A backslash is left single: a Windows
    path must stay one that can be copied. So in a path a real line break
    reads as the typed characters `\\n` do; --json tells them apart."""
    def escape(m: re.Match) -> str:
        code = ord(m[0])
        return _SHORT_ESCAPES.get(m[0]) or (f"\\x{code:02x}" if code < 0x100 else f"\\u{code:04x}")
    return _UNPRINTED.sub(escape, line)


def to_text(result: dict) -> str:
    """§ 4.8's plain text. Every line passes through `visible` here, the
    one place the text's lines are joined."""
    lines = list(result["summary"])
    body = _text_lines(body_blocks(result))
    if body:
        lines += ["", *body]
    return "\n".join(map(visible, lines)) + "\n"


def to_markdown(result: dict) -> str:
    """§ 4.8's Markdown: the sentences as a list, then each block apart."""
    sentences = "\n".join(f"- {_line_start(_escape(s))}" for s in result["summary"])
    parts = [sentences, *(_markdown_block(block) for block in body_blocks(result))]
    return "\n\n".join(part for part in parts if part) + "\n"


def body_blocks(result: dict) -> list[Block]:
    """What follows a result's opening sentences: its command's lines and tables."""
    return _BODIES.get(result["command"], _no_body)(result)


def _text_lines(blocks: list[Block]) -> list[str]:
    lines = []
    for block in blocks:
        if isinstance(block, str):
            lines.append(block)
            continue
        if block.title is not None:
            lines.append(block.title)
        lines += block.text_layout(block) if block.text_layout else _column_lines(block)
    return lines


def _column_lines(table: Table) -> list[str]:
    def line(cells: list[str]) -> str:
        return "  " + "  ".join(f"{c.fit(cell):>{c.width}}" if c.right else f"{c.fit(cell):<{c.width}}"
                                for c, cell in zip(table.columns, cells, strict=True))
    return [line([c.header for c in table.columns]), *map(line, table.rows)]


# Markdown (§ 4.8). A backslash before each of these, so engine text such as
# a path or a static value cannot format the output or split a cell. An
# underscore inside a word cannot format, so shadow_map stays as it is.
_ALNUM = r"[^\W_]"  # a letter or a digit, not an underscore
_SPECIAL = re.compile(rf"[\\`*~&<\[\]|$]|(?<!{_ALNUM})_|_(?!{_ALNUM})")
# What would make a line a heading, a quotation or a list. All but > need a
# space or the line's end after them, so "100.0% of frames" and "-c.csv"
# are left as they are.
_LIST_OR_HEADING = re.compile(r"^(?:(?P<mark>>|#{1,6}(?=\s|$)|[+-](?=\s|$))"
                              r"|(?P<number>\d+)(?P<dot>[.)])(?=\s|$))")
NBSP = "\u00a0"


# A line break in a path or a static value would end a table row or a
# sentence's list item early (Vestige), and a direction mark would reorder a
# sentence as rendered. Plain text's list, so the two cannot drift (FLED-0073).
# Each becomes a space, not plain text's escape: an escape's backslash would
# need escaping again for Markdown, and --json holds what was there. The
# two-character line break comes first, so it is one space and not two.
_CONTROL = re.compile(r"\r\n|" + _UNPRINTED.pattern)


def _escape(text: str) -> str:
    return _SPECIAL.sub(lambda m: "\\" + m[0], _CONTROL.sub(" ", text))


def _line_start(text: str) -> str:
    """Escape what would turn a line opening with it into a heading, a
    quotation, a list or code: a sentence can open with a path or a run
    name. Leading spaces become no-break spaces, which Markdown does not
    read as an indent, so nothing after them can open a list (DOOM Ants)."""
    indent = len(text) - len(text.lstrip(" "))
    if indent:
        return NBSP * indent + text[indent:]

    def escaped(m: re.Match) -> str:
        if m["mark"]:
            return "\\" + m["mark"]
        return m["number"] + "\\" + m["dot"]
    return _LIST_OR_HEADING.sub(escaped, text, count=1)


def _markdown_block(block: Block) -> str:
    if isinstance(block, str):  # the text's blank lines are the gaps between blocks
        return _line_start(_escape(block.strip()))
    title = [] if block.title is None else [_line_start(_escape(block.title)), ""]
    return "\n".join(title + _pipe_table(block))


def _pipe_table(table: Table) -> list[str]:
    """Padded so the pipes line up unrendered. Nothing is cut."""
    kept = shown_columns(table)
    right = [table.columns[i].right for i in kept]
    header = [_cell(table.columns[i].header) for i in kept]
    rows = [[_cell(row[i]) for i in kept] for row in table.rows]
    widths = [max(3, len(cell), *(len(row[k]) for row in rows)) for k, cell in enumerate(header)]

    def line(cells: list[str]) -> str:
        return "| " + " | ".join(cell.rjust(w) if r else cell.ljust(w)
                                 for cell, w, r in zip(cells, widths, right, strict=True)) + " |"
    rule = "| " + " | ".join("-" * (w - 1) + ":" if r else "-" * w for w, r in zip(widths, right, strict=True)) + " |"
    return [line(header), rule, *map(line, rows)]


def shown_columns(table: Table) -> list[int]:
    """The columns to show where nothing needs lining up, by position. It
    drops every column with no header and no cell in any row; the text
    keeps such a column only to line up with another table."""
    return [i for i, c in enumerate(table.columns) if c.header or any(row[i] for row in table.rows)]


def _cell(text: str) -> str:
    """Markdown joins a run of spaces into one, and would lose a nested
    pass's indent, so each two spaces become two no-break spaces. That
    is every pair, not only a leading one: a measure name's indent sits
    after its kind, mid-cell, and a value's double space is kept too."""
    return _escape(text).replace("  ", NBSP * 2)


def _no_body(result: dict) -> list[Block]:
    return []


def _check_body(result: dict) -> list[Block]:
    blocks: list[Block] = []
    for entry in result["result"]["files"]:
        if entry["breaches"]:
            blocks.append(Table(f"Breaches in {entry['path']}:",
                                [Column("line", right=True), Column("breach"), Column("rule")],
                                [[str(b["line"]), b["message"], b["rule"]] for b in entry["breaches"]],
                                text_layout=lambda t: [f"  line {line}: {message} ({rule})"
                                                for line, message, rule in t.rows]))
    differences = result["result"].get("expect", {}).get("differences")
    if differences:
        blocks.append(Table("Differences from the expected file:",
                            [Column("where"), Column("expected"), Column("found")],
                            [[d["where"], json.dumps(d["expected"]), json.dumps(d["found"])] for d in differences],
                            text_layout=lambda t: [f"  {where}: expected {expected}, found {found}"
                                                   for where, expected, found in t.rows]))
    if result["warnings"]:
        blocks.append(Table("Warnings:", [Column("warning"), Column("code")],
                            [[w["message"], w["code"]] for w in result["warnings"]],
                            text_layout=lambda t: [f"  {message} ({code})" for message, code in t.rows]))
    return blocks


def _selftest_body(result: dict) -> list[Block]:
    return [Table(None, [Column("result"), Column("check")],
                  [["ok" if c["pass"] else "FAIL", c["name"]] for c in result["result"]["checks"]],
                  text_layout=lambda t: [f"  {outcome:<4}  {name}" for outcome, name in t.rows])]


# § 4.8's lows in the text's order: each low's name, its FPS and ms keys
# in the result, and the key counting the frames it rests on; a
# percentile rests on one.
LOWS = [("1% low (p99)", "p99_fps", "p99_ms", None),
        ("1% low (mean of slowest 1%)", "slowest_1pct_mean_fps", "slowest_1pct_mean_ms", "slowest_1pct_frames"),
        ("0.1% low (p99.9)", "p999_fps", "p999_ms", None),
        ("0.1% low (mean of slowest 0.1%)", "slowest_0_1pct_mean_fps", "slowest_0_1pct_mean_ms",
         "slowest_0_1pct_frames")]
# The empty column lines the lows up with the frame-times table above them.
LOW_COLUMNS = [Column("low", 50), Column("FPS", 12, True), Column("ms", 12, True), Column("", 6, True),
               Column("frames", 8, True)]


def _report_body(result: dict) -> list[Block]:
    report = result["result"]
    if not report:  # an error: the opening sentences say why
        return []
    blocks: list[Block] = []
    for (kind, category), passes in _groups(report["passes"], ("segment_kind", "category")):
        blocks += [Table(f"{category.upper()} passes in {_frames_in(kind)}, by time spent:",
                         _timing_columns("pass", "share"),
                         [["  " * p["depth"] + p["name"], f"{p['median_ms']:.3f}", f"{p['p99_ms']:.3f}",
                           "-" if p["share"] is None else _share(p["share"]), str(p["frames"])]
                          for p in passes]), ""]
    # § 4.8: each pacing figure sits under the measure it is the change of.
    pacing = {("wall", p["segment_kind"]): p for p in report["pacing"]}
    pacing.update({("shown_interval", p["segment_kind"]): p for p in report["shown_pacing"]})
    lows = {low["segment_kind"]: low for low in report["lows"]}
    shown_lows = {low["segment_kind"]: low for low in report["shown_lows"]}
    # A run with no word of shown frames reads as before FLED-0132 (INV-141).
    shown_known = report["shown_clock"] not in (None, "none") or any(
        t["name"] == "shown_interval" for t in report["frame_times"])
    for (kind,), times in _groups(report["frame_times"], ("segment_kind",)):
        rows = []
        for t in times:
            rows.append([t["name"], f"{t['median_ms']:.3f}", f"{t['p99_ms']:.3f}", "", str(t["frames"])])
            change = pacing.get((t["name"], kind))
            if change:
                rows.append([f"{t['name']} change (pairs)", f"{change['median_ms']:.3f}",
                             f"{change['p99_ms']:.3f}", "", str(change["pairs"])])
        # The empty column lines the text up with the passes tables.
        blocks += [Table(f"Frame times in {_frames_in(kind)}:", _timing_columns("measure", ""), rows), ""]
        for title, low in (("Lows", lows.get(kind)), ("Shown lows", shown_lows.get(kind))):
            if low:
                blocks += [Table(f"{title} in {_frames_in(kind)}:", LOW_COLUMNS,
                                 [[name, f"{low[fps]:.3f}", f"{low[ms]:.3f}", "", str(low[frames] if frames else 1)]
                                  for name, fps, ms, frames in LOWS]), ""]
        if shown_known and kind not in shown_lows:
            blocks += [f"No shown data in {_frames_in(kind)}.", ""]
    blocks += _hitch_blocks(report["hitches"])
    if report["worst_frames"]:
        blocks += [_frame_table("Worst frames, longest first:", report["worst_frames"]), ""]
    if report["static"]:
        blocks += _static_blocks(report["static"])
    return _trimmed(blocks)


def _plain(value: float) -> str:
    """A limit as it was given, `2` for 2.0, with no digit rounded away."""
    return format(Decimal(repr(value)).normalize(), "f")


def _hitch_blocks(hitches: dict) -> list[Block]:
    """§ 4.8's hitches: a row a segment kind, then each kind's worst."""
    if not hitches["kinds"]:
        return []
    least = f", and {_plain(hitches['min_ms'])} ms more" if hitches["min_ms"] else ""
    rows = [[_kind_name(k["segment_kind"]), str(k["frames"]), str(k["too_few_neighbours"]), str(k["hitches"]),
             "-" if k["per_1000"] is None else f"{k['per_1000']:.2f}",
             "-" if k["time_pct"] is None else f"{k['time_pct']:.2f}%"] for k in hitches["kinds"]]
    worst = [f"  Worst in {_frames_in(k['segment_kind'])}: frame {w['frame']}, {w['wall_ms']:.3f} ms, "
             f"{w['extra_ms']:.3f} ms more, {w['times_median']:.2f} times"
             for k in hitches["kinds"] if (w := k["worst"])]
    return [Table(f"Hitches, frames over {_plain(hitches['over'])} times the median of the frames around them{least}:",
                  [Column("segments", 40, fit=_fitter(40)), Column("judged", 9, True), Column("not judged", 10, True),
                   Column("hitches", 9, True), Column("in 1000", 9, True), Column("time", 8, True)], rows), *worst, ""]


def _share(share: float) -> str:
    """A share as a percent. A remainder just under zero reads 0.0%, never
    -0.0%: adding 0.0 to -0.0 gives 0.0."""
    return f"{round(share * 100, 1) + 0.0:.1f}%"


def _timing_columns(name: str, share: str) -> list[Column]:
    return [Column(name, 50, fit=_fitter(50)), Column("median ms", 12, True), Column("p99 ms", 12, True),
            Column(share, 6, True), Column("frames", 8, True)]


def _floor_body(result: dict) -> list[Block]:
    floor = result["result"]
    if not floor:  # an error: the opening sentences say why
        return []
    blocks: list[Block] = []
    failed = [w for w in floor["windows"] if not w["pass"]]
    if failed:
        blocks += [Table("Windows below the frame rate:",
                         [Column("start s", 10, True), Column("frames", 8, True), Column("mean ms", 10, True),
                          Column("segments", fit=_fitter(WINDOW_SEGMENTS))],
                         [[f"{w['start_s']:.3f}", str(w["frames"]),
                           "none" if w["mean_ms"] is None else f"{w['mean_ms']:.3f}", _window_segments(w)]
                          for w in failed], text_layout=_failed_window_lines), ""]
    if floor["slow_frames"]:
        slow = sorted(floor["slow_frames"], key=lambda f: (-f["wall_ms"], f["frame"]))
        blocks.append(_frame_table("Frames over the budget, longest first:", slow[:SLOW_FRAMES]))
        if len(slow) > SLOW_FRAMES:
            blocks.append(f"  {len(slow) - SLOW_FRAMES} more: see --json.")
    return _trimmed(blocks)


def _failed_window_lines(table: Table) -> list[str]:
    """The table's columns, and a line when a segment list is cut. Text
    alone says so: Markdown cuts nothing."""
    cut = any(len(visible(row[-1])) > WINDOW_SEGMENTS for row in table.rows)
    return _column_lines(table) + (["  Some segments are cut: see --json."] if cut else [])


def _window_segments(window: dict) -> str:
    return ", ".join(segment or "-" for segment in window["segments"]) or "none"


def _compare_body(result: dict) -> list[Block]:
    compared = result["result"]
    if not _reached_judging(compared):  # the opening sentences say why
        return []
    if "scenes" in compared:
        return _scenes_body(compared)
    if "variants" in compared:
        return _variants_body(compared)
    if "steps" in compared:
        return _steps_body(compared)
    if "pairs" in compared:
        return _pairs_body(compared)
    blocks: list[Block] = [Table("Runs:", [Column("run"), Column("path")],
                                 [[r["name"], r["path"]] for r in compared["runs"]],
                                 text_layout=lambda t: [_fit(f"  {name:<{RUN_COLUMN}}  {path}", WIDTH)
                                                        for name, path in t.rows])]
    if compared["refused"]:  # judged nothing: the opening sentences give the refusal
        return blocks
    blocks.append("")
    changed = [m for m in compared["measures"] if m["verdict"] != "unchanged"]
    for unit, title in (("ms", "Measures"), ("MB", "Memory measures")):
        rows = [m for m in changed if m["unit"] == unit]
        if rows:
            verdicts = [_verdict_cell(m) for m in rows]
            # Besides the measure, a line is 52 wide before its verdict: the indent and four 10-wide
            # numbers, each after two spaces, then two more. A long verdict ("too few, 412 frames")
            # narrows the measure, so the line stays within WIDTH (§ 4.8).
            named = max(8, min(MEASURE_WIDTH, WIDTH - 52 - max(map(len, verdicts))))  # 8: never cut to nothing
            blocks.append(Table(
                f"{title} that moved, are too noisy to judge or have too few frames, old and new as the runs' "
                "centre:",
                [Column("measure", named, fit=_fitter(named)), Column(f"old {unit}", 10, True),
                 Column(f"new {unit}", 10, True), Column("change", 10, True), Column("spread", 10, True),
                 Column("verdict")],
                [[_row_name(m), f"{m['old_centre']:.3f}", f"{m['new_centre']:.3f}", f"{m['change']:+.3f}",
                  f"{m['spread']:.3f}", verdict] for m, verdict in zip(rows, verdicts, strict=True)]))
    for unit in ("ms", "MB"):
        looked = [m for m in compared["measures"] if "second_look" in m and m["unit"] == unit]
        if looked:
            blocks += ["", _second_look_table(looked, unit)]
    unchanged = [m for m in compared["measures"] if m["verdict"] == "unchanged"]
    blocks += [f"{len(unchanged)} of {len(compared['measures'])} measures unchanged.", ""]
    for unit, title in (("ms", "Unchanged measures"), ("MB", "Unchanged memory measures")):
        rows = [m for m in unchanged if m["unit"] == unit]
        if not rows:
            continue
        # The spread beside the smallest change says whether a lower floor would show more.
        blocks.append(Table(
            f"{title}, with the runs' spread and the smallest change that would be called:",
            [Column("measure", MEASURE_WIDTH, fit=_fitter(MEASURE_WIDTH)), Column(f"old {unit}", 10, True),
             Column("change", 10, True), Column("spread", 10, True), Column("smallest", 10, True)],
            [[_row_name(m), f"{m['old_centre']:.3f}", f"{m['change']:+.3f}", f"{m['spread']:.3f}",
              # Rounded up, as compare._wall_sentences rounds it: an uncalled change never prints as large.
              # It is the first look's, so not given for a measure --settle looked at again.
              "-" if "second_look" in m else
              str(Decimal(str(m["smallest_change"])).quantize(Decimal("0.001"), ROUND_CEILING))]
             for m in rows[:UNCHANGED_LINES]]))
        if len(rows) > UNCHANGED_LINES:
            blocks.append(f"  {len(rows) - UNCHANGED_LINES} more: see --json.")
        blocks.append("")
    if compared.get("named_measures") and compared["measures"]:
        blocks += [_per_run_table(compared), ""]
    if compared["unmatched"]:
        blocks += [Table("Not in every run, so not judged:", [Column("measure"), Column("only in")],
                         [[_row_name(m), ", ".join(m["present_in"])] for m in compared["unmatched"]],
                         text_layout=lambda t: [_fit(f"  {name}: only in {runs}", WIDTH) for name, runs in t.rows]), ""]
    diff = compared["static_diff"]
    if diff:
        blocks.append(Table("Static facts that differ between runs:", [Column("fact"), Column("values")],
                            [[d["key"], ", ".join(f"{name} {_fact(value)}" for name, value in d["values"].items())]
                             for d in diff[:STATIC_LINES]],
                            text_layout=lambda t: [_fit(f"  {key}: {values}", WIDTH) for key, values in t.rows]))
        if len(diff) > STATIC_LINES:
            blocks.append(f"  {len(diff) - STATIC_LINES} more: see --json.")
    return _trimmed(blocks)


def _second_look_table(looked: list[dict], unit: str) -> Table:
    """§ 4.26: the range --settle puts each noisy measure's change in;
    `looked` are all in `unit`. In the runs column 5+ means too few runs
    for a range, and 100+ more than --settle takes."""
    rows = []
    for m in looked:
        look = m["second_look"]
        low, high = ("-" if end is None else f"{end:+.3f}" for end in (look["low"], look["high"]))
        needed = look["runs_needed"]
        cell = (f"{look['fewest_runs']}+" if look["low"] is None else "-" if needed is None else
                f"{MOST_RUNS}+" if needed > MOST_RUNS else str(needed))
        rows.append([_row_name(m), f"{m['change']:+.3f}", low, high, cell, _verdict_cell(m)])
    # Besides the measure and the verdict a line is 48 wide, so a long verdict narrows the measure.
    named = max(8, min(MEASURE_WIDTH, WIDTH - 48 - max(len(row[-1]) for row in rows)))
    noun = "measure" if len(looked) == 1 else "measures"
    return Table(f"The second look at {len(looked)} noisy {noun}, in {unit}: the change's range, and the runs "
                 "that may settle it:",
                 [Column("measure", named, fit=_fitter(named)), Column("change", 10, True),
                  Column("low", 10, True), Column("high", 10, True), Column("runs", 6, True), Column("verdict")], rows)


def _bisect_body(result: dict) -> list[Block]:
    bisected = result["result"]
    if not bisected["runs"]:  # a threshold dry run reads no runs
        return []
    unit = bisected["measure"]["unit"]
    named = max(RUN_COLUMN, *(len(r["name"]) for r in bisected["runs"]))  # tested-10 on is 9 wide
    return [Table(f"Runs, with their {unit}:", [Column("run"), Column(unit, right=True), Column("path")],
                  [[r["name"], "-" if r["value"] is None else format(r["value"], ".3f"), r["path"]]
                   for r in bisected["runs"]],
                  text_layout=lambda t: [_fit(f"  {name:<{named}}  {value:>14}  {path}", WIDTH)
                                         for name, value, path in t.rows])]


def _budget_body(result: dict) -> list[Block]:
    budgets = result["result"]
    if not budgets:  # an error: the opening sentences say why
        return []
    return [Table("Budgets judged, in the budget file's order:",
                  [Column("budget", 40, fit=_fitter(40)), Column("limit ms", 10, True),
                   Column("value ms", 10, True), Column("over ms", 10, True), Column("frames", 8, True),
                   Column("verdict")],
                  [[_row_name(b), f"{b['limit_ms']:.3f}", f"{b['value_ms']:.3f}", f"{b['over_ms']:+.3f}",
                    str(b["frames"]), "over" if b["over"] else "holds"] for b in budgets["budgets"]])]


def _reached_judging(compared: dict) -> bool:
    """Whether a compare's result got as far as the runs' header check:
    a file error and a named measure no run has stop before it, and have
    nothing to show past their sentences."""
    return bool({"scenes", "variants", "steps", "pairs", "measures", "refused"} & compared.keys())


def _per_run_table(compared: dict) -> Table:
    """§ 4.10's *Each run's values*: a row a run, a column a named measure
    that was judged."""
    measures = compared["measures"]
    rows = [[run["name"]] for run in compared["runs"]]  # old-1, old-2, ..., new-1, ...: old + new's order
    for measure in measures:
        counted = _suffixed_p99(measure)
        frames = measure["old_frames"] + measure["new_frames"]
        # A min shows its run's median beside it, so a broken repeat is seen (Vestige, FLED-0137).
        medians = (measure.get("old_medians", []) + measure.get("new_medians", [])) or [None] * len(frames)
        for row, value, held, median in zip(rows, measure["old"] + measure["new"], frames, medians, strict=True):
            row.append(f"{value:.3f} ({held})" if counted else
                       f"{value:.3f} (median {median:.3f})" if median is not None else f"{value:.3f}")
    return Table("Each run's value of each named measure (ms; mem in MB):",
                 [Column("run"), *(Column(header, right=True) for header in _per_run_headers(measures))],
                 rows, text_layout=_per_run_text)


def _per_run_text(table: Table) -> list[str]:
    """Columns past WIDTH go into a further table, which repeats the run
    column; a header too wide for one is cut."""
    room = WIDTH - len(f"  {'run':<{RUN_COLUMN}}")  # what the run column leaves
    columns = []  # (width, header, one cell a run)
    for i, column in enumerate(table.columns[1:], 1):
        header = _fit(column.header, room - GAP)
        cells = [row[i] for row in table.rows]
        columns.append((max(len(header), *map(len, cells)), header, cells))
    tables, current, used = [], [], 0
    for width, header, cells in columns:
        if current and used + GAP + width > room:
            tables.append(current)
            current, used = [], 0
        current.append((width, header, cells))
        used += GAP + width
    tables.append(current)
    lines = []
    for part in tables:
        lines.append(f"  {'run':<{RUN_COLUMN}}" + "".join(f"{'':{GAP}}{header:>{width}}" for width, header, _ in part))
        lines += [f"  {row[0]:<{RUN_COLUMN}}" + "".join(f"{'':{GAP}}{cells[r]:>{width}}" for width, _, cells in part)
                  for r, row in enumerate(table.rows)]
        lines.append("")
    return lines[:-1]


def _per_run_headers(measures: list[dict]) -> list[str]:
    """category/name, then p99, the segment kind when the judged measures
    span more than one, and the depth when the name is at more than one."""
    kinds = {m["segment_kind"] for m in measures}
    depths: dict[tuple, set] = {}
    for m in measures:
        depths.setdefault((m["category"], m["name"]), set()).add(m["depth"])
    headers = []
    for m in measures:
        header = _measure_label(m)
        if len(kinds) > 1:
            header += f" {_kind_name(m['segment_kind'])}"
        if len(depths[(m["category"], m["name"])]) > 1:
            header += f" d{m['depth']}"
        headers.append(header)
    return headers


def _suffixed_p99(measure: dict) -> bool:
    """Whether --measure NAME:p99 asked for this entry, so its frames are
    shown beside it (§ 4.10)."""
    return measure["statistic"] == "p99" and measure["suffixed"]


def _verdict_cell(measure: dict) -> str:
    """The verdict, and for a :p99 entry the fewest frames any run holds it in."""
    verdict = "too few" if measure["verdict"] == "too_few" else measure["verdict"]
    if not _suffixed_p99(measure):
        return verdict
    return f"{verdict}, {min(measure['old_frames'] + measure['new_frames'])} frames"


def _measure_label(measure: dict) -> str:
    """`gpu/opaque`, `gpu/opaque p99` or `gpu/opaque min`: a median goes unsaid."""
    statistic = measure["statistic"]
    return f"{measure['category']}/{measure['name']}" + ("" if statistic == "median" else f" {statistic}")


def _row_name(measure: dict) -> str:
    """A table row's name: the segment kind, the depth as an indent, then
    the measure, as `view:   gpu/ssao p99`."""
    indent = "  " * (measure["depth"] or 0)  # a frame span has no depth
    return f"{_kind_name(measure['segment_kind'])}: {indent}{_measure_label(measure)}"


def _fact(value) -> str:
    return "absent" if value is None else value if isinstance(value, str) else json.dumps(value)


def _frame_table(title: str, frames: list[dict]) -> Table:
    return Table(title, [Column("frame", 10, True), Column("segment", 30, fit=_fitter(30)),
                         Column("wall ms", 12, True), Column("top pass", fit=_fitter(36))],
                 [[str(w["frame"]), w["segment"] or "-", f"{w['wall_ms']:.3f}", w["top_pass"] or "-"]
                  for w in frames])


def _groups(entries: list[dict], keys: tuple) -> list[tuple[tuple, list[dict]]]:
    """Consecutive entries sharing `keys`, in the order the result ranks them."""
    groups: list[tuple[tuple, list[dict]]] = []
    for entry in entries:
        key = tuple(entry[k] for k in keys)
        if not groups or groups[-1][0] != key:
            groups.append((key, []))
        groups[-1][1].append(entry)
    return groups


def _static_blocks(static: dict) -> list[Block]:
    """An engine's optional "summary" object is printed whole; otherwise the
    first STATIC_LINES facts. The rest are counted and left to --json."""
    facts = _flatten(static)
    if isinstance(static.get("summary"), dict):
        shown = [f for f in facts if f[0].startswith("summary.")]
    else:
        shown = facts[:STATIC_LINES]
    blocks: list[Block] = [Table("Static facts, as the engine wrote them:", [Column("fact"), Column("value")],
                                 [[key, value] for key, value in shown],
                                 text_layout=lambda t: [_fit(f"  {key}: {value}", WIDTH) for key, value in t.rows])]
    if len(facts) > len(shown):
        blocks.append(f"  {len(facts) - len(shown)} more static facts: see --json.")
    return blocks


def _flatten(value, prefix: str = "") -> list[tuple[str, str]]:
    if prefix and isinstance(value, (dict, list)) and not value:  # listed, not lost
        return [(prefix, json.dumps(value))]
    if isinstance(value, dict):
        items = value.items()
    elif isinstance(value, list):
        items = ((f"[{i}]", item) for i, item in enumerate(value))
    else:
        return [(prefix, value if isinstance(value, str) else json.dumps(value))]
    facts = []
    for key, item in items:
        joined = f"{prefix}{key}" if key.startswith("[") or not prefix else f"{prefix}.{key}"
        facts += _flatten(item, joined)
    return facts


def _trimmed(blocks: list[Block]) -> list[Block]:
    """Without the blank lines that end a body."""
    while blocks and blocks[-1] == "":
        blocks.pop()
    return blocks


def _fit(text: str, width: int) -> str:
    """Cut as shown: an escape is wider than the character it stands for,
    so it is made first (FLED-0147). `visible` changes nothing twice."""
    text = visible(text)
    return text if len(text) <= width else text[: width - 3] + "..."


def _fitter(width: int) -> Callable[[str], str]:
    return lambda text: _fit(text, width)


def _fit_left(text: str, width: int) -> str:
    """Cut from the left, keeping the end, where a path names its map
    (§ 4.13); as shown, like `_fit`."""
    text = visible(text)
    return text if len(text) <= width else "…" + text[-(width - 1):]


def _kind_name(kind: str | None) -> str:
    """run_report.kind_name's copy, as render imports no analyser module; a
    test holds the two equal."""
    return kind or "unsegmented"


def _frames_in(kind: str | None) -> str:
    """Where one kind's frames are, to follow "in". run_report.kinds_phrase
    says it for the summary; render imports no analyser module
    (docs/design.md § What may depend on what)."""
    return "frames with no segment" if kind is None else f"{kind} segments"


def _shared_directory(paths: list[str]) -> str:
    """The directory two or more paths are all in, closing separator and
    all, or "" (§ 4.13). Read from the paths as given, never the disk."""
    if len(paths) < 2:
        return ""
    # Letter by letter, so `runs` and `runs-old` are alike this far. The
    # first and last in sorted order differ soonest, so their shared start
    # is every path's. Python 3.15 deprecates os.path.commonprefix.
    first, last = min(paths), max(paths)
    n = 0
    while n < min(len(first), len(last)) and first[n] == last[n]:
        n += 1
    alike = first[:n]
    end = max(alike.rfind("/"), alike.rfind("\\")) + 1
    shared = alike[:end]
    # A bare "/" opens every absolute path, and "./" says only "here": neither names anything.
    return "" if shared in ("", "/", "\\", "./", ".\\") else shared


def _survey_body(result: dict) -> list[Block]:
    """Every run, ranked first, within 100 columns in the text (§ 4.13).
    A directory every file is in is named once, in the heading (DOOM Ants)."""
    runs = result["result"]["runs"]
    shared = _shared_directory([r["path"] for r in runs])
    return [Table(f"Runs, slowest first, each file in {shared}:" if shared else "Runs, slowest first:",
                  [Column("rank", 4, True), Column("file", 30, fit=lambda p: _fit_left(p, 30)),
                   Column("worst segment", 14, fit=_fitter(14)), Column("median ms", 10, True),
                   Column("p99 ms", 10, True), Column("over", 6, True), Column("verdict")],
                  [[str(r["rank"] or "-"), r["path"][len(shared):], r["worst_segment"] or "-",
                    *(("-", "-") if r["p99_ms"] is None else (f"{r['median_ms']:.3f}", f"{r['p99_ms']:.3f}")),
                    "-" if r["frames_over_budget"] is None else str(r["frames_over_budget"]), r["verdict"]]
                   for r in runs])]


def _scenes_body(compared: dict) -> list[Block]:
    """Every scene, failing first, within 100 columns in the text (§ 4.14)."""
    rows = []
    for s in compared["scenes"]:
        m = s["measure"]
        rows.append([str(s["rank"] or "-"), s["scene"], s["verdict"], "-" if m is None else _row_name(m),
                     "-" if m is None else f"{m['change']:+.3f} {m['unit']}", s["segment"] or "-"])
    return [Table("Scenes, the largest slowdown first:",
                  [Column("rank", 4, True), Column("scene", 20, fit=lambda s: _fit_left(s, 20)),
                   Column("verdict", 12), Column("measure", 28, fit=_fitter(28)), Column("change", 12, True),
                   Column("segment", fit=_fitter(10))], rows)]


def _variants_body(compared: dict) -> list[Block]:
    """Every variant, the largest saving first, within 100 columns in the
    text (§ 4.16). The figures are the rank measure's; its unit is the
    same in every row."""
    units = {v["measure"]["unit"] for v in compared["variants"] if v["measure"]}
    unit = units.pop() if units else "ms"
    statistics = {v["measure"]["statistic"] for v in compared["variants"] if v["measure"]}
    statistic = statistics.pop() if len(statistics) == 1 else "median"
    rows = []
    for v in compared["variants"]:
        m = v["measure"]
        figures = ["-"] * 4 if m is None else [
            f"{m['new_centre']:.3f}", f"{m['change']:+.3f}",
            "-" if m["change_pct"] is None else f"{m['change_pct']:+.2f}%", _verdict_cell(m)]
        rows.append([str(v["rank"] or "-"), v["name"], v["verdict"], *figures])
    # Besides the variant and the last verdict a line is 58 wide. 32: § 4.16's longest name,
    # cut only when a long verdict needs the room.
    named = min(32, WIDTH - 58 - max((len(row[-1]) for row in rows), default=0))
    return [Table('Variants, the largest saving first; "measure" is the rank measure\'s verdict:',
                  [Column("rank", 4, True), Column("variant", named, fit=_fitter(named)), Column("verdict", 12),
                   Column(f"{statistic} {unit}", 10, True), Column(f"change {unit}", 10, True),
                   Column("change %", 8, True), Column("measure")], rows)]


def _steps_body(compared: dict) -> list[Block]:
    """One table a measure, a row a step, within 100 columns in the text
    (§ 4.25)."""
    blocks: list[Block] = []
    for measure in compared["stepped_measures"]:
        unit, rows = measure["unit"], []
        for cell in measure["steps"]:
            moved = cell["from_previous"]
            rows.append([
                format(Decimal(repr(cell["value"])).normalize(), "f"),
                *("-" if cell[key] is None else f"{cell[key]:.3f}" for key in ("centre", "spread")),
                *(("-", "-") if moved is None else (f"{moved['change']:+.3f}", f"{moved['cost_per_1']:+.4g}")),
                "-" if cell["from_first"] is None else f"{cell['from_first']:+.3f}",
                ("-" if cell is measure["steps"][0] else "not judged") if moved is None
                else moved["verdict"].replace("_", " ")])
        blocks += [Table(f"{_row_name(measure)}, each {compared['varies']} against the one before:",
                         [Column("value", 19, True), Column(f"centre {unit}", 10, True), Column("spread", 8, True),
                          Column(f"change {unit}", 10, True), Column("per 1 more", 11, True),
                          Column("from first", 10, True), Column("verdict")], rows), ""]
    return _trimmed(blocks)


def _pairs_body(compared: dict) -> list[Block]:
    """A table a measure: the pairs that moved most, which nothing judges
    (§ 4.27), within 100 columns in the text."""
    blocks: list[Block] = []
    noun = compared["pair_by"] if compared["pair_by"] == "scene" else "pair"
    for measure in compared["pair_measures"]:
        unit = measure["unit"]
        # By percent, since a scene of 20 ms moves further in ms than one of 2; no percent, from 0, is the most.
        moved = sorted((d for d in measure["differences"] if d["change"]),
                       key=lambda d: (d["change_pct"] is not None, -abs(d["change_pct"] or 0), -abs(d["change"])))
        if not moved:
            continue
        rows = [[d["pair"], f"{d['old']:.3f}", f"{d['new']:.3f}", f"{d['change']:+.3f}",
                 "-" if d["change_pct"] is None else f"{d['change_pct']:+.2f}%"] for d in moved[:MOVED_PAIRS]]
        blocks.append(Table(f"{_row_name(measure)}, the {noun}s that moved most, not judged one by one:",
                            [Column(noun, 40, fit=lambda p: _fit_left(p, 40)), Column(f"old {unit}", 12, True),
                             Column(f"new {unit}", 12, True), Column(f"change {unit}", 12, True),
                             Column("change %", 12, True)], rows))
        if len(moved) > MOVED_PAIRS:
            blocks.append(f"  {len(moved) - MOVED_PAIRS} more: see --json.")
        blocks.append("")
    return _trimmed(blocks)


_BODIES = {"check": _check_body, "report": _report_body, "floor": _floor_body,
           "compare": _compare_body, "alternate": _compare_body, "bisect": _bisect_body,
           "budget": _budget_body, "survey": _survey_body, "selftest": _selftest_body}
