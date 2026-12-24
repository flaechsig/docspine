"""`archive <folder> --by ADR-NNNN`: set up the specification anew (hub US-0104, ADR-0055).

Epics, stories and requirements move unchanged into a neighbour spine project under `<folder>`,
which the profile names as the neighbour `alt`. References to them in the rest of `docs/` become
`alt:<ID>`, links to their files point into the archive. Afterwards numbering starts again at
0001: `next-id` and the check of status transitions treat a file whose earlier content lies
unchanged in the archive as archived, not as changed. The person decides this in an accepted ADR
of the project; without it, archive refuses. Nothing is committed: the tool commits.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import frontmatter, model, neighbours
from .project import CONFIG, SKIP_DIRS, Project
from .text import NOT_FOREIGN

NAME = "alt"                      # the neighbour that holds the archive
KINDS = ("epic", "story", "requirement")
_LINK = re.compile(r"\]\(([^)\s#]+\.md)(#[^)\s]*)?\)")


class ArchiveError(Exception):
    pass


def root(project: Project) -> Optional[Path]:
    """The folder of the archive, if the profile names the neighbour `alt`."""
    path = neighbours.declared(project).get(NAME)
    return (project.root / path) if path else None


def archived(project: Project, rel: str, text: Optional[str]) -> bool:
    """True if `text`, the content of `rel` (relative to the project) on some commit or branch,
    lies unchanged at the same place in the archive: the file was archived (US-0104 AC-2)."""
    base = root(project)
    if base is None or text is None:
        return False
    copy = base / rel
    try:
        return copy.is_file() and copy.read_text(encoding="utf-8") == text
    except (OSError, UnicodeDecodeError):
        return False


def _profile_with_neighbour(text: str, folder: str) -> str:
    fm, body = frontmatter.split(text)
    lines = fm.rstrip("\n").split("\n")
    at = next((i for i, l in enumerate(lines) if re.match(r"^neighbours\s*:", l)), None)
    if at is None:
        lines += ["neighbours:", f"  {NAME}: {folder}"]
    elif lines[at].split(":", 1)[1].strip() in ("", "{}"):
        lines[at] = "neighbours:"
        lines.insert(at + 1, f"  {NAME}: {folder}")
    else:
        raise ArchiveError("field 'neighbours' is written inline; write it as a block first")
    return "---\n" + "\n".join(lines) + "\n---\n" + body


def _relink(text: str, path: Path, moved: Dict[Path, Path]) -> str:
    def repl(m: re.Match) -> str:
        target = (path.parent / m.group(1)).resolve()
        if target not in moved:
            return m.group(0)
        rel = Path(os.path.relpath(moved[target], path.parent)).as_posix()
        return f"]({rel}{m.group(2) or ''})"
    return _LINK.sub(repl, text)


def run(project: Project, folder: str, by: Optional[str], dry_run: bool = False) -> Tuple[List[str], List[str], str]:
    """(files written, files outside docs/ that still name an archived ID, commit message)."""
    if not by:
        raise ArchiveError("archive needs the decision of the person: --by ADR-NNNN, an accepted ADR of "
                           "this project that decides to set up the specification anew (hub ADR-0055)")
    adr = project.by_id("adr").get(by)
    if adr is None:
        raise ArchiveError(f"no ADR {by} in this project")
    if adr.get("status") != "accepted":
        raise ArchiveError(f"{by} is {adr.get('status')}, not accepted: the person decides first")
    if NAME in neighbours.declared(project):
        raise ArchiveError(f"the profile names the neighbour '{NAME}' already; a project is archived once")
    base = (project.root / folder).resolve()
    if base.exists() and any(base.iterdir()):
        raise ArchiveError(f"{folder} exists and is not empty")
    items = [a for a in project.artifacts if a.kind in KINDS]
    if not items:
        raise ArchiveError("no epics, stories or requirements to archive")

    moved = {a.path.resolve(): base / project.rel(a.path) for a in items}
    ids = sorted({a.id for a in items if a.id}, key=len, reverse=True)
    word = re.compile(r"(?<![\w/.-])" + NOT_FOREIGN + "(" + "|".join(re.escape(i) for i in ids) + r")(?![\w-])")
    writes: Dict[Path, str] = {}
    for path in sorted(project.docs.rglob("*.md")):
        if path.resolve() in moved:
            continue
        text = path.read_text(encoding="utf-8")
        new = word.sub(lambda m: f"{NAME}:{m.group(1)}", _relink(text, path.resolve(), moved))
        if new != text:
            writes[path] = new
    profile = project.root / CONFIG / "PROFILE.md"
    writes[profile] = _profile_with_neighbour(writes.get(profile) or profile.read_text(encoding="utf-8"),
                                              os.path.relpath(base, project.root))
    own = project.profile
    archive_profile = ("---\n" + "".join(f"{k}: {own[k]}\n" for k in ("language", "statement_language") if own.get(k))
                       + f"model: \"{own.get('model') or model.version()}\"\n---\n\n"
                       + f"Archive of the specification, set aside on the decision {by} (hub ADR-0055).\n")

    elsewhere = []
    skip = SKIP_DIRS | {"target", "build", "dist", ".spine", ".docspine", "docs", base.name}
    for dirpath, dirnames, filenames in os.walk(project.root):
        dirnames[:] = sorted(d for d in dirnames if d not in skip)
        for name in sorted(filenames):
            path = Path(dirpath) / name
            try:
                if word.search(path.read_text(encoding="utf-8")):
                    elsewhere.append(project.rel(path))
            except (UnicodeDecodeError, OSError):
                continue

    written = sorted([project.rel(p) for p in writes] + [project.rel(a.path) for a in items]
                     + [os.path.relpath(t, project.root) for t in moved.values()]
                     + [f"{os.path.relpath(base, project.root)}/{CONFIG}/PROFILE.md"])
    message = f"spec: Spezifikation nach {os.path.relpath(base, project.root)} archiviert, neu ab 0001 ({by})" \
        if project.language == "de" else \
        f"spec: specification archived into {os.path.relpath(base, project.root)}, anew from 0001 ({by})"
    if dry_run:
        return written, elsewhere, message
    for source, target in moved.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        source.rename(target)
    (base / CONFIG).mkdir(parents=True, exist_ok=True)
    (base / CONFIG / "PROFILE.md").write_text(archive_profile, encoding="utf-8")
    for path, text in writes.items():
        path.write_text(text, encoding="utf-8")
    return written, elsewhere, message
