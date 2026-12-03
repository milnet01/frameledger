"""Baseline files and the runs they are held against: `write_runs` and
`write_baseline` put them in a directory, `started` sets each run's start time.
Used by test_baseline and test_plain_text.
"""

import re
from pathlib import Path


KEYWORD = "# frameledger-baseline"


LINE_1 = KEYWORD + ' {"schema":1}'


def write_runs(folder: Path, label: str, texts: list[str]) -> list[str]:
    folder.mkdir(parents=True, exist_ok=True)
    paths = [folder / f"{label}-{i}.csv" for i, _ in enumerate(texts, 1)]
    for path, text in zip(paths, texts, strict=True):
        path.write_text(text, encoding="utf-8")
    return [str(path) for path in paths]


def write_baseline(path: Path, lines: list[str], line_1: str = LINE_1) -> str:
    path.write_text("\n".join([line_1, *lines]) + "\n", encoding="utf-8")
    return str(path)


def started(texts: list[str], *starts: str) -> list[str]:
    """Each run text with its started_utc replaced, in order."""
    return [re.sub(r'"started_utc": "[^"]*"', f'"started_utc": "{start}"', text, count=1)
            for text, start in zip(texts, starts, strict=True)]
