"""Resolve the conflicts of a merge that lie inside generated regions (hub US-0091).

A conflict that lies wholly inside a generated region on both sides is resolved with one side;
`render` writes the region anew afterwards anyway (STANDARD 5). Conflicts in hand-written text stay
with their markers for the person. Nothing is committed.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

OPEN = re.compile(r"^\s*<!-- generated:[^>]*-->\s*$")
CLOSE = re.compile(r"^\s*<!-- /generated -->\s*$")


class ResolveError(Exception):
    pass


def _inside(lines: List[str], start: int, end: int) -> bool:
    """Whether lines[start:end] (possibly empty) lie inside one generated region, markers excluded."""
    depth = False
    for line in lines[:start]:
        if OPEN.match(line):
            depth = True
        elif CLOSE.match(line):
            depth = False
    return depth and not any(OPEN.match(l) or CLOSE.match(l) for l in lines[start:end])


def text(content: str) -> Tuple[str, List[int]]:
    """The content with every conflict inside a generated region resolved to our side, and the line
    numbers (counted from 1, in the result) of the conflicts that remain."""
    lines = content.splitlines(keepends=True)
    parts = []  # str for a common line, or (block, ours, theirs) for a conflict
    i = 0
    while i < len(lines):
        if not lines[i].startswith("<<<<<<<"):
            parts.append(lines[i])
            i += 1
            continue
        block, ours, theirs, side = [lines[i]], [], [], "ours"
        i += 1
        while i < len(lines) and not lines[i].startswith(">>>>>>>"):
            line = lines[i]
            block.append(line)
            if line.startswith("|||||||"):
                side = "base"
            elif line.rstrip("\r\n") == "=======":
                side = "theirs"
            elif side == "ours":
                ours.append(line)
            elif side == "theirs":
                theirs.append(line)
            i += 1
        if i < len(lines):
            block.append(lines[i])
            i += 1
        parts.append((block, ours, theirs))

    def side_text(pick: int) -> Tuple[List[str], List[Tuple[int, int]]]:
        out, spans = [], []
        for part in parts:
            if isinstance(part, str):
                out.append(part)
            else:
                start = len(out)
                out.extend(part[pick])
                spans.append((start, len(out)))
        return out, spans

    ours_lines, ours_spans = side_text(1)
    theirs_lines, theirs_spans = side_text(2)
    result, remaining, k = [], [], 0
    for part in parts:
        if isinstance(part, str):
            result.append(part)
            continue
        if _inside(ours_lines, *ours_spans[k]) and _inside(theirs_lines, *theirs_spans[k]):
            result.extend(part[1])
        else:
            remaining.append(len(result) + 1)
            result.extend(part[0])
        k += 1
    return "".join(result), remaining


def _git(root: Path, *args: str) -> str:
    run = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if run.returncode != 0:
        first = (run.stderr.strip().splitlines() or [f"git {' '.join(args)} failed"])[0]
        raise ResolveError(first)
    return run.stdout


def unmerged(root: Path) -> List[str]:
    """The files of the project that Git marks as unmerged, relative to the project root."""
    try:
        _git(root, "rev-parse", "--is-inside-work-tree")
    except ResolveError:
        raise ResolveError("not a Git repository; resolve works on a merge in progress") from None
    out = _git(root, "diff", "--name-only", "--diff-filter=U", "--relative")
    return sorted(set(l for l in out.splitlines() if l.strip()))


def files(root: Path) -> Tuple[List[str], List[Tuple[str, Optional[int]]]]:
    """Resolve what lies inside generated regions in every unmerged file: (files without a conflict
    left, (file, line) of every conflict left; line None for a conflict that is not in the text)."""
    clean, remaining = [], []
    for rel in unmerged(root):
        path = root / rel
        if not path.is_file():
            remaining.append((rel, None))  # deleted on one side: for the person
            continue
        old = path.read_text(encoding="utf-8")
        new, left = text(old)
        if new != old:
            path.write_text(new, encoding="utf-8")
        if left:
            remaining.extend((rel, n) for n in left)
        else:
            clean.append(rel)
    return clean, remaining


def stage(root: Path, paths: List[str]) -> None:
    if paths:
        _git(root, "add", "--", *paths)
