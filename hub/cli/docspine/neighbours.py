"""References into neighbouring spine projects (ADR-0046, US-0053).

The profile field `neighbours` names the other spine projects a project may refer to, each with
a path relative to the project: `neighbours: {hub: ../hub}`. A reference `<neighbour>:<ID>`, such
as `acceptance:US-0012`, names an artifact there. The checker resolves it in the neighbour,
loaded without its test results, and the generated regions link to the neighbour's file.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional, Tuple

from . import model
from .project import CONFIG, Artifact, Project, ProjectError, load


NAME = r"[a-z][a-z0-9_-]*"
_NAME = re.compile(rf"^{NAME}$")
_FORM = re.compile(rf"^({NAME}):(\S+)$")
FIELDS = ("epic", "requirements", "decisions", "supersedes", "superseded_by", "depends_on", "story", "stories")


def split(ref: str) -> Optional[Tuple[str, str]]:
    """(neighbour, ID) for a reference of the form <neighbour>:<ID>, else None."""
    m = _FORM.match(str(ref))
    return (m.group(1), m.group(2)) if m else None


def declared(project: Project) -> dict:
    """Name -> path of the neighbours the profile names; {} if the field is missing or invalid."""
    value = project.profile.get("neighbours")
    if not isinstance(value, dict):
        return {}
    return {str(k): v for k, v in value.items() if isinstance(v, str)}


def invalid(project: Project) -> List[str]:
    """What is wrong with the profile field neighbours (error 1); [] if it is missing or valid."""
    value = project.profile.get("neighbours")
    if value is None:
        return []
    if not isinstance(value, dict):
        return ["field 'neighbours' must map the name of a neighbour to its path relative to the project"]
    out = []
    for name, path in value.items():
        if not isinstance(name, str) or not _NAME.match(name):
            out.append(f"field 'neighbours' names '{name}'; a name is lower case: letters, digits, '-' and '_'")
        elif not isinstance(path, str) or not path.strip():
            out.append(f"field 'neighbours' gives no path for '{name}'")
        elif not _is_project(project.root / path):
            out.append(f"neighbour '{name}' ({path}) holds no spine project: {CONFIG}/PROFILE.md is missing")
    return out


def _is_project(root: Path) -> bool:
    return (root / CONFIG / "PROFILE.md").is_file()


def neighbour(project: Project, name: str) -> Optional[Project]:
    """The neighbour, loaded once and without its test results; None if it cannot be loaded."""
    cache = project.neighbour_cache
    if name not in cache:
        path = declared(project).get(name)
        root = (project.root / path).resolve() if path else None
        try:
            cache[name] = load(root, with_tests=False) if root is not None and _is_project(root) else None
        except ProjectError:
            cache[name] = None
    return cache[name]


def resolve(project: Project, ref: str, kind: Optional[str] = None) -> Tuple[Optional[Artifact], Optional[str]]:
    """(artifact, None) for a reference <neighbour>:<ID> that resolves, else (None, why not);
    `kind` limits the artifacts it may name. Not for local references."""
    name, ident = split(ref)
    paths = declared(project)
    if name not in paths:
        return None, (f"'{ref}', but the profile names no neighbour '{name}' under 'neighbours'"
                      if project.profile.get("neighbours") else
                      f"'{ref}', but the profile names no neighbours; add '{name}' under 'neighbours'")
    other = neighbour(project, name)
    if other is None:
        return None, f"'{ref}', but neighbour '{name}' ({paths[name]}) holds no spine project"
    target = other.by_id(kind).get(ident)
    if target is None:
        what = f"{_KIND_WORDS.get(kind, kind)} " if kind else ""
        return None, f"{what}'{ref}', which does not exist in neighbour '{name}' ({paths[name]})"
    return target, None


_KIND_WORDS = {"adr": "decision"}


def lookup(project: Project, ref: str, kind: Optional[str] = None) -> Optional[Artifact]:
    """The artifact a reference names, here or in a neighbour; None if it names none."""
    if split(ref):
        return resolve(project, ref, kind)[0]
    return project.by_id(kind).get(ref)


def text_pattern(project: Project) -> "re.Pattern[str]":
    """A reference <neighbour>:<ID> in text, with an ID after a scheme of the model or a prefix a
    spoke of the project adds; not inside a word, a path or a URL."""
    ids = [model.kinds()[k]["id"] for k in model.id_kinds()]
    ids += [re.escape(p) + r"-\d{4}" for s in project.spokes for ps in s.prefixes.values() for p in ps]
    return re.compile(rf"(?<![\w/.:-])({NAME}):((?:{'|'.join(ids)}))(?![\w-])")
