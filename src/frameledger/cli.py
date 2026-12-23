"""Commands, flags and exit codes (docs/specs/FLED-0001-run-file-format.md
§ 4.7, § 4.10 and § 4.14 for `compare`, § 4.11 for `bisect`, § 4.12 for `budget`
§ 4.15 for `alternate`, § 4.16 for the `--base` and `--variant` form of both,
§ 4.18 for `import`, § 4.19 for `kit` and `check`'s `--strict` and `--expect`, § 4.22
for `quiet`, § 4.23 for `explain`, and § 4.25 for the `--varies` and `--step` form
of `compare` and `alternate`).

The only module that prints or decides an exit code. Every command
builds one result dict in the shape of § 4.8, and render.py turns it
into text, Markdown or JSON.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import traceback
from collections import Counter
from collections.abc import Callable, Sequence
from decimal import ROUND_HALF_UP, Decimal, DecimalException, InvalidOperation, Underflow, localcontext
from typing import NamedTuple

import alternate
import atomic
import baseline
import bisecting
import budgeting
import compare
import expect
import floor_check
import generated
import hitches
import kit
import explain
import ledger
import pairing
import picture
import presentmon
import quiet
import quoting
import render
import run_report
import scenes
import schemas
import selftest
import settling
import standard_error
import stats
import stepping
import strict
import survey
import variants
import warmup

VERSION = "0.9.0"

# One ladder for every command (docs/design.md § Exit codes), but bisect's,
# which are git bisect run's: bisecting.VERDICT_CODES. Whatever on a bisect
# command line is not a verdict is STOP.
PASS, FAIL, INCONCLUSIVE, ERROR = 0, 1, 2, 3
VERDICT_EXITS = {"pass": PASS, "fail": FAIL, "inconclusive": INCONCLUSIVE, "error": ERROR}
STOP = bisecting.VERDICT_CODES["stop"]
INTERRUPTED = "frameledger: stopped by an interrupt"
EXPECT_LISTED = 20  # § 4.19: check --expect's JSON lists this many differences
# The commands _parser defines: each in schemas.COMMANDS but selftest, which
# is a flag, and also schema, which prints a schema, not a result. test_cli
# holds this to _parser.
COMMAND_NAMES = (*(c for c in schemas.COMMANDS if c != "selftest"), "schema")


class _Parser(argparse.ArgumentParser):
    """argparse exits 2 on a bad argument, which this ladder reserves for
    "inconclusive, worth re-running". A bad argument is exit 3."""

    def error(self, message: str):
        raise _UsageError(message, self.format_usage().rstrip())

    def print_help(self, file=None):
        """--help's text through _write: argparse's own write drops an
        OSError, so a failed write would exit 0 (FLED-0104)."""
        if file is None:
            _write(self.format_help())
        else:
            super().print_help(file)


class _UsageError(ledger.LedgerError):
    """A bad argument, and the command's usage to print after it. The usage
    is argparse's own text, so it is printed whole, on its own lines."""

    def __init__(self, message: str, usage: str):
        super().__init__(message)
        self.usage = usage


class _WriteFailed(Exception):
    """Writing to standard output raised `error`. Told apart from an
    OSError raised while a command runs, which names its own cause. Not an
    OSError, so a handler meant for one cannot take it; an `except
    Exception` would, so each sits after the `except _WriteFailed`."""

    def __init__(self, error: OSError):
        super().__init__(error)
        self.error = error


def _parser() -> _Parser:
    parser = _Parser(prog="frameledger", description="Read and judge frameledger run files.")
    _add_output_flags(parser, default=False)
    parser.add_argument("--selftest", action="store_true", help="run the analyser's own checks")
    parser.add_argument("--version", action="store_true", help="print the version")
    commands = parser.add_subparsers(dest="command", metavar="COMMAND")
    check = commands.add_parser("check", help="say whether each file meets the run-file format")
    check.add_argument("files", nargs="+", metavar="FILE")
    check.add_argument("--strict", action="store_true", help="also warn on what is legal but unwise, and fail "
                       "on any warning")
    check.add_argument("--expect", metavar="EXPECTED", help="also compare the one FILE with this expected run "
                       "file, by content, not layout")
    _add_output_flags(check)
    kit_command = commands.add_parser("kit", help="write the kit that proves a writer: what an engine measured, "
                                      "and the run files a correct writer makes from it")
    kit_command.add_argument("directory", metavar="DIR", help="where to write it; it must be empty or missing")
    _add_output_flags(kit_command)
    report = commands.add_parser("report", help="say where one run's frame time went")
    report.add_argument("file", metavar="FILE")
    report.add_argument("--html", metavar="PAGE", help="also write one web page showing the run as a graph; "
                        "an earlier page at PAGE is replaced, and anything else there is refused")
    report.add_argument("--fps", action="append", type=_as_typed, metavar="N",
                        help="with --html: draw a budget line at 1000/N ms")
    report.add_argument("--hitch-over", type=_above_one, default=hitches.DEFAULT_OVER, metavar="K",
                        help="count a frame as a hitch when it takes over K times the median of the frames around "
                        f"it (default {hitches.DEFAULT_OVER}, as explain's slow frames)")
    report.add_argument("--hitch-min-ms", type=_bounded, default=hitches.NO_MIN_MS, metavar="M",
                        help="and at least M ms more than that median (default 0)")
    _add_warmup(report)
    _add_all_frames(report)
    _add_output_flags(report)
    _add_explain(commands)
    floor = commands.add_parser("floor", help="did the run hold a frame rate every second, "
                                "and did any single frame take too long?")
    floor.add_argument("file", metavar="FILE")
    floor.add_argument("--fps", type=_positive, required=True, metavar="N", help="the frame rate to hold")
    floor.add_argument("--warmup-s", type=_bounded, default=Decimal(2), metavar="S",
                       help="seconds at the start that are not judged (default 2)")
    floor.add_argument("--budget-ms", type=_milliseconds, metavar="B",
                       help="the longest a single frame may take (default 1000/N, rounded up to three places)")
    floor.add_argument("--no-windows", action="store_true", help="skip the one-second window check")
    floor.add_argument("--no-frames", action="store_true", help="skip the single-frame check")
    floor.add_argument("--allow-frames", type=_whole, default=0, metavar="K",
                       help="frames over the budget to tolerate (default 0)")
    _add_all_frames(floor)
    floor.add_argument("--measure", default=floor_check.WALL_MEASURE, metavar="frame/wall|frame/shown_interval",
                       help="judge the CPU loop's frame/wall (the default), or what reached the screen")
    _add_output_flags(floor)
    compare_cmd = commands.add_parser("compare", help="did the new runs get slower than the old, "
                                      "measure by measure?")
    compare_cmd.add_argument("--old", action=_Once, nargs="+", metavar="FILE",
                             help=f"the old build's runs, at least {compare.FEWEST_RUNS}")
    compare_cmd.add_argument("--new", action=_Once, nargs="+", metavar="FILE",
                             help=f"the new build's runs, at least {compare.FEWEST_RUNS}")
    compare_cmd.add_argument("--by-scene", action="store_true",
                             help="judge each scene apart, by the header's scene, at least "
                             f"{compare.FEWEST_RUNS} runs a side each")
    compare_cmd.add_argument("--pair-by", choices=pairing.PAIR_BY,
                             help="judge the old and new builds over many pairs of runs, one run a side each, and "
                             "give one answer for them all, not one a pair: by the header's scene, or in the order "
                             f"given. It needs {pairing.fewest_pairs(1)} pairs or more, and one or two more "
                             "where several measures or segment kinds are judged. Swap which build runs first from "
                             "pair to pair")
    compare_cmd.add_argument("--base", action=_Once, nargs="+", metavar="FILE",
                             help="instead of --old and --new: the runs every variant is judged against, "
                             f"at least {compare.FEWEST_RUNS}")
    compare_cmd.add_argument("--baseline", action=_Once, metavar="FILE",
                             help="instead of --old, or of --base: a baseline file naming those runs")
    # nargs="*", so a name with too few files is this module's error, not argparse's.
    compare_cmd.add_argument("--variant", nargs="*", action="append", default=[], metavar="NAME FILE",
                             help=f"a named variant's runs, at least {compare.FEWEST_RUNS}; give it once "
                             "per variant")
    _add_varies(compare_cmd)
    compare_cmd.add_argument("--step", nargs="*", action="append", default=[], metavar="VALUE FILE",
                             help=f"with --varies: one value of the setting and its runs, at least "
                             f"{compare.FEWEST_RUNS}; give it once per value, for {stepping.FEWEST_STEPS} or more")
    _add_compare_flags(compare_cmd)
    _add_bisect(commands)
    _add_alternate(commands)
    budget = commands.add_parser("budget", help="is any pass, or a frame's CPU or GPU span, over its time budget?")
    budget.add_argument("file", metavar="FILE")
    budget.add_argument("--budgets", required=True, metavar="BUDGETS", help="the budget file")
    budget.add_argument("--warmup-s", type=_bounded, default=Decimal(0), metavar="S",
                        help="seconds at the start that are not judged, as floor's (default 0)")
    _add_all_frames(budget)
    _add_output_flags(budget)
    survey_cmd = commands.add_parser("survey", help="rank many runs by their 99th-percentile frame time, and flag "
                                     "those floor's single-frame check fails")
    survey_cmd.add_argument("files", nargs="+", metavar="FILE")
    budget_of = survey_cmd.add_mutually_exclusive_group(required=True)
    budget_of.add_argument("--fps", type=_positive, metavar="N", help="the budget is 1000/N, as floor's")
    budget_of.add_argument("--budget-ms", type=_milliseconds, metavar="B",
                           help="the longest a single frame may take")
    survey_cmd.add_argument("--warmup-s", type=_bounded, default=Decimal(2), metavar="S",
                            help="seconds at the start that are not judged, as floor's (default 2)")
    survey_cmd.add_argument("--allow-frames", type=_whole, default=0, metavar="K",
                            help="frames over the budget a run may have before it is flagged (default 0)")
    _add_all_frames(survey_cmd)
    _add_output_flags(survey_cmd)
    _add_import(commands)
    _add_quiet(commands)
    _add_schema(commands)
    return parser


def _add_explain(commands) -> None:
    """`explain` (§ 4.23): the rows that grew on a run's slow frames."""
    command = commands.add_parser("explain", help="name the rows that grew on a run's slow frames, against "
                                  "the frames around each")
    command.add_argument("file", metavar="RUN")
    which = command.add_mutually_exclusive_group()
    # No default here: argparse would not see --top given at its default beside --frame.
    which.add_argument("--top", type=_in_range(1, 1000), metavar="N",
                       help=f"explain the N slow frames furthest over their neighbours' median "
                       f"(default {explain.DEFAULT_TOP})")
    which.add_argument("--frame", type=_whole, metavar="K", help="explain frame K, slow or not")
    command.add_argument("--warmup-s", type=_bounded, default=Decimal(2), metavar="S",
                         help="seconds at the start whose slow frames are left out (default 2); "
                         "--frame still explains one")
    _add_all_frames(command)
    _add_output_flags(command)


def _add_quiet(commands) -> None:
    """`quiet` (§ 4.22): is the GPU quiet enough to start a timed run?"""
    command = commands.add_parser("quiet", help="exit 0 when the GPU is quiet enough to start a timed run, and "
                                  "otherwise name the processes using it")
    command.add_argument("--seconds", type=_in_range(1, 3600), default=15, metavar="S",
                         help="how many one-second windows in a row must be quiet (default 15)")
    command.add_argument("--max-gpu-busy", type=_share(100), default=Decimal(10), metavar="N",
                         help="the busiest a quiet second may be, in percent (default 10); a desktop whose "
                         "compositor effects keep the GPU a little busy may need it raised")
    command.add_argument("--wait-s", type=_in_range(0, 86400), default=0, metavar="T",
                         help="keep reading for up to T more seconds until S quiet seconds in a row (default 0)")
    command.add_argument("--device", metavar="PDEV",
                         help="judge this device alone, by its PCI address, such as 0000:30:00.0")
    _add_output_flags(command)


def _add_import(commands) -> None:
    """`import presentmon` (§ 4.18): a capture in, a run file out."""
    importing = commands.add_parser("import", help="turn another tool's capture into a run file")
    sources = importing.add_subparsers(dest="source", metavar="SOURCE")
    command = sources.add_parser("presentmon", help="a PresentMon 2 CSV capture")
    command.add_argument("capture", metavar="CAPTURE")
    command.add_argument("-o", dest="output", required=True, metavar="RUN", help="the run file to write; "
                         "it must not exist")
    command.add_argument("--process", metavar="NAME", help="keep the rows of this Application, in any case")
    command.add_argument("--pid", metavar="PID", help="keep the rows of this ProcessID")
    command.add_argument("--swapchain", metavar="ADDR", help="keep the rows of this SwapChainAddress")
    command.add_argument("--engine", metavar="NAME", help="the header's engine (default: the Application)")
    command.add_argument("--started", metavar="UTC", help="when the run started, as 2026-10-24T12:00:00Z "
                         "(default: the first CPUStartDateTime, when it names its zone)")
    command.add_argument("--presentmon-version", metavar="V", help="the PresentMon version that captured it")
    for field in ("commit", "build_type", "device", "renderer", "driver", "display", "scene", "tier", "os"):
        command.add_argument(f"--{field.replace('_', '-')}", dest=f"fact_{field}", metavar="TEXT",
                             help=f"the header's {field}")
    command.add_argument("--resolution", dest="fact_resolution", type=_resolution, metavar="WxH",
                         help="the header's resolution, such as 1920x1080")
    command.add_argument("--render-scale", dest="fact_render_scale", type=_scale, metavar="S",
                         help="the header's render_scale, 1.0 for native")
    for field, yes, no in (("dirty", "--dirty", "--clean"), ("pipelined", "--pipelined", "--not-pipelined")):
        choice = command.add_mutually_exclusive_group()
        choice.add_argument(yes, dest=f"fact_{field}", action="store_const", const=True, help=f"{field} is true")
        choice.add_argument(no, dest=f"fact_{field}", action="store_const", const=False, help=f"{field} is false")
    _add_output_flags(command)


def _add_schema(commands) -> None:
    """`schema COMMAND` (FLED-0041 § 4.2). It prints a schema and no
    result, so --json and --markdown are taken and change nothing."""
    schema = commands.add_parser("schema", help="print the JSON Schema of a command's --json result")
    schema.add_argument("name", nargs="?", metavar="COMMAND", help="the command whose result it describes")
    _add_output_flags(schema)


def _resolution(text: str) -> list[int]:
    width, x, height = text.lower().partition("x")
    if not (x and width.isdigit() and height.isdigit()):
        raise argparse.ArgumentTypeError(f"'{text}' is not WIDTHxHEIGHT, such as 1920x1080")
    return [int(width), int(height)]


def _scale(text: str) -> float:
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}' is not a number") from None
    if value != value or value in (float("inf"), float("-inf")):
        raise argparse.ArgumentTypeError(f"'{text}' is not a finite number")
    return value


def _add_output_flags(parser, default=argparse.SUPPRESS) -> None:
    """--json and --markdown (§ 4.8). A command's default is SUPPRESS:
    otherwise its False overwrites a flag given before the command name."""
    parser.add_argument("--json", action="store_true", default=default,
                        help="print the JSON result instead of text")
    parser.add_argument("--markdown", action="store_true", default=default,
                        help="print the text as Markdown, to paste into a commit, note or pull request")


def _renderer(args: argparse.Namespace) -> Callable[[dict], str]:
    """How the result is printed. Asking for two forms is a bad argument."""
    if args.json and args.markdown:
        raise ledger.LedgerError("give --json or --markdown, not both")
    if args.json:
        return _to_json
    if args.markdown:
        return render.to_markdown
    return render.to_text


def _to_json(result: dict) -> str:
    """The JSON result. JSON holds no NaN and no infinity, so one in a
    result is a fault here, and is said so instead of printed (FLED-0041
    § 4.5)."""
    try:
        return render.to_json(result)
    except ValueError as error:
        raise ledger.LedgerError(f"the result cannot be written as JSON ({error}); this is a fault in "
                                 "frameledger, and nothing was printed") from error


def _add_varies(command) -> None:
    """§ 4.25's --varies, on `compare` and `alternate`."""
    command.add_argument("--varies", metavar="NAME",
                         help="instead of --old and --new: show how cost grows as one setting changes. NAME is a "
                         "header field that is a number, such as render_scale, which every run is checked against; "
                         "or a name of your own, such as lights. A cost per 1 more holds only between its two steps; "
                         "what render_scale costs grows with its square, so a count of megapixels may read better")


def _add_compare_flags(command) -> None:
    """§ 4.10's judging flags, which `alternate` passes on to its compare."""
    command.add_argument("--override", action="append", type=_override, default=[],
                         metavar="FIELD=REASON", help="let one compare-blocking header field, or extra.KEY, differ")
    floors = compare.DEFAULT_FLOORS
    command.add_argument("--min-ms", type=_bounded, default=floors.min_ms, metavar="M",
                         help=f"the smallest change that counts, in ms (default {floors.min_ms})")
    command.add_argument("--min-mb", type=_bounded, default=floors.min_mb, metavar="M",
                         help=f"the smallest change that counts for a mem measure, in MB (default {floors.min_mb})")
    command.add_argument("--min-pct", type=_bounded, default=floors.min_pct, metavar="P",
                         help=f"the smallest change that counts, in percent of the old (default {floors.min_pct})")
    command.add_argument("--settle", action="store_true",
                         help="judge each noisy measure again by how the two sets' runs rank, at 99%% confidence, "
                         "and say how many runs may settle it; it needs "
                         f"{settling.fewest_runs(1)} runs or more in each set, taken "
                         "in turn. Pick the number of runs first and take fresh sets: adding runs until a verdict "
                         "comes makes a false one likelier")
    command.add_argument("--max-load", type=_share(1), default=compare.DEFAULT_LIMITS.max_load, metavar="L",
                         help="a run whose load.peak, the CPU share other programs used, is above this "
                         f"was taken under load (default {compare.DEFAULT_LIMITS.max_load})")
    command.add_argument("--max-gpu-busy", type=_share(100), default=compare.DEFAULT_LIMITS.max_gpu_busy,
                         metavar="P", help="a run whose gpu_busy_pct.peak, the GPU percent other programs "
                         f"used, is above this was taken under load (default {compare.DEFAULT_LIMITS.max_gpu_busy})")
    command.add_argument("--measure", action="append", default=[], metavar="CATEGORY/NAME[:median|:p99|:min]",
                         help="judge only this measure, and show each run's value of it; :p99 judges its "
                         "99th percentile, :min its smallest value; give it once per measure")
    _add_warmup(command, of="of every run ", trap=True)
    _add_all_frames(command)
    _add_output_flags(command)


def _add_warmup(command, of: str = "", trap: bool = False) -> None:
    """§ 4.24's --warmup-s, 0 by default so no figure changes unasked.
    `trap` adds what misleads when runs of two builds are cut by time."""
    warning = "; on a replay of a fixed number of frames, a faster build has then played further" if trap else ""
    command.add_argument("--warmup-s", type=_bounded, default=Decimal(0), metavar="S",
                         help=f"seconds at the start {of}that are left out, as budget's (default 0){warning}")


def _add_all_frames(command) -> None:
    """§ 4.20: without the flag, frames marked event/generated are left out."""
    command.add_argument("--all-frames", action="store_true",
                         help="also count the frames a driver generated, which are left out by default")


def _add_alternate(commands) -> None:
    command = commands.add_parser("alternate", help="run the old and new builds in turn, each into "
                                    "its own run file, then compare them")
    command.add_argument("--old", action=_Once, metavar="CMD",
                           help=f"the old build's command; {alternate.PLACEHOLDER} is its run file's path")
    command.add_argument("--new", action=_Once, metavar="CMD",
                           help=f"the new build's command; {alternate.PLACEHOLDER} is its run file's path")
    command.add_argument("--base", action=_Once, metavar="CMD",
                           help="instead of --old and --new: the command every variant is judged against")
    command.add_argument("--variant", nargs=2, action="append", default=[], metavar=("NAME", "CMD"),
                           help="a named variant's command; give it once per variant")
    _add_varies(command)
    command.add_argument("--step", nargs=2, action="append", default=[], metavar=("VALUE", "CMD"),
                           help="with --varies: one value of the setting and the command that runs it; give it once "
                           f"per value, for {stepping.FEWEST_STEPS} or more. The steps run forwards, then backwards")
    command.add_argument("--baseline", action=_Once, metavar="FILE",
                           help="instead of --old, or of --base: a baseline file naming runs already "
                           "taken, so only the other commands run")
    command.add_argument("--out", required=True, metavar="DIR", help="an existing folder for the run files")
    command.add_argument("--runs", type=_in_range(compare.FEWEST_RUNS, alternate.MOST_RUNS),
                           default=5, metavar="N", help="runs a side (default 5)")
    command.add_argument("--warmup", type=_in_range(0, alternate.MOST_WARMUPS), default=0,
                           metavar="W", help="untimed runs a side first, never compared (default 0)")
    _add_compare_flags(command)


def _add_bisect(commands) -> None:
    bisect = commands.add_parser("bisect", help="exit with git bisect run's code for one commit's runs: "
                                 "0 good, 1 bad, 125 skip, 128 stop")
    # Every file list follows its own flag, so a file cannot join the wrong
    # set by being written after --bad (UT Ants).
    bisect.add_argument("--tested", action=_Once, nargs="+", metavar="FILE", help="the runs of the commit under test")
    frame_measures = ", ".join(f"frame/{n}" for n in compare.JUDGED_FRAME_NAMES)
    bisect.add_argument("--measure", required=True, metavar="CATEGORY/NAME",
                        help=f"{frame_measures}, a cpu or gpu pass, or a mem row")
    frames = bisect.add_mutually_exclusive_group(required=True)
    frames.add_argument("--kind", metavar="KIND", help="judge the frames of this segment kind")
    frames.add_argument("--segment", metavar="KIND:ID", help="judge the frames of this one segment")
    frames.add_argument("--unsegmented", action="store_true", help="judge the frames with no segment")
    bisect.add_argument("--statistic", choices=tuple(stats.RANKS), default="median",
                        help="min is the smallest value; p99 and min are not for a mem measure (default median)")
    bisect.add_argument("--depth", type=_whole, metavar="D", help="the depth, where a name has two")
    bisect.add_argument("--bad-above", type=_value, metavar="X", help="bad when the value is above X")
    bisect.add_argument("--good", action=_Once, nargs="+", metavar="FILE",
                        help=f"at least {bisecting.FEWEST_REFERENCES} runs of a known-good commit")
    bisect.add_argument("--bad", action=_Once, nargs="+", metavar="FILE",
                        help=f"at least {bisecting.FEWEST_REFERENCES} runs of a known-bad commit")
    bisect.add_argument("--override", action="append", type=_override, default=[],
                        metavar="FIELD=REASON", help="let one compare-blocking header field, or extra.KEY, differ")
    # No default: None says the flag was not given, so a floor given with
    # --bad-above can be refused. _bisect fills in compare.DEFAULT_FLOORS.
    floors = compare.DEFAULT_FLOORS
    bisect.add_argument("--min-ms", type=_bounded, metavar="M",
                        help=f"the references' smallest change, in ms (default {floors.min_ms})")
    bisect.add_argument("--min-mb", type=_bounded, metavar="M",
                        help=f"the references' smallest change for a mem measure, in MB (default {floors.min_mb})")
    bisect.add_argument("--min-pct", type=_bounded, metavar="P",
                        help="the references' smallest change, in percent of the good runs "
                        f"(default {floors.min_pct})")
    bisect.add_argument("--skip-straddle", action="store_true",
                        help="skip a commit whose runs fall on both sides of the line")
    bisect.add_argument("--dry-run", type=_value, metavar="VALUE",
                        help="judge VALUE instead of run files, and exit with its code")
    _add_warmup(bisect, of="of every run ", trap=True)
    _add_all_frames(bisect)
    _add_output_flags(bisect)


# A file's values are below this (§ 4.4), so a flag compared with them is
# kept below it too, in its own unit: _milliseconds, _value, _bounded and
# _frame_time_us. Whole-number flags, --scale and --fps have other bounds.
class _Once(argparse.Action):
    """A flag given twice is refused: argparse would keep the last alone,
    and the runs the first named would go unjudged, unsaid."""

    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            raise argparse.ArgumentError(self, "is given twice")
        setattr(namespace, self.dest, values)


FLAG_LIMIT = Decimal(ledger.VALUE_LIMIT // 1000)


def _number(text: str) -> Decimal:
    try:
        value = Decimal(text)
    except InvalidOperation:
        why = "has an exponent too far from zero to work with" if _exponent_too_large(text) else "is not a number"
        raise argparse.ArgumentTypeError(f"'{text}' {why}") from None
    if not value.is_finite():
        raise argparse.ArgumentTypeError(f"'{text}' is not a number")
    return value


def _exponent_too_large(text: str) -> bool:
    """Whether Decimal refused `text` for its exponent alone, as it refuses
    1E-99999999999999999999999: the exponent is a whole number, and with it
    swapped for 0 the text is a finite number. The exponent is matched, not
    read with int(), which refuses past 4300 digits."""
    mantissa, has_exponent, exponent = text.strip().replace("E", "e").partition("e")
    if not (has_exponent and re.fullmatch(r"[+-]?\d+(_\d+)*", exponent)):
        return False
    try:
        return Decimal(mantissa + "e0").is_finite()
    except InvalidOperation:
        return False


def _positive(text: str) -> Decimal:
    value = _number(text)
    if value <= 0:
        raise argparse.ArgumentTypeError(f"'{text}' must be above zero")
    return value


def _above_one(text: str) -> Decimal:
    """--hitch-over's K: at 1 or less, half of a steady run would be hitches."""
    value = _bounded(text)
    if float(value) <= 1:  # as the result will show it
        raise argparse.ArgumentTypeError(f"'{text}' must be above 1")
    return value


def _as_typed(text: str) -> tuple[str, Decimal]:
    """A number above zero, with the text that gave it: the picture report
    shows --fps as it was typed (§ 4.21)."""
    return text, _positive(text)


def _non_negative(text: str) -> Decimal:
    value = _number(text)
    if value < 0:
        raise argparse.ArgumentTypeError(f"'{text}' must be 0 or more")
    return value


def _milliseconds(text: str) -> Decimal:
    """A budget compares exactly with the file's values, so it has their
    precision and range: at most three decimal places, below 1000000000."""
    value = _positive(text)
    if value >= FLAG_LIMIT:
        raise argparse.ArgumentTypeError(f"'{text}' must be below {FLAG_LIMIT}")
    if value != value.quantize(Decimal("0.001")):
        raise argparse.ArgumentTypeError(f"'{text}' has more than three decimal places")
    return value


def _value(text: str) -> Decimal:
    """A threshold or a dry-run value compares exactly with the file's
    values, so it has their precision and range."""
    value = _number(text)
    if abs(value) >= FLAG_LIMIT:
        raise argparse.ArgumentTypeError(f"'{text}' must be below {FLAG_LIMIT} in size")
    if value != value.quantize(Decimal("0.001")):
        raise argparse.ArgumentTypeError(f"'{text}' has more than three decimal places")
    return value


def _bounded(text: str) -> Decimal:
    """0 or more and below FLAG_LIMIT, so what is worked out from it
    fits a float (FLED-0023)."""
    value = _non_negative(text)
    if value >= FLAG_LIMIT:
        raise argparse.ArgumentTypeError(f"'{text}' must be below {FLAG_LIMIT}")
    return value


def _share(top: int):
    """A load limit, from 0 to its peak's top: no peak exceeds its top,
    so a limit above it never fires, as when 25 is given for 25% (DOOM
    Ants). A limit at its top turns the check off."""
    def share(text: str) -> Decimal:
        value = _non_negative(text)
        if value > top:
            raise argparse.ArgumentTypeError(f"'{text}' must be from 0 to {top}")
        return value
    return share


def _override(text: str) -> tuple[str, str]:
    """FIELD=REASON: a compare-blocking field, or a key of extra, and a
    reason that is not empty."""
    field, _, reason = text.partition("=")
    if field not in compare.OVERRIDABLE and not ledger.is_extra_name(field):
        raise argparse.ArgumentTypeError(f"'{field}' is not a compare-blocking field; those are "
                                         f"{', '.join(compare.OVERRIDABLE)}, or extra.KEY for a key a must_match names")
    if not reason.strip():
        raise argparse.ArgumentTypeError(f"--override {field} needs a reason: {field}=REASON")
    return field, reason


def _whole(text: str) -> int:
    # str.isdigit alone takes any script's digits, and superscripts int() refuses.
    if not (text.isascii() and text.isdigit()):
        raise argparse.ArgumentTypeError(f"'{text}' must be a whole number, 0 or more")
    return int(text)


def _in_range(lowest: int, highest: int):
    def whole_in_range(text: str) -> int:
        value = _whole(text)
        if not lowest <= value <= highest:
            raise argparse.ArgumentTypeError(f"'{text}' must be from {lowest} to {highest}")
        return value
    return whole_in_range


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    if _command(argv) == "bisect":
        return _bisect_main(argv)
    try:
        args = _parser().parse_args(argv)
        if args.command == "schema":  # before _renderer: it prints no result for the two flags to disagree over
            _write_bytes(schemas.data(args.name))
            return PASS
        print_as = _renderer(args)
        if args.version:
            _write(f"frameledger {VERSION}\n")
            return PASS
        result = _dispatch(args)
        text = print_as(result)
        # A command that writes a page (today report --html) renders it and
        # leaves it on args.page, as _report does; it is written here, after
        # rendering, so only printing can fail now (spec § 4.21).
        if getattr(args, "page", None) is not None:
            atomic.write(args.html, args.page, overwrite=True)
        _write(text)
    except ledger.LedgerError as error:
        _complain(error)
        return ERROR
    except KeyboardInterrupt:
        standard_error.say(INTERRUPTED)
        return ERROR
    except SystemExit as stop:  # --help prints and stops
        return stop.code if isinstance(stop.code, int) else ERROR
    except _WriteFailed as failed:  # standard output closed early, or the disk is full
        return _failed_write(failed.error, ERROR)
    except OSError as error:  # a file or process a command used
        _complain(_os_error(error))
        return ERROR
    except Exception:  # a bug in the analyser: exit 1 would read as a regression (Vestige, UT Ants, DOOM Ants)
        _print_fault()
        return ERROR
    return result["exit_code"]


def _command(argv: list[str]) -> str | None:
    """The command a command line names: its first argument not starting
    with -. The options before a command take no value, so it cannot be an
    option's value."""
    return next((arg for arg in argv if not arg.startswith("-")), None)


def _dispatch(args: argparse.Namespace) -> dict:
    if args.selftest:
        return _selftest()
    if args.command == "check":
        return _check(args)
    if args.command == "kit":
        return _kit(args.directory)
    if args.command == "report":
        return _report(args)
    if args.command == "floor":
        return _floor(args)
    if args.command == "compare":
        return _compare(args)
    if args.command == "budget":
        return _budget(args)
    if args.command == "survey":
        return _survey(args)
    if args.command == "alternate":
        return _alternate(args)
    if args.command == "import":
        return _import(args)
    if args.command == "quiet":
        return _quiet(args)
    if args.command == "explain":
        return _explain(args)
    raise ledger.LedgerError(f"name a command ({', '.join(COMMAND_NAMES)}) or --selftest; --help lists them")


def _bisect_main(argv: list[str]) -> int:
    """A bisect command line exits with a verdict's code or STOP, and nothing
    else: git bisect run reads --help's and --version's 0 as good, and a bad
    argument's 3, a traceback's 1 or a failed write's 120 as bad (DOOM Ants,
    UT Ants). Only the verdict is printed on standard output."""
    try:
        args = _parser().parse_args(argv)
        print_as = _renderer(args)
        if args.version or args.selftest:
            raise ledger.LedgerError("--version and --selftest are not a bisect; git bisect run would "
                                     "read their 0 as good")
        result = _bisect(args)
        _write(print_as(result))
        return result["exit_code"]
    except ledger.LedgerError as error:
        _complain(error)
    except KeyboardInterrupt:  # STOP ends the bisect, and marks no commit
        standard_error.say(INTERRUPTED)
    except SystemExit as stop:  # --help prints and stops; anything else says so
        if stop.code:
            standard_error.say(f"frameledger: stopped ({stop.code})")
    except _WriteFailed as failed:
        return _failed_write(failed.error, STOP)
    except OSError as error:
        _complain(_os_error(error))
    except Exception:  # a bug in the analyser must not mark the commit bad
        _print_fault()
    return STOP


STDERR_MOST = 500  # a setup error names one path and says one thing; a line of a baseline file can be any length


def _complain(error: ledger.LedgerError) -> None:
    """A setup error on standard error, cut and cleaned as plain text is
    (§ 4.8): it can quote a baseline file's line, not only the command
    line (Vestige, UT Ants)."""
    standard_error.say(f"frameledger: {render.visible(quoting.clip(str(error), STDERR_MOST))}")
    if isinstance(error, _UsageError):  # argparse's text, prog fixed as "frameledger": nothing to clean
        standard_error.say(error.usage)


def _print_fault() -> None:
    """The traceback of the exception being handled, cleaned line by line
    as all standard error is (§ 4.8): its message can quote a run file."""
    for line in traceback.format_exc().splitlines():
        standard_error.say(render.visible(line))


def _os_error(error: OSError) -> ledger.LedgerError:
    """An OSError as a setup error: its cause, and the files it names, of
    which a rename has two."""
    names = [os.fsdecode(name) for name in (error.filename, error.filename2) if name is not None]
    return ledger.LedgerError(error.strerror or str(error), " -> ".join(names) or None)


def _write(text: str) -> None:
    """Print `text` and flush it now."""
    if sys.stdout is None:  # standard output was closed before the start
        return
    try:
        sys.stdout.write(text)
    except OSError as error:
        raise _WriteFailed(error) from error
    _flush()


def _flush() -> None:
    """Flush standard output now, so a write that fails raises here and not
    at exit, where Python would end with 120."""
    if sys.stdout is None:
        return
    try:
        sys.stdout.flush()
    except OSError as error:
        raise _WriteFailed(error) from error


def _write_bytes(data: bytes) -> None:
    """Print `data` as the bytes it is. Text output would turn each line
    end into CR LF on Windows, and a schema is printed as its file is
    (FLED-0041 § 4.2)."""
    if sys.stdout is None:
        return
    raw = getattr(sys.stdout, "buffer", None)
    if raw is None:  # a caller's own text stream, which has no bytes under it
        return _write(data.decode("utf-8"))
    _flush()
    try:
        raw.write(data)
        raw.flush()
    except OSError as error:
        raise _WriteFailed(error) from error


def _failed_write(error: OSError, code: int) -> int:
    """After a failed write, point standard output at the null device, so the
    flush at exit has nothing to fail on, then say so on standard error."""
    standard_error.to_null(sys.stdout)
    standard_error.say(f"frameledger: the output could not be written ({error.strerror or error})")
    return code


def _result(command: str, verdict: str, exit_code: int, summary: list[str],
            warnings: list[dict], result: dict, overrides: Sequence[dict] = ()) -> dict:
    return {
        "frameledger": VERSION,
        "command": command,
        "verdict": verdict,
        "exit_code": exit_code,
        "summary": summary,
        "overrides": list(overrides),
        "warnings": warnings,
        "result": result,
    }


def _file_error_warning(error: ledger.LedgerError) -> dict:
    return {"code": "file_error", "message": str(error)}


def _file_error(command: str, error: ledger.LedgerError, overrides: Sequence[dict] = ()) -> dict:
    """A command's result when a file it needs cannot be read: exit 3,
    the error as the summary's last sentence and as the one warning.
    Any --override is named before it (S5)."""
    return _result(command, "error", ERROR, [*compare.overrides_sentences(overrides), f"{error}."],
                   [_file_error_warning(error)], {}, overrides)


def _check(args: argparse.Namespace) -> dict:
    """§ 4.7, and § 4.19's --strict and --expect: exit 0 when every file
    conforms, and under --strict has no warning, and under --expect
    matches; 1 when one does not; 3 when a file cannot be read."""
    paths = args.files
    if args.expect is not None and len(paths) != 1:
        raise ledger.LedgerError(f"--expect takes exactly one FILE; {len(paths)} were given")
    files, warnings, summary = [], [], []
    failed = flagged = unreadable = 0
    for path in paths:
        try:
            run = ledger.read(path)
        except ledger.LedgerError as error:
            unreadable += 1
            summary.append(f"{error}.")
            warnings.append(_file_error_warning(error))
            continue
        files.append({"path": path, "breaches": [
            {"line": b.line, "rule": b.rule, "message": b.message} for b in run.breaches]})
        if run.breaches:
            failed += 1
            first = run.breaches[0]
            places = "1 place" if len(run.breaches) == 1 else f"{len(run.breaches)} places"
            summary.append(f"{path} breaks the run-file format in {places}; "
                           f"the first is line {first.line}: {first.message}.")
        notices = run.notices + (strict.warnings(run) if args.strict else [])
        flagged += bool(args.strict and notices)
        for notice in notices:
            where = path if notice.line is None else f"{path}, line {notice.line}"
            warnings.append(notice.entry(f"{where}: {notice.message}"))
        summary += _notice_sentences(path, notices)

    result: dict = {"files": files}
    differences = []
    expected_unread = False
    gzipped = bool(files) and files[0]["breaches"][:1] == [{"line": 1, "rule": "header", "message": ledger.GZIPPED}]
    if args.expect is not None and not unreadable:
        # EXPECTED is read even for a gzipped FILE: one that cannot be read is exit 3.
        try:
            differences = expect.compare(args.expect, paths[0])
        except ledger.LedgerError as error:
            expected_unread = True
            summary.append(f"{error}.")
            warnings.append(_file_error_warning(error))
    if args.expect is not None and not unreadable and not expected_unread:
        if gzipped:  # no lines to compare (FLED-0074)
            differences = []
        # § 4.19: FILE must first meet the format, so a file that breaks it
        # never matches; its differences are still named.
        result["expect"] = {"matches": not failed and not differences,
                            "differences": [d.entry() for d in differences[:EXPECT_LISTED]]}
        if differences:
            places = "1 place" if len(differences) == 1 else f"{len(differences)} places"
            summary.append(f"{paths[0]} differs from {args.expect} in {places}; the first: "
                           f"{expect.first(differences)}.")

    total = len(paths)
    if unreadable:
        verdict, code = "error", ERROR
        summary.append(f"{unreadable} of {total} files could not be read, so they were not checked.")
    elif expected_unread:
        verdict, code = "error", ERROR
    elif failed or flagged or differences:
        verdict, code = "fail", FAIL
        if failed:
            summary.append(f"{failed} of {total} files break the run-file format.")
        if flagged:
            summary.append(f"{flagged} of {total} files have warnings, and --strict fails any warning.")
    else:
        verdict, code = "pass", PASS
        summary.append("The file meets the run-file format." if total == 1
                       else f"All {total} files meet the run-file format.")
        if args.expect is not None:
            summary.append(f"It matches {args.expect}.")
    return _result("check", verdict, code, summary, warnings, result)


def _kit(directory: str) -> dict:
    """§ 4.19: exit 0 when the kit is written; 3, writing nothing, when the
    directory holds anything, or when a write fails part-way."""
    written = kit.write(directory)
    return _result("kit", "none", PASS, [f"Wrote the kit to {directory}; its README.txt says how to use it."], [],
                   {"kit": {"directory": directory, "files": written}})


def _report(args: argparse.Namespace) -> dict:
    """§ 4.7: exit 0, or 3 when the file cannot be read or breaks the format.
    § 4.21: with --html the page is made here and kept as args.page; main
    writes it, whole or not at all, once the output is rendered and before
    it is printed. So a page that cannot be written is exit 3 with nothing
    printed, and a report that fails before printing leaves PAGE as it was."""
    budget = _page_budget(args)
    if args.html is not None:
        _refuse_page(args.html, args.file)
    try:
        run = warmup.read(args.file, args.all_frames, _warmup_us(args.warmup_s))
        built = run_report.report(run)
        built = {**built, "summary": warmup.report_sentences(run) + built["summary"],
                 "result": {**built["result"], "warmup_s": _warmup_us(args.warmup_s) / floor_check.SECOND,
                            "hitches": hitches.hitches(run, hitches.Limits(args.hitch_over, args.hitch_min_ms))}}
        built = _say_generated(built, run, args.all_frames)
    except ledger.LedgerError as error:
        return _file_error("report", error)
    result = _result("report", "none", PASS, built["summary"], built["warnings"], built["result"])
    if args.html is not None:
        args.page = picture.page(result, run, budget)
    return result


def _page_budget(args: argparse.Namespace) -> picture.Budget | None:
    """The page's budget line, from --fps, or None without it. Refuses,
    before anything is read, --fps without --html, --fps twice, and an N
    whose 1000/N ms floor's window check would refuse (§ 4.21)."""
    given = args.fps or []
    if given and args.html is None:
        raise ledger.LedgerError("--fps draws the budget line on --html's page, so it needs --html PAGE")
    if len(given) > 1:
        raise ledger.LedgerError("give --fps once: the page draws one budget line")
    if not given:
        return None
    typed, fps = given[0]
    return picture.Budget(typed, _frame_time_us(fps))


def _refuse_page(page: str, file: str) -> None:
    """Refuse a PAGE that the page must not replace (§ 4.21): the run
    file, by any path to it, a link or another spelling, which
    os.path.samefile judges by device and inode; and anything else that
    is not an earlier page, since a mistyped PAGE must not destroy a
    recording."""
    if not page:
        raise ledger.LedgerError("--html needs a file to write, and was given an empty name")
    try:
        same = os.path.samefile(page, file)
    except OSError:  # PAGE is new, or FILE is missing; either way PAGE is not FILE
        same = False
    if same:
        raise ledger.LedgerError("--html names the run file, which the page would overwrite", page)
    if os.path.lexists(page) and not picture.is_page(page):
        raise ledger.LedgerError("not a frameledger page, or cannot be read as one, and --html replaces "
                                 "only those; name a new file, or move this one away", page)


def _say_generated(built: dict, run: ledger.Run, all_frames: bool) -> dict:
    """§ 4.20 for a command judging one run: its opening sentence on
    generated frames, and the result's generated_frames and all_frames."""
    said = generated.sentence(run, all_frames)
    return {**built, "summary": ([said] if said else []) + built["summary"],
            "result": {**built["result"], "generated_frames": generated.count(run), "all_frames": all_frames}}


def _floor(args: argparse.Namespace) -> dict:
    """§ 4.7: exit 0 pass, 1 fail, 2 inconclusive, 3 when the file cannot be
    read or breaks the format."""
    if args.no_windows and args.no_frames:
        raise ledger.LedgerError("--no-windows and --no-frames together leave nothing to check")
    if args.measure not in floor_check.MEASURES:
        raise ledger.LedgerError(f"--measure {args.measure}: floor judges {' or '.join(floor_check.MEASURES)}")
    # 1000/N is the window check's limit and the default budget, so it
    # must be in range only when one of those is used.
    frame_us = (_frame_time_us(args.fps, "; to judge frames alone, pass --budget-ms and --no-windows")
                if args.budget_ms is None or not args.no_windows else None)
    if args.fps >= FLAG_LIMIT:  # with --no-windows nothing else bounds it, and sentences print it
        raise ledger.LedgerError(f"--fps {args.fps} must be below {FLAG_LIMIT}")
    budget_us = frame_us if args.budget_ms is None else _budget_us(args.budget_ms)
    try:
        run = generated.read(args.file, args.all_frames)
        built = _say_generated(floor_check.floor(run, args.fps, _warmup_us(args.warmup_s), budget_us,
                                                windows=not args.no_windows, frames=not args.no_frames,
                                                allowed=args.allow_frames, measure=args.measure),
                               run, args.all_frames)
    except ledger.LedgerError as error:
        return _file_error("floor", error)
    code = VERDICT_EXITS[built["verdict"]]
    return _result("floor", built["verdict"], code, built["summary"], built["warnings"], built["result"])


def _compare(args: argparse.Namespace) -> dict:
    """§ 4.10: exit 0 pass, 1 a measure got slower, 2 inconclusive, 3 when a
    file cannot be read or breaks the format, or the compare is refused.
    With --baseline, § 4.17, the file's runs are --old's or --base's."""
    other_flag = _pair_flag(args) or args.by_scene and "--by-scene"
    steps = _steps(args, other_flag=other_flag)
    if steps:
        for value, paths in steps.items():
            baseline.refuse_repeats(paths, f"--step {run_report.num(value)} takes each file once")
            if len(paths) < compare.FEWEST_RUNS:
                raise ledger.LedgerError(f"--step {run_report.num(value)} has {len(paths)} runs; each needs at least "
                                         f"{compare.FEWEST_RUNS}, since two give too many false changes")
        built = _compare_steps("compare", args, steps, _overrides(args.override), _named(args.measure))
        return _name_baseline(_say_settle(_say_warmup(built, args), args), None)
    kept = _take_baseline(args)
    return _name_baseline(_say_settle(_say_warmup(_compare_sets(args, kept), args), args), kept)


def _steps(args: argparse.Namespace, other_flag: str | bool = False) -> dict[Decimal, list[str]]:
    """§ 4.25's setup: {each --step's value: what follows it}, in number
    order; or {} without --varies. Under `compare` its files follow the
    value, under `alternate` its one command. `other_flag` names a flag
    given that --varies cannot go with."""
    if args.varies is None:
        if args.step:
            raise ledger.LedgerError("--step needs --varies NAME, to say which setting its value is of")
        return {}
    clash = next((flag for flag, given in (
        ("--old", args.old is not None), ("--new", args.new is not None), ("--base", args.base is not None),
        ("--variant", bool(args.variant)), ("--baseline", args.baseline is not None),
        (other_flag, bool(other_flag))) if given), None)
    if clash:
        raise ledger.LedgerError(f"--varies and --step replace --old and --new: {clash} cannot be given with them")
    if not all(args.step):
        raise ledger.LedgerError("--step needs a value: --step VALUE ...")
    values = [_step_value(given[0]) for given in args.step]
    stepping.check_setup(args.varies, values)
    given = {value: rest for value, (_, *rest) in zip(values, args.step, strict=True)}
    return {value: given[value] for value in sorted(given)}


def _step_value(text: str) -> Decimal:
    """0 or more, below FLAG_LIMIT, to at most stepping.STEP_PLACES decimal
    places. -0 is 0."""
    try:
        value = _bounded(text)
    except argparse.ArgumentTypeError as error:
        raise ledger.LedgerError(f"--step {error}") from None
    if value != value.quantize(Decimal(1).scaleb(-stepping.STEP_PLACES)):
        raise ledger.LedgerError(f"--step '{text}' has more than {stepping.STEP_PLACES} decimal places")
    return abs(value)


def _compare_steps(command: str, args: argparse.Namespace, steps: dict[Decimal, list[str]],
                   overrides: dict[str, str], named: tuple[str, ...]) -> dict:
    """§ 4.25: exit 0 every step is judged, 2 a step is not, 3 a file that
    cannot be read, a header that disagrees with its step, or a refusal.
    Never 1: a setting that costs more is not a failure."""
    try:
        built = stepping.against_previous(args.varies, steps, overrides, _floors(args), _limits(args), named,
                                          args.all_frames, _warmup_us(args.warmup_s))
    except ledger.LedgerError as error:  # S5: the overrides are named even here
        return _file_error(command, error, _listed(overrides))
    return _result(command, built["verdict"], VERDICT_EXITS[built["verdict"]], built["summary"], built["warnings"],
                   built["result"], built["overrides"])


class _Kept(NamedTuple):
    """§ 4.17: a baseline file's runs, and the side they stand in for."""
    side: str  # "old", or variants.BASE with --variant
    path: str  # the baseline file, absolute
    runs: list[str]  # its run files, absolute, in its order


def _take_baseline(args: argparse.Namespace) -> _Kept | None:
    """§ 4.17's setup: --baseline's file, read; None without the flag.
    `args` is left as given, so --old and --base stay None."""
    if args.baseline is None:
        return None
    clash = "--old" if args.old is not None else "--base" if args.base is not None else None
    if clash:
        raise ledger.LedgerError(f"--baseline names the runs {clash} would: {clash} cannot be given with it")
    if args.new is None and not args.variant:
        raise ledger.LedgerError("--baseline needs --new, or --variant NAME, to judge against it")
    path = baseline.absolute(args.baseline)
    return _Kept(variants.BASE if args.variant else "old", path, baseline.read(path))


def _name_baseline(built: dict, kept: _Kept | None) -> dict:
    """§ 4.17: every result that is not empty holds `baseline`, the file's
    path or None; with one, a sentence says which runs it names."""
    if built["result"]:
        built["result"] = {**built["result"], "baseline": kept.path if kept else None}
    if kept:
        # After the overrides sentences, which S5 keeps first.
        after = len(compare.overrides_sentences(built["overrides"]))
        built["summary"].insert(after, f"The {kept.side} runs are the baseline {kept.path}.")
    return built


def _say_warmup(built: dict, args: argparse.Namespace) -> dict:
    """§ 4.24 for a command judging many runs: every result that is not
    empty holds `warmup_s`; one whose runs were read says what was left
    out, a --measure name no run has included: the pass may be in the
    warm-up alone."""
    warmup_us = _warmup_us(args.warmup_s)
    if built["result"]:
        built["result"] = {**built["result"], "warmup_s": warmup_us / floor_check.SECOND}
    if warmup_us and _runs_read(built):
        # After the overrides sentences, which S5 keeps first.
        built["summary"].insert(len(compare.overrides_sentences(built["overrides"])), warmup.runs_sentence(warmup_us))
    return built


def _runs_read(built: dict) -> bool:
    """Whether some run was read: a dry run, a stopped alternate and an
    unread file have none of these keys, or no run in them. Pairs hold the
    files given, read or not, so there it is whether one was judged (§ 4.27)."""
    if "pairs" in built["result"]:
        return any(pair["reason"] is None for pair in built["result"]["pairs"])
    if built["command"] == "bisect":  # it lists its unread files among its runs
        return any(entry["run_id"] is not None for entry in built["result"]["runs"])
    return any(built["result"].get(key) for key in ("runs", "scenes", "variants", "steps", "named_measures"))


def _say_settle(built: dict, args: argparse.Namespace) -> dict:
    """§ 4.26: with --settle, one sentence says what the second look is."""
    if args.settle and _runs_read(built):
        # After the overrides sentences, which S5 keeps first.
        built["summary"].insert(len(compare.overrides_sentences(built["overrides"])),
                                "Under --settle a noisy measure is judged again by how its runs rank. That holds for a "
                                "number of runs picked beforehand: adding runs until a verdict comes makes a false "
                                "one likelier.")
    return built


def _compare_sets(args: argparse.Namespace, kept: _Kept | None) -> dict:
    named = _named(args.measure)
    sides = _variant_sides(args, takes_files=True, other_flag=_pair_flag(args) or args.by_scene and "--by-scene",
                           kept=kept)
    if sides:
        if kept:
            sides = {variants.BASE: kept.runs, **sides}
        for name, paths in sides.items():
            flag = "--base" if name == variants.BASE else f"--variant {name}"
            baseline.refuse_repeats(paths, f"{flag} takes each file once")
            if len(paths) < compare.FEWEST_RUNS:
                raise ledger.LedgerError(f"{flag} has {len(paths)} runs; each needs at least "
                                         f"{compare.FEWEST_RUNS}, since two give too many false changes")
        return _compare_variants("compare", sides, _overrides(args.override), args, named,
                                 from_baseline=kept is not None)
    old = kept.runs if kept else args.old
    if args.pair_by:
        return _compare_pairs(args, named)
    for label, paths in (("--old", old), ("--new", args.new)):
        baseline.refuse_repeats(paths, f"{label} takes each file once")
    if args.by_scene:
        return _compare_scenes(args, old, named, from_baseline=kept is not None)
    for label, paths in (("--old", old), ("--new", args.new)):
        if len(paths) < compare.FEWEST_RUNS:
            raise ledger.LedgerError(f"{label} has {len(paths)} runs; each set needs at least "
                                     f"{compare.FEWEST_RUNS}, since two give too many false changes")
    return _compare_paths("compare", old, args.new, _overrides(args.override), args, named,
                          from_baseline=kept is not None)


def _compare_paths(command: str, old: list[str], new: list[str], overrides: dict[str, str],
                   args: argparse.Namespace, named: tuple[str, ...], from_baseline: bool = False) -> dict:
    """§ 4.10's compare of the files at `old` and `new`; `from_baseline` says
    `old` came from a baseline file."""
    try:
        old_runs, new_runs = ([warmup.read(p, args.all_frames, _warmup_us(args.warmup_s)) for p in paths]
                              for paths in (old, new))
        built = compare.compare(old_runs, new_runs, overrides, _floors(args), _limits(args), named,
                                baseline=from_baseline, all_frames=args.all_frames)
    except ledger.LedgerError as error:  # S5: the overrides are named even here
        return _file_error(command, error, _listed(overrides))
    if built["absent"]:  # a misspelt name must not pass by judging nothing
        listed = _listed(overrides)
        return _result(command, "error", ERROR,
                       [*compare.overrides_sentences(listed), compare.absent_sentence(built["absent"])],
                       [], {"runs": built["result"]["runs"], "named_measures": list(named)}, listed)
    code = VERDICT_EXITS[built["verdict"]]
    return _result(command, built["verdict"], code, built["summary"], built["warnings"],
                   built["result"], built["overrides"])


def _variant_sides(args: argparse.Namespace, takes_files: bool, other_flag: str | bool = False,
                   kept: _Kept | None = None) -> dict:
    """§ 4.16's setup: {"base": its --base value, each variant's name: its
    --variant value}, in the order given; or {} for a command with neither
    flag, once its --old and --new are both there. With `takes_files`,
    compare's form, a variant's value is the list of files after its
    name; without, alternate's, the one command. `other_flag` names a
    flag given that --base cannot go with.

    With `kept`, a baseline's runs stand in for --old or for --base, so
    that flag is not asked for, and the base is left out of what is
    returned: the caller holds its runs."""
    kept_base = kept is not None and kept.side == variants.BASE
    if args.base is None and not args.variant:
        wanted = [("--new", args.new)] if kept else [("--old", args.old), ("--new", args.new)]
        missing = [flag for flag, value in wanted if value is None]
        if missing:
            raise ledger.LedgerError(f"give --old and --new, or --base and --variant; {missing[0]} is missing "
                                     "(--baseline FILE can stand in for --old or --base)")
        return {}
    if args.base is None and not kept_base:
        raise ledger.LedgerError("--variant needs --base, or --baseline: the runs each variant is judged against")
    if not args.variant:
        raise ledger.LedgerError("--base needs at least one --variant NAME to judge against it")
    clash = next((flag for flag, given in (("--old", args.old is not None), ("--new", args.new is not None),
                                           (other_flag, bool(other_flag))) if given), None)
    if clash:
        base_flag = "--baseline" if kept_base else "--base"  # name the flag that was given (UT Ants)
        raise ledger.LedgerError(f"{base_flag} and --variant replace --old and --new, and judge no scenes: "
                                 f"{clash} cannot be given with them")
    if not all(args.variant):
        raise ledger.LedgerError("--variant needs a name: --variant NAME ...")
    names = [given[0] for given in args.variant]
    variants.check_names(names)
    values = (given[1:] if takes_files else given[1] for given in args.variant)
    named_sides = dict(zip(names, values, strict=True))
    return named_sides if kept_base else {variants.BASE: args.base, **named_sides}


def _compare_variants(command: str, sides: dict[str, list[str]], overrides: dict[str, str],
                      args: argparse.Namespace, named: tuple[str, ...], unread_is_unjudged: bool = False,
                      from_baseline: bool = False) -> dict:
    """§ 4.16: exit 0 every variant passes, 1 a variant fails, 2 a variant
    is inconclusive or unjudged, 3 a file that cannot be read or no
    variant judged. `unread_is_unjudged` says the command named the files
    itself, as alternate does: then a bad variant file leaves that
    variant unjudged. `from_baseline` says the base's files came from a
    baseline file."""
    paths = dict(sides)
    try:
        built = variants.against_base(paths.pop(variants.BASE), paths, overrides, _floors(args), _limits(args),
                                      named, unread_is_unjudged=unread_is_unjudged, baseline=from_baseline,
                                      all_frames=args.all_frames, warmup_us=_warmup_us(args.warmup_s))
    except ledger.LedgerError as error:  # S5: the overrides are named even here
        return _file_error(command, error, _listed(overrides))
    code = VERDICT_EXITS[built["verdict"]]
    return _result(command, built["verdict"], code, built["summary"], built["warnings"],
                   built["result"], built["overrides"])


def _floors(args: argparse.Namespace) -> compare.Floors:
    return compare.Floors(args.min_ms, args.min_mb, args.min_pct, args.settle)


def _limits(args: argparse.Namespace) -> compare.LoadLimits:
    return compare.LoadLimits(args.max_load, args.max_gpu_busy)


def _named(measures: list[str]) -> tuple[str, ...]:
    """--measure's names, each checked as bisect checks its one, and no
    statistic of a measure asked for twice (FLED-0076); refused before any
    file is read or command started."""
    asked: dict[tuple[str, str, str], str] = {}  # (category, name, statistic) -> the --measure asking for it
    for text in measures:
        category, name, statistic = _parse_measure(text)
        for judged in compare.statistics_of(category, name, statistic):
            first = asked.setdefault((category, name, judged), text)
            if first != text:
                raise ledger.LedgerError(f"--measure {first} and --measure {text} both judge {category}/{name}'s "
                                         f"{judged}; give one")
    twice = [text for text, count in Counter(measures).items() if count > 1]
    if twice:
        raise ledger.LedgerError(f"--measure {twice[0]} is given twice")
    return tuple(measures)


def _parse_measure(text: str) -> tuple[str, str, str | None]:
    """A --measure's category, name and statistic: a frame measure § 4.10
    judges, a cpu or gpu pass, or a mem name, and after a `:` median,
    p99 or min, or None for the measure's own (FLED-0076, FLED-0137). A
    name holds no `:`."""
    category, name, statistic = compare.split_named(text)
    if statistic is not None and statistic not in stats.RANKS:
        raise ledger.LedgerError(f"--measure {text}: the statistic after ':' must be median, p99 or min")
    if category == "mem" and statistic in compare.EXTRA_STATISTICS:
        raise ledger.LedgerError(f"--measure {text}: a mem measure is judged by its median, so it has no "
                                 f"{statistic}")
    _parse_name(text.partition(":")[0], text, (*compare.JUDGED_FRAME_NAMES, *compare.NAMED_FRAME_NAMES))
    return category, name, statistic


def _parse_name(measure: str, given: str,
                frame_names: tuple[str, ...] = compare.JUDGED_FRAME_NAMES) -> tuple[str, str]:
    """A measure's category and name from `measure`, CATEGORY/NAME; errors
    quote `given`, the --measure as typed. A frame measure is one of
    `frame_names`; bisect passes compare.JUDGED_FRAME_NAMES alone, so it
    refuses frame/shown_interval (§ 4.11)."""
    category, slash, name = measure.partition("/")
    if not (slash and name) or category not in bisecting.CATEGORIES:
        raise ledger.LedgerError(f"--measure {given} must be frame/NAME, cpu/NAME, gpu/NAME or mem/NAME")
    if category == "frame" and name not in frame_names:
        raise ledger.LedgerError(f"--measure {given} is not judged; the frame measures are "
                                 + ", ".join(f"frame/{n}" for n in frame_names))
    return category, name


def _listed(overrides: dict[str, str]) -> list[dict]:
    return [{"field": f, "reason": r} for f, r in overrides.items()]


def _alternate(args: argparse.Namespace) -> dict:
    """§ 4.15: every setup error is exit 3 before any command starts; a run
    that fails stops the rest, exit 3; otherwise § 4.10's compare, or with
    --base § 4.16's. With --baseline, § 4.17, its side has its runs
    already: every other side's command runs, and that side's does not.
    With --varies, § 4.25, each step is a side."""
    steps = _steps(args)
    names = {stepping.step_name(args.varies, value): value for value in steps}  # each step's side, in number order
    kept = _take_baseline(args)
    if args.settle and kept:
        compare.refuse_too_many_to_settle(len(kept.runs))
    commands = ({name: steps[value][0] for name, value in names.items()}
                or _variant_sides(args, takes_files=False, kept=kept)
                or ({"new": args.new} if kept else {"old": args.old, "new": args.new}))
    named = _named(args.measure)
    out = os.path.abspath(args.out)
    overrides = _overrides(args.override)
    planned = alternate.plan(out, list(commands), args.runs, args.warmup)
    alternate.check_setup(commands, out, planned,
                          {name: f"--step {run_report.num(value)}" for name, value in names.items()})
    added = {"commands": commands, "out": out, "warmup": args.warmup}
    stopped = alternate.run_all(commands, planned)
    if stopped:
        listed = _listed(overrides)
        built = _result("alternate", "error", ERROR,
                        [*compare.overrides_sentences(listed), *alternate.stopped_sentences(stopped)],
                        [], {**added, "stopped": stopped}, listed)
        return _name_baseline(_say_settle(_say_warmup(built, args), args), kept)
    # Compared in run-number order, old-1, old-2, ..., as compare names them.
    timed = sorted((run for run in planned if run.timed), key=lambda run: run.number)
    paths = {side: [run.path for run in timed if run.side == side] for side in commands}
    if kept:
        paths = {kept.side: kept.runs, **paths}
    if steps:
        built = _compare_steps("alternate", args, {value: paths[name] for name, value in names.items()}, overrides,
                               named)
    elif variants.BASE in paths:
        built = _compare_variants("alternate", paths, overrides, args, named, unread_is_unjudged=True,
                                  from_baseline=kept is not None)
    else:
        built = _compare_paths("alternate", paths["old"], paths["new"], overrides, args, named,
                               from_baseline=kept is not None)
    built["result"] = {**built["result"], **added, "stopped": None}
    return _name_baseline(_say_settle(_say_warmup(built, args), args), kept)


def _compare_scenes(args: argparse.Namespace, old: list[str], named: tuple[str, ...], from_baseline: bool) -> dict:
    """§ 4.14: exit 0 every scene passes, 1 a scene fails, 2 a scene is
    inconclusive or unjudged or a file unread, 3 a bad flag or no scene
    judged. The run counts are checked per scene, not here. No
    LedgerError is caught, unlike _compare_paths: by_scene turns a file
    it cannot read into an unread run or an unjudged scene."""
    built = scenes.by_scene(old, args.new, _overrides(args.override), _floors(args), _limits(args),
                            named, baseline=from_baseline, all_frames=args.all_frames,
                            warmup_us=_warmup_us(args.warmup_s))
    code = VERDICT_EXITS[built["verdict"]]
    return _result("compare", built["verdict"], code, built["summary"], built["warnings"],
                   built["result"], built["overrides"])


def _pair_flag(args: argparse.Namespace) -> str | None:
    """§ 4.27: --pair-by as given, or None; refused beside a flag that
    judges sets of runs, which a pair is not."""
    if args.pair_by is None:
        return None
    clash = next((flag for flag, given in (("--by-scene", args.by_scene), ("--settle", args.settle),
                                           ("--baseline", args.baseline is not None)) if given), None)
    if clash:
        raise ledger.LedgerError(f"--pair-by judges one old run against one new run at a time: {clash} cannot be "
                                 "given with it")
    return "--pair-by"


def _compare_pairs(args: argparse.Namespace, named: tuple[str, ...]) -> dict:
    """§ 4.27: exit 0 no change for the worse, 1 a measure got worse over
    the pairs, 2 not clear or a pair left out, 3 no pair compared. A file
    that cannot be read is left out, with its pair, never a LedgerError."""
    built = pairing.compare_pairs(args.old, args.new, args.pair_by, _overrides(args.override), _floors(args),
                                  _limits(args), named, all_frames=args.all_frames,
                                  warmup_us=_warmup_us(args.warmup_s))
    return _result("compare", built["verdict"], VERDICT_EXITS[built["verdict"]], built["summary"], built["warnings"],
                   built["result"], built["overrides"])


def _budget(args: argparse.Namespace) -> dict:
    """§ 4.12: exit 0 every budget holds, 1 a pass is over budget, 2
    inconclusive, 3 when either file cannot be read or is wrong, or the run
    does not have the budget file's settings."""
    try:
        run = generated.read(args.file, args.all_frames)
        built = _say_generated(budgeting.judge(run, budgeting.read(args.budgets), _warmup_us(args.warmup_s)),
                               run, args.all_frames)
    except ledger.LedgerError as error:
        return _file_error("budget", error)
    code = VERDICT_EXITS[built["verdict"]]
    return _result("budget", built["verdict"], code, built["summary"], built["warnings"], built["result"])


def _survey(args: argparse.Namespace) -> dict:
    """§ 4.13: exit 0 every run judged and none flagged, 1 a run flagged, 2
    none flagged but a run unjudged or inconclusive, 3 a bad flag. A file
    that cannot be read is one of the runs, not an error."""
    budget_us = _frame_time_us(args.fps) if args.budget_ms is None else _budget_us(args.budget_ms)
    built = survey.survey(args.files, budget_us, _warmup_us(args.warmup_s), args.allow_frames, args.all_frames)
    code = VERDICT_EXITS[built["verdict"]]
    return _result("survey", built["verdict"], code, built["summary"], built["warnings"], built["result"])


def _import(args: argparse.Namespace) -> dict:
    """§ 4.18: exit 0 when the run file is written, 3 on any refusal, with
    nothing written."""
    if args.source != "presentmon":
        raise ledger.LedgerError("name what to import: import presentmon CAPTURE -o RUN")
    facts = {name.removeprefix("fact_"): value for name, value in vars(args).items()
             if name.startswith("fact_") and value is not None}
    chosen = presentmon.Chosen(args.process, args.pid, args.swapchain)
    built = presentmon.import_capture(args.capture, args.output, chosen, facts, args.engine, args.started,
                                      args.presentmon_version)
    notices = built["notices"]
    return _result("import", "none", PASS, run_report.warning_sentences(notices) + built["summary"],
                   run_report.warning_entries(notices), {"import": built["import"]})


def _explain(args: argparse.Namespace) -> dict:
    """§ 4.23: exit 0 once the file is read, slow frames or none; 3 when it
    cannot be read or breaks the format, or --frame names a frame it cannot
    explain, which is a bad flag and prints no result."""
    top = None if args.frame is not None else args.top or explain.DEFAULT_TOP
    try:
        run = generated.read(args.file, args.all_frames)
        built = _say_generated(explain.explain(run, top, args.frame, _warmup_us(args.warmup_s)), run, args.all_frames)
    except explain.FrameRefused:
        raise
    except ledger.LedgerError as error:
        return _file_error("explain", error)
    return _result("explain", "none", PASS, built["summary"], built["warnings"], built["result"])


def _quiet(args: argparse.Namespace) -> dict:
    """§ 4.22: exit 0 the GPU was quiet, 1 it was not, 3 when no device is
    found. An interrupt while it reads during a long wait is exit 3 too, as a setup
    error, so a script never reads it as quiet."""
    try:
        built = quiet.quiet(args.seconds, args.max_gpu_busy, args.wait_s, args.device)
    except KeyboardInterrupt:
        raise ledger.LedgerError("stopped by an interrupt before the GPU was judged") from None
    code = VERDICT_EXITS[built["verdict"]]
    return _result("quiet", built["verdict"], code, built["summary"], built["warnings"], built["result"])


def _frame_time_us(fps: Decimal, hint: str = "") -> int:
    """1000/--fps ms in whole microseconds, rounded up, once it is in range:
    0.001 ms to below FLAG_LIMIT. Either refusal is exit 3, not a traceback.
    An --fps beyond decimal arithmetic makes 1000/N overflow, as 1e-999999
    does, or underflow to zero, as 1e1000030 does, so no frame time exists
    to print; that refusal gives the range only."""
    outside = f"outside 0.001 to {FLAG_LIMIT} ms{hint}"
    try:
        with localcontext() as context:
            context.traps[Underflow] = True
            raw_frame_ms = 1000 / fps
            frame_us = floor_check.frame_time_us(fps)
    except DecimalException:
        raise ledger.LedgerError(f"--fps {fps} gives a frame time {outside}") from None
    # Rounded up, anything above 0 ms would pass a lower bound, so the
    # bound is on the exact value.
    if not (raw_frame_ms >= Decimal("0.001") and frame_us < FLAG_LIMIT * 1000):
        raise ledger.LedgerError(f"--fps {fps} gives a frame time of {raw_frame_ms:.3e} ms, {outside}")
    return frame_us


def _budget_us(budget_ms: Decimal) -> int:
    """--budget-ms has at most three places, so it is a whole number of microseconds."""
    return int(budget_ms * 1000)


def _warmup_us(seconds: Decimal) -> int:
    """--warmup-s in whole microseconds. _bounded keeps it below
    FLAG_LIMIT seconds, so the product cannot overflow."""
    return int((seconds * 1_000_000).to_integral_value(ROUND_HALF_UP))


def _overrides(pairs: list[tuple[str, str]]) -> dict[str, str]:
    overrides: dict[str, str] = {}
    for field, reason in pairs:
        if field in overrides:
            raise ledger.LedgerError(f"--override {field} is given twice")
        overrides[field] = reason
    return overrides


def _bisect(args: argparse.Namespace) -> dict:
    """§ 4.11: exit 0 good, 1 bad, 125 skip, 128 stop. A flag problem raises
    LedgerError, which _bisect_main turns into STOP."""
    wanted = _wanted(args)
    overrides = _overrides(args.override)
    _check_bisect_flags(args, wanted)
    default = compare.DEFAULT_FLOORS
    floors = compare.Floors(
        min_ms=default.min_ms if args.min_ms is None else args.min_ms,
        min_mb=default.min_mb if args.min_mb is None else args.min_mb,
        min_pct=default.min_pct if args.min_pct is None else args.min_pct)
    for flag, paths in (("--tested", args.tested), ("--good", args.good), ("--bad", args.bad)):
        baseline.refuse_repeats(paths or [], f"{flag} takes each file once")
    tested, good, bad = (_load(paths, args.all_frames, _warmup_us(args.warmup_s))
                         for paths in (args.tested, args.good, args.bad))
    built = bisecting.bisect(wanted, tested, good, bad, overrides, floors, bad_above=args.bad_above,
                             dry_value=args.dry_run, skip_straddle=args.skip_straddle, all_frames=args.all_frames)
    return _say_warmup(_result("bisect", built["verdict"], bisecting.VERDICT_CODES[built["verdict"]],
                               built["summary"], built["warnings"], built["result"], built["overrides"]), args)


def _wanted(args: argparse.Namespace) -> bisecting.Wanted:
    """The measure and frames, refusing what would skip every commit."""
    if ":" in args.measure:
        raise ledger.LedgerError(f"--measure {args.measure}: bisect takes --statistic, not a ':' suffix")
    category, name = _parse_name(args.measure, args.measure)
    if args.statistic != "median" and category == "mem":
        raise ledger.LedgerError(f"--statistic {args.statistic} is not for a mem measure, which is judged by its "
                                 "median")
    if category == "frame" and args.depth is not None:
        raise ledger.LedgerError("--depth picks a pass's depth; a frame measure has none")
    if args.kind == "":
        raise ledger.LedgerError("--kind needs a segment kind; --unsegmented judges the frames with none")
    if args.kind is not None and ":" in args.kind:
        raise ledger.LedgerError(f"--kind {args.kind} is a segment; --segment {args.kind} judges one segment")
    if args.segment is not None:
        kind, colon, ident = args.segment.partition(":")
        if not (colon and kind and ident):
            raise ledger.LedgerError(f"--segment {args.segment} must be KIND:ID, such as view:2")
    return bisecting.Wanted(category, name, args.statistic, args.depth, args.kind, args.segment)


def _check_bisect_flags(args: argparse.Namespace, wanted: bisecting.Wanted) -> None:
    """The flag combinations § 4.11 stops on."""
    references = args.good is not None or args.bad is not None
    if references and args.bad_above is not None:
        raise ledger.LedgerError("give --bad-above X, or --good FILE... and --bad FILE..., not both")
    if not references and args.bad_above is None:
        raise ledger.LedgerError("give --bad-above X, or --good FILE... and --bad FILE...")
    if references and (args.good is None or args.bad is None):
        raise ledger.LedgerError("--good and --bad go together")
    floors = [flag for flag, given in (("--min-ms", args.min_ms), ("--min-mb", args.min_mb),
                                       ("--min-pct", args.min_pct)) if given is not None]
    if floors and not references:
        raise ledger.LedgerError(f"{floors[0]} sets the references' floor, so it does nothing with --bad-above")
    # A floor in the wrong unit would silently do nothing (DOOM Ants).
    if wanted.category == "mem" and args.min_ms is not None:
        raise ledger.LedgerError("--min-ms is in ms; a mem measure's floor is --min-mb")
    if wanted.category != "mem" and args.min_mb is not None:
        raise ledger.LedgerError("--min-mb is in MB, for a mem measure; this measure's floor is --min-ms")
    if args.dry_run is not None and args.tested:
        raise ledger.LedgerError("--dry-run judges a value instead of run files; give one or the other")
    if args.dry_run is not None and args.skip_straddle:
        raise ledger.LedgerError("--skip-straddle needs tested runs, and a dry run has none")
    if args.dry_run is None and not args.tested:
        raise ledger.LedgerError("give --tested FILE... for the commit under test, or --dry-run VALUE")


def _load(paths: list[str] | None, all_frames: bool, warmup_us: int) -> list[bisecting.Loaded]:
    """Each file's Run, or why it could not be read. bisecting.py decides what
    that means: a tested file skips the commit (UT Ants), a reference stops."""
    loaded = []
    for path in paths or []:
        try:
            loaded.append(bisecting.Loaded(path, warmup.read(path, all_frames, warmup_us), None))
        except ledger.LedgerError as error:
            loaded.append(bisecting.Loaded(path, None, error.reason))
    return loaded


def _notice_sentences(path: str, notices: list[ledger.Notice]) -> list[str]:
    """One sentence per kind of warning, a code and its rule, naming its
    first line, so a run with a thousand negative values does not open
    with a thousand lines."""
    by_kind: dict[tuple[str, str | None], list[ledger.Notice]] = {}
    for notice in notices:
        by_kind.setdefault((notice.code, notice.rule), []).append(notice)
    sentences = []
    for group in by_kind.values():
        first = group[0]
        where = path if first.line is None else f"{path}, line {first.line}"
        sentences.append(f"{where}: {first.message}{ledger.more_like_it(sum(n.count for n in group))}.")
    return sentences


def _selftest() -> dict:
    checks = selftest.run()
    failed = [c for c in checks if not c.passed]
    if failed:
        summary = [f"Self-test check failed: {c.name}{f' (raised {c.raised})' if c.raised else ''}."
                   for c in failed]
        summary.append(f"{len(failed)} of {len(checks)} self-test checks failed; "
                       "this copy of frameledger is not working.")
        verdict, code = "fail", FAIL
    else:
        summary = [f"All {len(checks)} self-test checks passed."]
        verdict, code = "pass", PASS
    return _result("selftest", verdict, code, summary, [],
                   {"checks": [{"name": c.name, "pass": c.passed} for c in checks]})
