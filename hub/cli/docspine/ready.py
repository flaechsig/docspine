"""Whether the current branch is ready to be merged into the main branch, and why not (hub US-0088,
METHOD 2.7). Reads only what lies in the repository: it fetches nothing."""

from __future__ import annotations

import copy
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
        project.results_stale = bool(stale)
        if not stale and check.full_build_before_merge(project):
            stale = project_module.any_outdated(project)  # partial runs are usual there (US-0108 AC-7)
        if stale:
            out.append(f"stale-results: {stale}")
    findings = check.run(project)
    if findings:
        first = "; ".join(str(f) for f in findings[:3])
        out.append(f"check: {len(findings)} error(s): {first}")
        if check.full_build_before_merge(project):  # after a partial run: whose proof is missing (US-0108 AC-6)
            paths = {f.path for f in findings if f.code == 34}
            unproven = [s.id for s in project.of_kind("story") if project.rel(s.path) in paths]
            if unproven:
                out[-1] += f"; not proven in the gate: {', '.join(unproven)}"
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


class ReadyError(Exception):
    pass


def acceptance_reasons(project: Project, story_id: str) -> List[str]:
    """Every reason the story cannot be accepted yet, before the full build (US-0108 AC-2 to AC-4),
    each starting with its fixed key. Only what the story itself needs counts, and no red test;
    results of other stories may be missing, and the main branch may be ahead."""
    if not check.full_build_before_merge(project):
        raise ReadyError(f"ready --accept needs '{check.FULL_BUILD}: true' and 'accept_before_merge: true' "
                         f"in the profile")
    story = project.by_id("story").get(story_id)
    if story is None:
        raise ReadyError(f"ready --accept: no story {story_id}")
    root = project.root
    out: List[str] = []
    main = repo.main_branch(root, project.profile)
    if main and repo.current_branch(root) == main:
        out.append(f"main-branch: the current branch is the main branch {main}; accept the story on its branch")
    dirty = repo.uncommitted(root)
    if dirty:
        shown = ", ".join(dirty[:5]) + (f" and {len(dirty) - 5} more" if len(dirty) > 5 else "")
        out.append(f"uncommitted: {shown}")
    if story.get("status") != "verified":
        out.append(f"not-verified: {story_id} is {story.get('status')}")
    if not project_module.gate_result_files(project):
        out.append("no-results: no test results; run the tests of the story and its neighbours")
    else:
        out.extend(_unproven(project, story))
    red = check.failed_tests(project)
    if red:
        out.append(f"failed-tests: {', '.join(red)}")
    findings = check.run(project_module.load(root, with_tests=False), with_tests=False)
    if findings:
        out.append(f"check: {len(findings)} error(s): " + "; ".join(str(f) for f in findings[:3]))
    out.extend(f"open-assumptions: {story_id} {a.criterion}: {a.text}"
               for s, a in check.open_assumptions(project) if s.id == story_id)
    return out


def _unproven(project: Project, story) -> List[str]:
    """One reason per criterion of the story that results no older than the working tree do not
    prove in the gate."""
    old, newest, _ = project_module.outdated_results(project)
    paths = {rel for rel, _ in old}
    fresh = copy.copy(project)
    fresh.results = [r for r in project.results if r.path not in paths]
    fresh.acceptance = [r for r in project.acceptance if r.path not in paths]
    now, before = check.criteria_status(fresh, story), check.criteria_status(project, story)
    out = []
    for ac, state in now.items():
        if state.get("superseded_by") or state["gate"] == check.PROVEN:
            continue
        if before[ac]["gate"] == check.PROVEN:
            out.append(f"stale-results: {story.id} {ac}: its results are older than {newest}; run its tests again")
        else:
            why = {check.FAILED: "a test failed", check.LOW: f"no passing test at level {project.criterion_level()}"}
            out.append(f"not-proven: {story.id} {ac}: {why.get(state['gate'], 'no passing test')}")
    return out
