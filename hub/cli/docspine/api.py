"""The checker as the access of spokes to the hub (ADR-0034): read the documentation and get
IDs, instead of parsing it or numbering by hand (REQ-0097, REQ-0098)."""

from __future__ import annotations

import json
import re
from typing import List, Optional

from . import check, criteria, model, repo, spokes
from .project import Artifact, Project
from .text import NOT_FOREIGN

_REQ_REF = re.compile(NOT_FOREIGN + r"\bREQ-\d{4}\b")


class ApiError(Exception):
    pass


def _artifact(project: Project, a: Artifact) -> dict:
    item = {"id": a.id, "kind": a.kind, "path": project.rel(a.path),
            "status": a.get("status"), "front_matter": a.fm}
    if a.kind == "story":
        # criterion_hash: the fingerprint a verdict of the acceptance carries (US-0045)
        item["criteria"] = [{"id": ac, "text": text, "requirements": _REQ_REF.findall(text),
                             "open": text.startswith("UNKNOWN"), "criterion_hash": criteria.fingerprint(text)}
                            for ac, text in check.acceptance_criteria(project, a)]
    return item


def query(project: Project, kind: str) -> str:
    """Every artifact of a kind as JSON: id, kind, path, status, front matter; for stories also
    their acceptance criteria."""
    if kind not in model.kinds():
        raise ApiError(f"no kind '{kind}'; kinds: {', '.join(model.kinds())}")
    items = [_artifact(project, a) for a in sorted(project.of_kind(kind), key=lambda a: (a.id or a.path.name))]
    return json.dumps(items, ensure_ascii=False, indent=2, default=str)


def _kind_of_prefix(project: Project, prefix: str) -> Optional[str]:
    sample = f"{prefix}-0001"
    for kind in model.id_kinds():
        extra = spokes.id_pattern(project.spokes, kind)
        if model.id_pattern(kind).match(sample) or (extra and extra.match(sample)):
            return kind
    return None


def next_id(project: Project, prefix: str) -> str:
    """The next ID of a prefix that is used neither in a working tree of the repository nor on a
    local branch (REQ-0098, REQ-0173)."""
    kind = _kind_of_prefix(project, prefix)
    if kind is None:
        raise ApiError(f"no numbered kind of artifact uses the prefix '{prefix}'")
    pattern = re.compile(rf"^{re.escape(prefix)}-(\d{{4}})\.md$")
    used = {int(m.group(1)) for a in project.of_kind(kind) if (m := pattern.match(a.path.name))}
    folder = f"docs/{model.folders()[kind]}"
    for name in repo.files_on_branches(project.root, folder) + repo.files_in_worktrees(project.root, folder):
        if m := pattern.match(name):
            used.add(int(m.group(1)))
    return f"{prefix}-{max(used, default=0) + 1:04d}"


def kinds() -> List[str]:
    return list(model.kinds())
