"""Assumptions of a build in a story (hub US-0089, specification ADR-0039):

    ## Assumptions

    - AC-2 (build, open): The list is sorted by date, newest first.
    - AC-3 (build): An empty name is refused.

An open assumption waits for the person; a confirmed one has lost the word open. The section and
the words are read in every language spine knows, so that a heading in another language than the
profile's is still found. Only a line that begins like an assumption of the build, `- AC-n (build`,
is one; any other text in the section belongs to the specification and is left alone (hub
US-0090).
"""

from __future__ import annotations

import re
from typing import List, NamedTuple, Optional, Tuple

from .text import TEXTS

HEADING = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t#]*$")


class Assumption(NamedTuple):
    criterion: str
    text: str
    open: bool
    line: int  # index of the line in the text


def _words() -> Tuple[set, set, set]:
    """(section names, the word build, the word open) in every language, lower case."""
    names = {t["assumptions"].lower() for t in TEXTS.values()}
    build = {t["assumption.build"].lower() for t in TEXTS.values()}
    opened = {t["assumption.open"].lower() for t in TEXTS.values()}
    return names, build, opened


_LINE = re.compile(r"^- (\S+) \(([^),]+)(?:, *([^)]+))?\): *(.+)$")
_BEGIN = re.compile(r"^- \S+ \(\s*([^\s,):]+)")  # how an assumption of the build begins


def section(lines: List[str]) -> Optional[Tuple[int, int]]:
    """(first line after the heading, end) of the section of assumptions, or None."""
    names, _, _ = _words()
    start = None
    for i, line in enumerate(lines):
        m = HEADING.match(line)
        if not m:
            continue
        if start is not None and len(m.group(1)) <= 2:
            return start, i
        if len(m.group(1)) == 2 and m.group(2).strip().lower() in names:
            start = i + 1
    return (start, len(lines)) if start is not None else None


def read(text: str) -> Tuple[List[Assumption], List[Tuple[int, str]]]:
    """(the assumptions, the malformed lines as (index, line)) of a story's text. A line that does
    not begin like an assumption of the build is text of the specification: neither."""
    lines = text.split("\n")
    where = section(lines)
    if where is None:
        return [], []
    _, build, opened = _words()
    found, malformed = [], []
    for i in range(*where):
        line = lines[i].strip()
        if not line or line.startswith("<!--"):
            continue
        begin = _BEGIN.match(line)
        if not begin or begin.group(1).lower() not in build:
            continue  # text of the specification (hub US-0090)
        m = _LINE.match(line)
        if m and m.group(2).strip().lower() in build and re.fullmatch(r"AC-\d+", m.group(1)) \
                and (m.group(3) is None or m.group(3).strip().lower() in opened):
            found.append(Assumption(m.group(1), m.group(4).strip(), m.group(3) is not None, i))
        else:
            malformed.append((i, line))
    return found, malformed


def confirm(text: str, criterion: str) -> Tuple[str, int]:
    """The text with the open assumptions of a criterion confirmed, and how many there were."""
    lines = text.split("\n")
    found, _ = read(text)
    count = 0
    for a in found:
        if a.criterion == criterion and a.open:
            lines[a.line] = re.sub(r",\s*[^)]+\):", "):", lines[a.line], count=1)
            count += 1
    return "\n".join(lines), count
