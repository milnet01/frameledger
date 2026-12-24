"""The documentation checks the gate runs, locally and on GitHub alike.

Over every tracked Markdown file:

- a relative link names a file that exists, and its `#anchor`, if any,
  names a heading in the target, slugged as GitHub slugs them;
- a cited test, `tests/<file>.py::<name>` or `tests/<file>.py::<Class>::<name>`,
  names a test function, or a method of that class, in that file.
  A cited file that does not exist yet is a test still to be built (a
  spec names its tests before they are written), so it is not an error.

Standard library only. Exit 0 when every check holds, 1 otherwise, with
one line per problem.
"""

from __future__ import annotations

import ast
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# CommonMark: a fence is indented three spaces at most; a closing one
# holds nothing after its marker but spaces.
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")
CLOSING_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})\s*")
# A span closes on a run of backticks as long as the one that opened it.
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)", re.DOTALL)
# A line that starts a block of its own, which no span or link reaches into.
BLOCK_START = re.compile(r"\s*(?:[-*+] |[0-9]+[.)] |#{1,6}\s|\|)")
QUOTE = re.compile(r"(?: {0,3}> ?)+")  # a block quote's marks, at the line's start
INLINE_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
REFERENCE_LINK = re.compile(r"^[ \t]*\[[^\]\n]+\]:[ \t]*(\S+)", re.MULTILINE)
HEADING = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$")
CITED_TEST = re.compile(r"(tests/[\w/.-]+\.py)::(\w+)(?:::(\w+))?")
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def tracked_markdown() -> list[Path]:
    """Tracked files only, so a local run sees what a GitHub checkout sees."""
    listed = subprocess.run(["git", "ls-files", "-z", "*.md"], cwd=ROOT, capture_output=True,
                            check=True).stdout.decode()
    return [ROOT / name for name in listed.split("\0") if name]


def prose_lines(path: Path) -> list[tuple[int, str]]:
    """(line number, text) for each line outside a fenced code block. A
    fence closes only on a run of its own character at least as long,
    alone on its line, as GitHub reads it: a ~~~ or ```python line inside
    a ``` block is code."""
    lines, opened = [], None
    for number, text in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        fence = FENCE.match(text) if opened is None else None
        # A backtick fence's opening line holds no other backtick: ```x``` is a code span.
        if fence and not (fence.group(1)[0] == "`" and "`" in text[fence.end():]):
            opened = fence.group(1)
        elif opened is not None:
            closing = CLOSING_FENCE.fullmatch(text)
            if closing and closing.group(1)[0] == opened[0] and len(closing.group(1)) >= len(opened):
                opened = None
        else:
            lines.append((number, text))
    return lines


def paragraphs(path: Path) -> list[tuple[int, str]]:
    """(first line's number, text) for each run of prose lines read as one
    block: a code span or a link's text may cross a line end inside it."""
    blocks: list[tuple[int, list[str]]] = []
    last, open_block = 0, False
    for number, text in prose_lines(path):
        unquoted = QUOTE.sub("", text, count=1) if QUOTE.match(text) else text
        if not unquoted.strip():
            open_block = False
        elif open_block and number == last + 1 and not BLOCK_START.match(unquoted):
            blocks[-1][1].append(text)
        else:
            blocks.append((number, [text]))
            open_block = not HEADING.match(text)
        last = number
    return [(number, "\n".join(lines)) for number, lines in blocks]


def slug(heading: str) -> str:
    """GitHub's anchor for a heading: a link keeps its text, other markup
    and punctuation go, then lower case with spaces as hyphens."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = re.sub(r"[^\w\- ]", "", text.lower())
    return text.replace(" ", "-")


def anchors(path: Path) -> set[str]:
    """Every heading's anchor; a repeated heading gets -1, -2 and so on."""
    found: set[str] = set()
    seen: dict[str, int] = {}
    for _, text in prose_lines(path):
        match = HEADING.match(text)
        if not match:
            continue
        base = slug(match.group(1))
        count = seen.get(base, 0)
        seen[base] = count + 1
        found.add(base if count == 0 else f"{base}-{count}")
    return found


def link_problems(path: Path) -> list[str]:
    problems = []
    for first, text in paragraphs(path):
        # A span goes, its line ends stay, so a line number still counts them.
        text = CODE_SPAN.sub(lambda span: "\n" * span.group().count("\n"), text)
        for found in [*INLINE_LINK.finditer(text), *REFERENCE_LINK.finditer(text)]:
            target, number = found.group(1), first + text.count("\n", 0, found.start(1))
            if "://" in target or target.startswith("mailto:"):
                continue
            file_part, _, anchor = (urllib.parse.unquote(part) for part in target.partition("#"))
            # A leading / is the repository's root, as GitHub reads it.
            base = ROOT if file_part.startswith("/") else path.parent
            linked = (base / file_part.lstrip("/")).resolve() if file_part else path
            where = f"{path.relative_to(ROOT)}:{number}"
            if not linked.exists():
                problems.append(f"{where}: link to {target}: no such file")
            # Only a Markdown file's anchors can be worked out here, so an
            # anchor into any other file, such as #L10, is not checked.
            elif anchor and linked.suffix == ".md" and anchor not in anchors(linked):
                problems.append(f"{where}: link to {target}: no heading with that anchor")
    return problems


def test_problems(path: Path) -> list[str]:
    problems = []
    for number, text in prose_lines(path):
        for file_name, name, method in CITED_TEST.findall(text):
            test_file = ROOT / file_name
            if not test_file.exists():
                continue  # a test still to be built
            tree = ast.parse(test_file.read_text(encoding="utf-8"))
            if method:  # Class::method: a method of that class
                defined = {node.name for group in tree.body if isinstance(group, ast.ClassDef) and
                           group.name == name for node in group.body if isinstance(node, FUNCTIONS)}
            else:  # a test or a class at the top of the file, as pytest names them
                defined = {node.name for node in tree.body if isinstance(node, (*FUNCTIONS, ast.ClassDef))}
            if (method or name) not in defined:
                cited = f"{name}::{method}" if method else name
                problems.append(f"{path.relative_to(ROOT)}:{number}: cites {file_name}::{cited}, "
                                "which that file does not define")
    return problems


def main() -> int:
    problems = []
    for path in tracked_markdown():
        problems += link_problems(path) + test_problems(path)
    for problem in problems:
        print(problem)
    print(f"check_docs: {len(problems)} problems" if problems else "check_docs: links and cited tests hold")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
