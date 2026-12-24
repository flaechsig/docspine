"""The checker as the access of spokes to the hub (ADR-0034): read the documentation and get
IDs, instead of parsing it or numbering by hand (REQ-0097, REQ-0098)."""

from __future__ import annotations

import json
import re
from typing import List, Optional

from . import assumptions, check, criteria, decide, model, render, repo, spokes
from .project import Artifact, Project, artifacts_at
from .text import NOT_FOREIGN

_REQ_REF = re.compile(NOT_FOREIGN + r"\bREQ-\d{4}\b")


class ApiError(Exception):
    pass


def _artifact(project: Project, a: Artifact, work: Optional[dict] = None, stories: Optional[dict] = None,
              overlaps: Optional[dict] = None, all_stories: Optional[List[Artifact]] = None,
              source: Optional[List[Artifact]] = None) -> dict:
    item = {"id": a.id, "kind": a.kind, "path": project.rel(a.path),
            "status": a.get("status"), "front_matter": a.fm}
    if a.kind == "epic" and all_stories is not None:
        # the status render shows for it, derived from its stories (US-0093 AC-1)
        item["status"] = render.epic_status([s for s in all_stories if s.get("epic") == a.id])
    if a.kind == "epic" and source is not None:
        # its valid requirements (hub US-0102 AC-7)
        item["requirements"] = [r.id for r in check.epic_requirements(source, a.id)]
    if a.kind == "requirement" and source is not None:
        # the epic it belongs to: its field, else that of its story (hub US-0102 AC-7)
        item["epic"] = check.requirement_epic(source, a)
    # other branches that change it too, as check names them (US-0069, US-0093 AC-2)
    item["overlaps"] = [{"branch": branch, "worktree": str(worktree) if worktree is not None else None}
                        for branch, worktree in (overlaps or {}).get(project.rel(a.path), [])]
    if a.kind == "story":
        # the stories it cannot be built without, with their status, on the same state (ADR-0053)
        prereqs = check.prerequisites(project, a, stories)
        item["depends_on"] = [{"id": ref, "status": status} for ref, status in prereqs]
        item["waiting"] = bool(check.waiting_on(prereqs))
        # criterion_hash: the fingerprint a verdict of the acceptance carries (US-0045)
        # superseded_by: the story that supersedes the criterion, which then needs no proof (US-0101)
        # acceptance_kind: gate, test or person, what validated needs of it (ADR-0056, US-0106)
        gone = check.superseded_criteria(project)
        kinds = check.acceptance_kinds(project, a)
        item["criteria"] = [{"id": ac, "text": text, "requirements": _REQ_REF.findall(text),
                             "open": text.startswith("UNKNOWN"), "criterion_hash": criteria.fingerprint(text),
                             "superseded_by": gone.get((a.id, ac)), "acceptance_kind": kinds.get(ac)}
                            for ac, text in check.acceptance_criteria(project, a)]
        # the state of the acceptance, what validated still needs (ADR-0056, US-0106 AC-8)
        state = check.acceptance_state(project, a)
        for c in item["criteria"]:
            c.update(state["criteria"].get(c["id"], {"gate": None, "acceptance": None, "accepted": None}))
        item["accepted_as_whole"] = state["accepted_as_whole"]
        item["validation_missing"] = state["validation_missing"]
        # what a build assumed, open or confirmed by the person (hub US-0089)
        item["assumptions"] = [{"criterion": x.criterion, "text": x.text, "confirmed": not x.open}
                               for x in assumptions.read(a.body)[0]]
        # it only lists requirements and can be retired into its epic (hub US-0103)
        item["inventory"] = decide.inventory(project, a)
        if work is not None:
            # where the story is worked on, apart from its status, and why (hub ADR-0050, ADR-0052,
            # US-0077, US-0080, US-0081)
            path = project.rel(a.path)
            story = _id_pattern(a.id) if a.id else None
            reqs = [_id_pattern(r) for c in item["criteria"] for r in c["requirements"]]
            item["work"] = []
            for branch, w in sorted(work.items()):
                by = _reasons(path, branch, w, story, reqs)
                if by:
                    item["work"].append({"branch": branch,
                                         "worktree": str(w.worktree) if w.worktree is not None else None,
                                         "remote": w.remote, "author": w.author, "date": w.date,
                                         "by": by})
    return item


def _id_pattern(artifact_id: str) -> re.Pattern:
    """An ID as its own word, with hyphen or underscore, in any case: US-0005 finds us_0005 but
    neither US-00051 nor XUS-0005 (hub ADR-0052, STANDARD 8.1)."""
    prefix, sep, number = artifact_id.rpartition("-")
    body = re.escape(prefix) + r"[-_]" + re.escape(number) if sep else re.escape(artifact_id)
    return re.compile(r"(?<![A-Za-z0-9])" + body + r"(?![0-9])", re.IGNORECASE)


def _reasons(path: str, branch: str, w, story: Optional[re.Pattern], reqs: List[re.Pattern]) -> List[str]:
    """Why a branch belongs to a story (US-0081 AC-4): "story", it changes the story's own text;
    "name", its name names the story; "code", a line it adds names the story or a requirement one
    of its criteria names (hub ADR-0052)."""
    by = []
    if path in w.paths:
        by.append("story")
    if story is not None and story.search(branch):
        by.append("name")
    patterns = ([story] if story is not None else []) + reqs
    if any(p.search(line) for line in w.added for p in patterns):
        by.append("code")
    return by


def query(project: Project, kind: str, at: Optional[str] = None) -> str:
    """Every artifact of a kind as JSON: id, kind, path, status, front matter; for stories also
    their acceptance criteria and the branches they are worked on. With `at`, a commit, branch or
    tag, the artifacts as committed there instead of the working tree (US-0076)."""
    if kind == "overlaps":  # US-0098: every file under docs/, artifact or not
        if at is not None:
            raise ApiError("overlaps concern the working tree; --at does not apply")
        by_path = {project.rel(a.path): a for a in project.artifacts}
        return json.dumps([{"path": path, "id": by_path[path].id if path in by_path else None,
                            "kind": by_path[path].kind if path in by_path else None,
                            "branch": branch, "worktree": str(worktree) if worktree is not None else None}
                           for path, branch, worktree in sorted(check.overlap_entries(project))],
                          ensure_ascii=False, indent=2)
    if kind not in model.kinds():
        raise ApiError(f"no kind '{kind}'; kinds: {', '.join(model.kinds())}, or overlaps")
    artifacts = project.of_kind(kind)
    if at is not None:
        if repo.commit_of(project.root, at) is None:
            raise ApiError(f"no commit, branch or tag '{at}' in the repository")
        artifacts = [a for a in artifacts_at(project, at) if a.kind == kind]
    work = None
    if kind == "story":
        main = repo.main_branch(project.root, project.profile)
        work = repo.work(project.root, main, check.own_text(project.language)) if main else {}
    stories = {a.id: a for a in artifacts if a.kind == "story" and a.id} if kind == "story" else None
    all_stories = None
    source = artifacts_at(project, at) if at is not None else project.artifacts
    if kind == "epic":
        all_stories = [a for a in source if a.kind == "story"]
    found: dict = {}
    if at is None:  # overlaps concern the working tree; a committed state has none
        for path, branch, worktree in check.overlap_entries(project):
            found.setdefault(path, []).append((branch, worktree))
    items = [_artifact(project, a, work, stories, found, all_stories, source)
             for a in sorted(artifacts, key=lambda a: (a.id or a.path.name))]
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
    from . import archive  # a file that lies unchanged in the archive does not count (US-0104 AC-2)
    branches = repo.branch_files(project.root, folder)
    contents = repo.blobs(project.root, [(b, f"{folder}/{n}") for b, n in branches]) if archive.root(project) else {}
    names = [n for b, n in branches if not archive.archived(project, f"{folder}/{n}", contents.get((b, f"{folder}/{n}")))]
    for path, _ in repo.worktrees(project.root):
        if (path / folder).is_dir():
            names += [f.name for f in (path / folder).iterdir() if f.is_file()
                      and not archive.archived(project, f"{folder}/{f.name}", f.read_text(encoding="utf-8"))]
    for name in names:
        if m := pattern.match(name):
            used.add(int(m.group(1)))
    return f"{prefix}-{max(used, default=0) + 1:04d}"


def kinds() -> List[str]:
    return list(model.kinds())
