"""Baseline files and the runs they are held against: `write_baseline`
writes one, `started` sets each run's start time.
"""

import re
from pathlib import Path


KEYWORD = "# frameledger-baseline"


LINE_1 = KEYWORD + ' {"schema":1}'


def write_baseline(path: Path, lines: list[str], line_1: str = LINE_1) -> str:
    path.write_text("\n".join([line_1, *lines]) + "\n", encoding="utf-8")
    return str(path)


def started(texts: list[str], *starts: str) -> list[str]:
    """Each run text with its started_utc replaced, in order."""
    return [re.sub(r'"started_utc": "[^"]*"', f'"started_utc": "{start}"', text, count=1)
            for text, start in zip(texts, starts, strict=True)]
