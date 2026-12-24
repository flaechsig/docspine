"""`renumber OLD NEW`: give an artifact a new ID and update every reference in docs/.

On a branch, a new ID is a reservation; it becomes final once it is on the main branch
(STANDARD 2.7). When two branches took the same number, the later one renumbers its own.
Occurrences outside docs/ (for example test names) are reported, not changed.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import List, Tuple

from . import model
from .project import SKIP_DIRS, Project
from .text import NOT_FOREIGN

SKIP_OUTSIDE = SKIP_DIRS | {"target", "build", "dist", ".spine", ".docspine", "docs"}


class RenumberError(Exception):
    pass


def _kind(artifact_id: str) -> str:
    for kind in model.id_kinds():
        if model.id_pattern(kind).match(artifact_id):
            return kind
    raise RenumberError(f"'{artifact_id}' is not a valid ID")


def run(project: Project, old: str, new: str) -> Tuple[List[str], List[str]]:
    """Returns (changed files, files outside docs/ that still contain the old ID)."""
    kind = _kind(old)
    if _kind(new) != kind:
        raise RenumberError(f"'{old}' and '{new}' are different kinds of artifact")
    if old.split("-", 1)[0] != new.split("-", 1)[0]:
        # the kind of a risk changes by superseding it, not by renumbering (ADR-0029)
        raise RenumberError(f"'{old}' and '{new}' have different prefixes; supersede the risk instead")
    ids = project.by_id()
    if old not in ids:
        raise RenumberError(f"'{old}' does not exist")
    if new in ids or (project.docs / model.folders()[kind] / f"{new}.md").exists():
        raise RenumberError(f"'{new}' already exists")

    # a reference <neighbour>:<ID> names another project's artifact and stays (ADR-0046)
    word = re.compile(r"(?<![\w-])" + NOT_FOREIGN + re.escape(old) + r"(?![\w])")
    changed = []
    source = ids[old].path
    target = source.with_name(f"{new}.md")
    source.rename(target)
    changed.append(project.rel(target))
    for path in sorted(project.docs.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        updated = word.sub(new, text)
        if updated != text:
            path.write_text(updated, encoding="utf-8")
            rel = project.rel(path)
            if rel not in changed:
                changed.append(rel)

    elsewhere = []
    for dirpath, dirnames, filenames in os.walk(project.root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_OUTSIDE)
        for name in sorted(filenames):
            path = Path(dirpath) / name
            try:
                if word.search(path.read_text(encoding="utf-8")):
                    elsewhere.append(project.rel(path))
            except (UnicodeDecodeError, OSError):
                continue
    return changed, elsewhere


def run_many(project: Project, pairs: List[Tuple[str, str]]) -> Tuple[List[str], List[str]]:
    """Several renumberings in one step (hub US-0104 AC-3): old and new numbers may overlap, such
    as US-0005 → US-0004 and US-0004 → US-0003. Every file is renamed through a temporary name and
    every reference is replaced at once, so that no ID is renumbered twice."""
    ids = project.by_id()
    olds = [o for o, _ in pairs]
    news = [n for _, n in pairs]
    if len(set(olds)) != len(olds) or len(set(news)) != len(news):
        raise RenumberError("an ID appears twice on one side of the list")
    for old, new in pairs:
        kind = _kind(old)
        if _kind(new) != kind:
            raise RenumberError(f"'{old}' and '{new}' are different kinds of artifact")
        if old.split("-", 1)[0] != new.split("-", 1)[0]:
            raise RenumberError(f"'{old}' and '{new}' have different prefixes; supersede the risk instead")
        if old not in ids:
            raise RenumberError(f"'{old}' does not exist")
        if new not in olds and (new in ids or (project.docs / model.folders()[kind] / f"{new}.md").exists()):
            raise RenumberError(f"'{new}' already exists and is not renumbered itself")
    mapping = dict(pairs)
    word = re.compile(r"(?<![\w-])" + NOT_FOREIGN + "(" + "|".join(re.escape(o) for o in
                                                                    sorted(olds, key=len, reverse=True)) + r")(?![\w])")
    changed = []
    staged = []
    for old, new in pairs:
        source = ids[old].path
        temp = source.with_name(f".renumber-{old}.md")
        source.rename(temp)
        staged.append((temp, source.with_name(f"{new}.md")))
    for temp, target in staged:
        temp.rename(target)
        changed.append(project.rel(target))
    for path in sorted(project.docs.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        updated = word.sub(lambda m: mapping[m.group(1)], text)
        if updated != text:
            path.write_text(updated, encoding="utf-8")
            rel = project.rel(path)
            if rel not in changed:
                changed.append(rel)
    elsewhere = []
    for dirpath, dirnames, filenames in os.walk(project.root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_OUTSIDE)
        for name in sorted(filenames):
            path = Path(dirpath) / name
            try:
                if word.search(path.read_text(encoding="utf-8")):
                    elsewhere.append(project.rel(path))
            except (UnicodeDecodeError, OSError):
                continue
    return changed, elsewhere
