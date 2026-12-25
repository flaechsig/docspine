"""Whether the current branch is ready to be merged into the main branch, and why not (hub US-0088,
METHOD 2.7). Reads only what lies in the repository: it fetches nothing."""

from __future__ import annotations

from typing import List

from . import check, project as project_module, repo
from .project import Project


def reasons(project: Project) -> List[str]:
    """Every reason the branch is not ready, each starting with its fixed key; empty when ready."""
    root = project.root
    out: List[str] = []
    main = repo.main_branch(root, project.profile)
    current = repo.current_branch(root)
    if main and current == main:
        out.append(f"main-branch: the current branch is the main branch {main}; work on a branch of its own")
    dirty = repo.uncommitted(root)
    if dirty:
        shown = ", ".join(dirty[:5]) + (f" and {len(dirty) - 5} more" if len(dirty) > 5 else "")
        out.append(f"uncommitted: {shown}")
    if main and current != main and not repo.contains(root, main):
        out.append(f"main-not-merged: the branch does not contain {main}; merge {main} into it")
    if not project_module.gate_result_files(project):  # verdicts of an acceptance are no test run
        out.append("no-results: no test results; run the tests")
    else:
        stale = project_module.stale_results(project)
        if stale:
            out.append(f"stale-results: {stale}")
    project.results_stale = bool(out and out[-1].startswith("stale-results"))
    findings = check.run(project)
    if findings:
        first = "; ".join(str(f) for f in findings[:3])
        out.append(f"check: {len(findings)} error(s): {first}")
    for story, a in check.open_assumptions(project):
        out.append(f"open-assumptions: {story.id} {a.criterion}: {a.text}")
    if main and current != main and check.accept_before_merge(project):
        out.extend(_not_accepted(project, main))
    return out


def _not_accepted(project: Project, main: str) -> List[str]:
    """One reason per story this branch brings to verified without its acceptance (US-0107): verified
    here, but not on the main branch. What was verified there before does not hold the branch up."""
    before = {a.id: a.get("status") for a in project_module.artifacts_at(project, main) if a.kind == "story"}
    out = []
    for story in project.of_kind("story"):
        if story.get("status") != "verified" or before.get(story.id) == "verified":
            continue
        missing, changed = check.acceptance_missing(project, story)
        what = (check.missing_text(missing, changed, "not accepted") if missing else
                f"set it to validated: decide validate {story.id}")
        out.append(f"not-accepted: {story.id}: {what}")
    return out
