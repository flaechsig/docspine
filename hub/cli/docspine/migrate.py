"""Migration of a project to the model version of the checker (ADR-0037, REQ-0100, REQ-0110 to
REQ-0114).

Each model version brings the steps that lead to it. `migrate` runs the steps of every version
after the one recorded in the profile, in order, and records the checker's version. It only does
what is mechanically unambiguous; what needs judgement stays with the skill `spine-update`.
"""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from . import criteria, frontmatter, model, repo
from .project import CONFIG, LEGACY_CONFIG


class MigrateError(Exception):
    pass


@dataclass
class Change:
    """One change of the migration: what it does, in words, and how."""
    text: str
    apply: Callable[[], None]


def parse_version(text: Optional[str]) -> Tuple[int, ...]:
    """'1.0' → (1, 0); no version recorded means the model before 1.0."""
    if not text:
        return (0,)
    return tuple(int(part) for part in str(text).split("."))


def profile_path(root: Path, legacy: bool = False) -> Optional[Path]:
    """The profile; with legacy=True also in the folder of docspine (only to list a migration)."""
    places = [root / CONFIG / "PROFILE.md", root / "docs" / "PROFILE.md"]
    if legacy:
        places.insert(1, root / LEGACY_CONFIG / "PROFILE.md")
    for path in places:
        if path.is_file():
            return path
    return None


def recorded(root: Path) -> Optional[str]:
    """The model version recorded in the profile, or None."""
    path = profile_path(root, legacy=True)
    if path is None:
        return None
    data, _ = frontmatter.parse(path.read_text(encoding="utf-8"))
    value = (data or {}).get("model")
    return str(value) if value else None


# --- editing front matter line by line, so that everything else stays as it is -------------

def _block(lines: List[str], key: str) -> Optional[Tuple[int, int]]:
    """Start and end (exclusive) of a top-level key with its continuation lines."""
    for i, line in enumerate(lines):
        if re.match(rf"^{re.escape(key)}\s*:", line):
            end = i + 1
            while end < len(lines) and (lines[end].startswith((" ", "\t", "-")) and lines[end].strip()):
                end += 1
            return i, end
    return None


def _edit(path: Path, change: Callable[[List[str]], List[str]]) -> None:
    text = path.read_text(encoding="utf-8")
    raw, body = frontmatter.split(text)
    lines = (raw or "").splitlines()
    lines = change(lines)
    path.write_text("---\n" + "\n".join(lines) + "\n---\n" + body, encoding="utf-8")


def _remove_key(lines: List[str], key: str) -> List[str]:
    span = _block(lines, key)
    return lines if span is None else lines[:span[0]] + lines[span[1]:]


def _set_key(lines: List[str], key: str, value: str) -> List[str]:
    span = _block(lines, key)
    line = f"{key}: {value}"
    if span is None:
        return lines + [line]
    return lines[:span[0]] + [line] + lines[span[1]:]


def _ids(value) -> List[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [str(v) for v in value]
    return re.findall(r"[A-Z]+-\d{4}", str(value))


# --- steps to model 1.0 ---------------------------------------------------------------------

# skill folders of docspine up to 0.19 (prefix spine-, CHANGELOG 0.20); only these, never spine-*
OLD_SKILLS = ("spine-init", "spine-adopt", "spine-update", "spine-require", "spine-impact", "spine-decide",
              "spine-build", "spine-prove", "spine-gate")
OLD_FILES = ("docs/STANDARD.md", "docs/STATUS.md")
ACCEPTANCE = {"Acceptance": "Acceptance criteria", "Akzeptanz": "Akzeptanzkriterien"}
_AC = re.compile(r"^AC-\d+:")
_ITEM = re.compile(r"^- (.*)$")


def _delivered(root: Path) -> set:
    manifest = root / CONFIG / "MANIFEST"
    if not manifest.is_file():
        return set()
    return {line.strip() for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()}


def _leftovers(root: Path) -> List[Change]:
    """REQ-0112: files and skill folders of older versions, the profile in its old place."""
    changes = []
    delivered = _delivered(root)
    for name in OLD_SKILLS:
        folder = root / ".agents" / "skills" / name
        if folder.is_dir() and not any(p.startswith(f".agents/skills/{name}/") for p in delivered):
            changes.append(Change(f"delete {folder.relative_to(root).as_posix()}/ (skill of docspine up to 0.19)",
                                  lambda f=folder: shutil.rmtree(f)))
    for rel in OLD_FILES:
        path = root / rel
        if path.is_file():
            changes.append(Change(f"delete {rel} (from an older version)", lambda p=path: p.unlink()))
    old, new = root / "docs" / "PROFILE.md", root / CONFIG / "PROFILE.md"
    if old.is_file() and not new.is_file():
        def move(old=old, new=new):
            new.parent.mkdir(parents=True, exist_ok=True)
            old.rename(new)
        changes.append(Change(f"move docs/PROFILE.md to {CONFIG}/PROFILE.md", move))
    profile = profile_path(root, legacy=True)
    if profile is not None:
        data, _ = frontmatter.parse(profile.read_text(encoding="utf-8"))
        if data and "docspine" in data:
            # the profile may move first; edit it where it ends up
            changes.append(Change("remove the field docspine from the profile",
                                  lambda: _edit(profile_path(root), lambda ls: _remove_key(ls, "docspine"))))
    return changes


def _decisions(root: Path) -> List[Change]:
    """REQ-0113: requires at an ADR becomes decisions at each requirement it lists."""
    reqs = root / "docs" / "01-goals" / "requirements"
    added: dict = {}
    removed = []
    for adr in sorted((root / "docs" / "09-decisions").glob("ADR-*.md")):
        data, _ = frontmatter.parse(adr.read_text(encoding="utf-8"))
        if not data or "requires" not in data:
            continue
        adr_id = str(data.get("id") or adr.stem)
        for rid in _ids(data.get("requires")):
            added.setdefault(rid, []).append(adr_id)
        removed.append((adr_id, adr))
    changes = []
    for rid, adrs in added.items():
        path = reqs / f"{rid}.md"
        if not path.is_file():
            continue
        req, _ = frontmatter.parse(path.read_text(encoding="utf-8"))
        current = _ids((req or {}).get("decisions"))
        new = [a for a in adrs if a not in current]
        if not new:
            continue
        value = "[" + ", ".join(current + new) + "]"
        changes.append(Change(f"add {', '.join(new)} to decisions of {rid}",
                              lambda p=path, v=value: _edit(p, lambda ls: _set_key(ls, "decisions", v))))
    for adr_id, adr in removed:
        changes.append(Change(f"remove requires from {adr_id}",
                              lambda p=adr: _edit(p, lambda ls: _remove_key(ls, "requires"))))
    return changes


def _numbered(body: str) -> Optional[str]:
    """The body with the old acceptance section renamed and its items numbered, or None."""
    lines = body.split("\n")
    out, inside, fence, number, changed = [], False, False, 0, False
    for line in lines:
        heading = re.match(r"^## (.+?)\s*$", line)
        if line.startswith("```"):
            fence = not fence
        elif heading and not fence:
            inside = heading.group(1) in ACCEPTANCE
            if inside:
                line = f"## {ACCEPTANCE[heading.group(1)]}"
                changed = True
        elif inside and not fence:
            item = _ITEM.match(line)
            if item:
                number += 1
                if not _AC.match(item.group(1)):
                    line = f"- AC-{number}: {item.group(1)}"
        out.append(line)
    return "\n".join(out) if changed else None


def _criteria(root: Path) -> List[Change]:
    """REQ-0114: the section Acceptance / Akzeptanz becomes the acceptance criteria with IDs."""
    changes = []
    for story in sorted((root / "docs" / "01-goals" / "stories").glob("US-*.md")):
        text = story.read_text(encoding="utf-8")
        raw, body = frontmatter.split(text)
        new = _numbered(body)
        if new is None:
            continue
        head = "" if raw is None else "---\n" + raw + "---\n"
        changes.append(Change(f"rename the acceptance section of {story.stem} and number its criteria",
                              lambda p=story, t=head + new: p.write_text(t, encoding="utf-8")))
    return changes


def _language(root: Path) -> str:
    path = profile_path(root, legacy=True)
    data, _ = frontmatter.parse(path.read_text(encoding="utf-8")) if path else (None, None)
    return str((data or {}).get("language") or "en")


def _as_table(body: str, language: str, with_acceptance: bool) -> Optional[str]:
    """The body with the list of acceptance criteria turned into the table, or None."""
    lines = body.split("\n")
    span = criteria.find_section_list(lines, language)
    if span is None:
        return None
    start, end = span
    items: List[tuple] = []
    for line in lines[start:end + 1]:
        if not line.strip():
            continue
        if line[:1].isspace() and items:
            items[-1] = (items[-1][0], items[-1][1] + " " + line.strip())
            continue
        text = re.sub(r"^(?:[-*+]|\d+\.)[ \t]+", "", line).strip()
        m = re.match(r"^(AC-\d+):[ \t]*", text)
        items.append((m.group(1), text[m.end():].strip()) if m else (None, text))
    table = criteria.table_from_list(items, language, with_acceptance)
    return "\n".join(lines[:start] + table + lines[end + 1:])


def _criteria_table(root: Path) -> List[Change]:
    """REQ-0148: the list of acceptance criteria becomes the table."""
    language = _language(root)
    with_acceptance = (root / CONFIG / "acceptance").is_dir()
    changes = []
    for story in sorted((root / "docs" / "01-goals" / "stories").glob("US-*.md")):
        text = story.read_text(encoding="utf-8")
        raw, body = frontmatter.split(text)
        numbered = _numbered(body)  # a story still in the old form is first numbered
        new = _as_table(numbered if numbered is not None else body, language, with_acceptance)
        if new is None:
            continue
        head = "" if raw is None else "---\n" + raw + "---\n"
        what = (f"rename the acceptance section of {story.stem}, number its criteria and turn them into a table"
                if numbered is not None else f"turn the acceptance criteria of {story.stem} into a table")
        changes.append(Change(what,
                              lambda p=story, t=head + new: p.write_text(t, encoding="utf-8")))
    return changes


def _statement_language(root: Path) -> List[Change]:
    """hub US-0105 AC-4: without `statement_language` the statements are in the project language
    now; a project whose language is not English keeps its statements valid with an explicit
    `statement_language: en`."""
    path = profile_path(root)
    if path is None:
        return []
    data, _ = frontmatter.parse(path.read_text(encoding="utf-8"))
    data = data or {}
    if data.get("statement_language") or str(data.get("language") or "en") == "en":
        return []
    return [Change("record statement_language: en in the profile: requirement statements stay in English, "
                   "as before; without it they would now be expected in the project language",
                   lambda: _edit(path, lambda ls: _insert_after(ls, "language", "statement_language: en")))]


def _insert_after(lines: List[str], key: str, line: str) -> List[str]:
    span = _block(lines, key)
    return lines + [line] if span is None else lines[:span[1]] + [line] + lines[span[1]:]


def _to_1_0(root: Path) -> List[Change]:
    # the table includes the numbering of the old section; both write the whole story, so a story
    # that becomes a table is not numbered on its own
    tables = _criteria_table(root)
    as_table = {s for c in tables for s in re.findall(r"US-\d{4}", c.text)}
    numbered = [c for c in _criteria(root) if not set(re.findall(r"US-\d{4}", c.text)) & as_table]
    return _leftovers(root) + _decisions(root) + numbered + tables + _statement_language(root)


# the steps of each model version, oldest first (REQ-0100)
STEPS: List[Tuple[str, Callable[[Path], List[Change]]]] = [
    ("1.0", _to_1_0),
]


# --- the command ----------------------------------------------------------------------------

def plan(root: Path, dry_run: bool = False) -> List[Change]:
    """Every change from the recorded model version to the checker's, in order. A dry run also
    lists it for a project still in the folder of docspine, so that spine-update can show it
    before the move (REQ-0111, REQ-0122)."""
    if profile_path(root, legacy=dry_run) is None:
        if (root / LEGACY_CONFIG / "PROFILE.md").is_file():
            raise MigrateError(f"the project still has the layout of docspine ({LEGACY_CONFIG}/); "
                               f"spine-update moves it to {CONFIG}/ first")
        raise MigrateError(f"no {CONFIG}/PROFILE.md below {root}; run spine-init or spine-adopt first")
    have, target = parse_version(recorded(root)), parse_version(model.version())
    if have > target:
        raise MigrateError(f"the project has model {recorded(root)}, newer than this checker's "
                           f"model {model.version()}; install a newer spine")
    changes: List[Change] = []
    for version, step in STEPS:
        # the steps of the checker's own version run again: a version can gain steps until it is
        # published, and each step finds by itself whether there is anything left to do
        if have < parse_version(version) <= target or parse_version(version) == have == target:
            changes += step(root)
    if have < target:
        changes.append(Change(f"record model {model.version()} in the profile",
                              lambda: _edit(profile_path(root),
                                            lambda ls: _set_key(ls, "model", f'"{model.version()}"'))))
    return changes


def run(root: Path, dry_run: bool = False) -> List[str]:
    """Apply the migration (REQ-0110) or only list it (REQ-0111). Returns the changes in words."""
    if not dry_run:
        if not repo.is_repository(root):
            raise MigrateError("not inside a Git repository; migrate needs Git to keep the changes apart")
        dirty = repo.uncommitted(root)
        if dirty:
            raise MigrateError("the working tree has uncommitted changes; commit or stash them first, "
                               "so that the migration stays a change of its own:\n  " + "\n  ".join(dirty[:10]))
    changes = plan(root, dry_run)
    if not dry_run:
        for change in changes:
            change.apply()
    return [c.text for c in changes]
