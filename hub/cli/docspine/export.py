"""The documentation as one Markdown document, in the order of arc42 (hub US-0094).

For a tool that sets it, as a PDF or otherwise: every page starts with an anchor derived from its
path, links between pages point to these anchors, links and images to other files to their path in
the project folder. Generated regions keep their content without their comments; the front matter
of an artifact shows as a list of fields under its title. The setting itself is not spine's job.
"""

from __future__ import annotations

import os
import posixpath
import re
import unicodedata
from typing import Dict, List, Optional, Tuple

from . import __version__, frontmatter, model, repo
from .project import Project
from .render import CHAPTERS, GENERATED_HEADER
from .text import TEXTS

GONE = ("superseded", "retired", "rejected", "closed")
MARKER = re.compile(r"^\s*(<!-- generated:[^>]*-->|<!-- /generated -->)\s*$")
LINK = re.compile(r"(!?)\[([^\]\n]*)\]\(([^)\s]+)((?:\s+\"[^\"]*\")?)\)")
FENCE = re.compile(r"^\s*(```|~~~)")


class ExportError(Exception):
    pass


def anchor(rel: str) -> str:
    """The anchor of a page, from its path alone: docs/01-goals/stories/US-0001.md ->
    page-01-goals-stories-us-0001."""
    stem = rel[len("docs/"):] if rel.startswith("docs/") else rel
    stem = stem[:-3] if stem.endswith(".md") else stem
    return "page-" + re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")


def _symbols() -> List[str]:
    """The symbols in front of a status word in every language (⚪ open, ✅ verified, …)."""
    found = set()
    for texts in TEXTS.values():
        for value in texts.values():
            m = re.match(r"^(\S+) \w", value)
            if m and all(unicodedata.category(c) in ("So", "Mn", "Cf") for c in m.group(1)):
                found.add(m.group(1))
    return sorted(found, key=len, reverse=True)


def _files(project: Project, at: Optional[str]) -> Tuple[Dict[str, str], set]:
    """(Markdown files under docs/ by path relative to the project root, every file there)."""
    if at is None:
        docs = project.docs
        every = {(project.rel(p)) for p in docs.rglob("*") if p.is_file()}
        texts = {rel: (project.root / rel).read_text(encoding="utf-8") for rel in every if rel.endswith(".md")}
        return texts, every
    if repo.commit_of(project.root, at) is None:
        raise ExportError(f"no commit, branch or tag '{at}' in the repository")
    prefix = (repo._git(project.root, "rev-parse", "--show-prefix") or "").strip()
    listed = repo._git(project.root, "ls-tree", "--full-tree", "-r", "--name-only", f"{at}:{prefix}docs") or ""
    every = {f"docs/{line.strip()}" for line in listed.splitlines() if line.strip()}
    if not every:
        raise ExportError(f"'{at}' has no docs/ of this project")
    texts = repo.files_on(project.root, at, [rel for rel in every if rel.endswith(".md")])
    return texts, every


def _order(texts: Dict[str, str]) -> List[Tuple[str, List[str]]]:
    """(chapter, pages in order) for every chapter with content."""
    folders = [f"docs/{f}" for f in model.folders().values()]

    def walk(folder: str) -> List[str]:
        inside = sorted(rel for rel in texts if posixpath.dirname(rel) == folder)
        pages = [r for r in inside if r.endswith("/README.md")] + [r for r in inside if not r.endswith("/README.md")]
        subs = sorted({rel[len(folder) + 1:].split("/", 1)[0] for rel in texts
                       if rel.startswith(folder + "/") and "/" in rel[len(folder) + 1:]})
        subs.sort(key=lambda s: (folders.index(f"{folder}/{s}") if f"{folder}/{s}" in folders else len(folders), s))
        for sub in subs:
            pages += walk(f"{folder}/{sub}")
        return pages

    result = []
    for chapter in CHAPTERS:
        pages = [f"docs/{chapter}.md"] if f"docs/{chapter}.md" in texts else walk(f"docs/{chapter}")
        if pages:
            result.append((chapter, pages))
    return result


def _field(value) -> str:
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return " ".join(str(value).split())


def _page(rel: str, text: str, keep: Dict[str, str], every: set, symbols: List[str]) -> str:
    fm, body = frontmatter.parse(text)
    lines = [l for l in body.split("\n") if not MARKER.match(l) and l.strip() != GENERATED_HEADER]
    heading = next((i for i, l in enumerate(lines) if re.match(r"^#{1,6} ", l)), None)
    if heading is not None:  # the first heading of any level is the title of the page
        lines[heading] = "# " + lines[heading].lstrip("#").lstrip()
    else:
        if fm and fm.get("id"):
            title = f"{fm['id']} — {fm['title']}" if fm.get("title") else str(fm["id"])
        else:
            title = (fm or {}).get("title") or posixpath.basename(rel)[:-3]
        lines[:0] = [f"# {title}", ""]
        heading = 0
    if fm and fm.get("id"):
        fields = [f"- **{key}:** {_field(value)}" for key, value in fm.items()
                  if key not in ("id", "title") and value not in (None, "", [])]
        if fields:
            lines[heading + 1:heading + 1] = [""] + fields
    out, fenced = [], False
    base = posixpath.dirname(rel)
    for line in lines:
        if FENCE.match(line):
            fenced = not fenced
            out.append(line)
            continue
        if fenced:
            out.append(line)
            continue
        if re.match(r"^#{1,5} ", line):
            line = "#" + line
        out.append(_outside_code(line, lambda part: _plain(part, base, keep, every, symbols)))
    return f'<a id="{anchor(rel)}"></a>\n\n' + "\n".join(out).strip("\n") + "\n"


CODE = re.compile(r"(`+)(?:.+?)\1")


def _outside_code(line: str, change) -> str:
    """The line with `change` applied to what is not inline code."""
    out, pos = [], 0
    for m in CODE.finditer(line):
        out += [change(line[pos:m.start()]), m.group(0)]
        pos = m.end()
    return "".join(out + [change(line[pos:])])


def _plain(text: str, base: str, keep: Dict[str, str], every: set, symbols: List[str]) -> str:
    text = LINK.sub(lambda m: _link(m, base, keep, every), text)
    for symbol in symbols:
        text = text.replace(symbol + " ", "")
    return text


def _link(m: re.Match, base: str, keep: Dict[str, str], every: set) -> str:
    image, label, target, title = m.group(1), m.group(2), m.group(3), m.group(4)
    if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("#"):
        return m.group(0)
    path = target.split("#", 1)[0]
    resolved = posixpath.normpath(posixpath.join(base, path)) if path else base
    if not image and resolved + "/README.md" in keep:  # a folder: its README
        resolved += "/README.md"
    if not image and resolved in keep:
        return f"[{label}](#{keep[resolved]})"
    if not image and resolved.endswith(".md") and resolved.startswith("docs/"):
        return label  # a page that is not in the document
    return f"{image}[{label}]({resolved}{title})"


def document(project: Project, current: bool = False, at: Optional[str] = None) -> str:
    texts, every = _files(project, at)
    texts.pop("docs/README.md", None)  # how to work with spine, not the project's documentation
    if current:
        for rel in list(texts):
            try:
                fm, _ = frontmatter.parse(texts[rel])
            except frontmatter.FrontMatterError:
                continue
            if fm and fm.get("id") and str(fm.get("status")) in GONE:
                del texts[rel]
    order = _order(texts)
    keep = {rel: anchor(rel) for _, pages in order for rel in pages}
    t = TEXTS.get(project.language, TEXTS["en"])
    symbols = _symbols()
    parts = [f"<!-- spine export · spine {__version__} · {at or 'working tree'}"
             f"{' · current only' if current else ''} -->"]
    for chapter, pages in order:
        number = chapter[:2]
        parts.append(f'<a id="chapter-{number}"></a>\n\n# {int(number)} {t["chapter." + number]}\n')
        for rel in pages:
            parts.append(_page(rel, texts[rel], keep, every, symbols))
    return "\n".join(parts)
