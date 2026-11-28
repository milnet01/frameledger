"""How a message quotes and lists what it names: a value from a file
cut short, a header string with its backslashes doubled, a list that
cannot flood a line, and the names this analyser knows joined in full.

A message that quotes a value from a file goes through here
(docs/specs/FLED-0001-run-file-format.md § 4.8), so every such message
quotes alike. Nothing here reads a file.
"""

from __future__ import annotations

LONG_QUOTE = 60  # for a value that is a sentence of its own, such as a renderer's name
LISTED = 5  # a quoted list names this many entries and counts the rest, so it cannot flood a line


def clip(text: str, most: int = 20) -> str:
    """A field short enough to quote in a sentence: at most `most`
    characters. A longer one keeps both ends, since two renderers or two
    drivers mostly differ at the end, in a version (Vestige). Any text
    from a file that a message quotes goes through here or `quoted`
    (§ 4.8): tests/test_plain_text.py feeds each one far too much."""
    if len(text) <= most:
        return text
    head = (most - 2) // 2
    return f"{text[:head]}...{text[len(text) - (most - 3 - head):]}"


def quoted(text: str, most: int = 20) -> str:
    """A header string as a sentence quotes it: cut to `most` characters,
    and each backslash doubled. Plain text shows a line break in it as
    `\\n` (render.visible), and the doubling keeps the typed characters
    backslash and n from reading as one (§ 4.8; Vestige, UT Ants). The
    cut comes first, so an escape is never cut in half; a value of
    nothing but control characters is then up to six times `most` wide."""
    return clip(text, most).replace("\\", "\\\\")


def listed(names) -> str:
    """`a`, `a and b`, `a, b and c`, and past LISTED names `a, b, c, d, e
    and N more`: values from a file as a sentence lists them."""
    names = list(names)
    if len(names) > LISTED:
        names = [*names[:LISTED], f"{len(names) - LISTED} more"]
    return "".join(names) if len(names) < 2 else f"{', '.join(names[:-1])} and {names[-1]}"


def listed_names(names: list[str]) -> str:
    """`a`, `a and b`, `a, b and c`, every name: for names this analyser
    knows, which need no cut (`listed` is for values from a file). Unlike
    `listed`, it needs at least one name: an empty list raises IndexError."""
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"
