"""The checker as the access of spokes to the hub (ADR-0034): read the documentation and get
IDs, instead of parsing it or numbering by hand (REQ-0097, REQ-0098)."""

from __future__ import annotations

import json
import re
from typing import List, Optional

from . import check, criteria, model, repo, spokes
from .project import Artifact, Project, artifacts_at
from .text import NOT_FOREIGN

_REQ_REF = re.compile(NOT_FOREIGN + r"\bREQ-\d{4}\b")


class ApiError(Exception):
    pass


def _artifact(project: Project, a: Artifact, work: Optional[dict] = None) -> dict:
    item = {"id": a.id, "kind": a.kind, "path": project.rel(a.path),
            "status": a.get("status"), "front_matter": a.fm}
    if a.kind == "story":
        # criterion_hash: the fingerprint a verdict of the acceptance carries (US-0045)
        item["criteria"] = [{"id": ac, "text": text, "requirements": _REQ_REF.findall(text),
                             "open": text.startswith("UNKNOWN"), "criterion_hash": criteria.fingerprint(text)}
                            for ac, text in check.acceptance_criteria(project, a)]
        if work is not None:
            # where the story is worked on, apart from its status (hub ADR-0050, US-0077, US-0080)
            path = project.rel(a.path)
            story = _id_pattern(a.id) if a.id else None
            reqs = [_id_pattern(r) for c in item["criteria"] for r in c["requirements"]]
            item["work"] = [{"branch": branch, "worktree": str(w.worktree) if w.worktree is not None else None}
                            for branch, w in sorted(work.items())
                            if path in w.paths or _belongs(branch, w.added, story, reqs)]
    return item


def _id_pattern(artifact_id: str) -> re.Pattern:
    """An ID as its own word, with hyphen or underscore, in any case: US-0005 finds us_0005 but
    neither US-00051 nor XUS-0005 (hub ADR-0052, STANDARD 8.1)."""
    prefix, sep, number = artifact_id.rpartition("-")
    body = re.escape(prefix) + r"[-_]" + re.escape(number) if sep else re.escape(artifact_id)
    return re.compile(r"(?<![A-Za-z0-9])" + body + r"(?![0-9])", re.IGNORECASE)


def _belongs(branch: str, added: List[str], story: Optional[re.Pattern], reqs: List[re.Pattern]) -> bool:
    """Whether a branch belongs to a story by its name or by a line it adds that names the story
    or a requirement one of its criteria names (hub ADR-0052)."""
    if story is not None and story.search(branch):
        return True
    patterns = ([story] if story is not None else []) + reqs
    return any(p.search(line) for line in added for p in patterns)


def query(project: Project, kind: str, at: Optional[str] = None) -> str:
    """Every artifact of a kind as JSON: id, kind, path, status, front matter; for stories also
    their acceptance criteria and the branches they are worked on. With `at`, a commit, branch or
    tag, the artifacts as committed there instead of the working tree (US-0076)."""
    if kind not in model.kinds():
        raise ApiError(f"no kind '{kind}'; kinds: {', '.join(model.kinds())}")
    artifacts = project.of_kind(kind)
    if at is not None:
        if repo.commit_of(project.root, at) is None:
            raise ApiError(f"no commit, branch or tag '{at}' in the repository")
        artifacts = [a for a in artifacts_at(project, at) if a.kind == kind]
    work = None
    if kind == "story":
        main = repo.main_branch(project.root, project.profile)
        work = repo.work(project.root, main) if main else {}
    items = [_artifact(project, a, work) for a in sorted(artifacts, key=lambda a: (a.id or a.path.name))]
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
