"""Decisions of the person, written by a tool as the person's scribe (METHOD 3.4, specification
ADR-0038, hub US-0086, US-0092): release, withdraw, accept, reject, validate, confirm, retire. Only the fields concerned
change in the front matter; the rest of each file stays as it is. Nothing is committed: the tool
commits, with the person as author and the message returned here."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import assumptions, check, frontmatter
from .project import Artifact, Project


class DecideError(Exception):
    pass


ACTIONS = ("release", "withdraw", "accept", "reject", "validate", "confirm", "retire")


def set_fields(text: str, values: Dict[str, str]) -> str:
    """The text with these front matter fields set to the given YAML values: an existing field is
    replaced, with the lines of a block value under it; a new one is added at the end."""
    fm, body = frontmatter.split(text)
    if fm is None:
        raise DecideError("the file has no front matter")
    lines = fm.rstrip("\n").split("\n")
    for key, value in values.items():
        start = next((i for i, l in enumerate(lines) if re.match(rf"^{re.escape(key)}\s*:", l)), None)
        if start is None:
            lines.append(f"{key}: {value}")
            continue
        end = start + 1
        while end < len(lines) and (lines[end].startswith((" ", "\t", "-")) or not lines[end].strip()):
            end += 1
        lines[start:end] = [f"{key}: {value}"]
    return "---\n" + "\n".join(lines) + "\n---\n" + body


class Change:
    def __init__(self) -> None:
        self.files: Dict[Path, str] = {}
        self.notes: List[str] = []

    def set(self, a: Artifact, **values: str) -> None:
        current = self.files.get(a.path) or a.path.read_text(encoding="utf-8")
        self.files[a.path] = set_fields(current, values)


def _get(project: Project, ident: str, kind: str) -> Artifact:
    found = project.by_id(kind).get(ident)
    if found is None:
        raise DecideError(f"no {kind} {ident}")
    return found


def _kind(ident: str) -> str:
    for prefix, kind in (("US-", "story"), ("REQ-", "requirement"), ("ADR-", "adr"), ("E-", "epic")):
        if ident.startswith(prefix):
            return kind
    raise DecideError(f"'{ident}' is no story, requirement or ADR")


def _named(project: Project, story: Artifact) -> List[str]:
    return list(dict.fromkeys(r for _, text in check.acceptance_criteria(project, story)
                              for r in check._REQ_REF.findall(text)))


def _stories_naming(project: Project, req: str) -> List[Artifact]:
    return [s for s in project.of_kind("story") if str(s.get("status")) not in check.GONE and req in _named(project, s)]


def _release(project: Project, ident: str, change: Change) -> str:
    if _kind(ident) == "requirement":
        req = _get(project, ident, "requirement")
        naming = _stories_naming(project, ident)
        if naming:
            raise DecideError(f"{ident} refines a criterion of {', '.join(s.id for s in naming)}: release the story")
        if req.get("status") != "proposed":
            raise DecideError(f"{ident} is {req.get('status')}, not proposed")
        change.set(req, status="planned")
        return f"spec: {ident} released for building"
    story = _get(project, ident, "story")
    if story.get("status") != "open":
        raise DecideError(f"{ident} is {story.get('status')}, not open")
    crits = [(ac, text) for ac, text in check.acceptance_criteria(project, story) if ac]
    if not crits:
        raise DecideError(f"{ident} has no acceptance criteria")
    questions = [ac for ac, text in crits if text.startswith("UNKNOWN")]
    if questions:
        raise DecideError(f"{ident} still has an open question in {', '.join(questions)}")
    reqs = project.by_id("requirement")
    missing = [r for r in _named(project, story) if r not in reqs]
    if missing:
        raise DecideError(f"{ident} names {', '.join(missing)}, which do not exist")
    wrong = [f.message for f in check.superseded_criteria_refs(project) if f.path == project.rel(story.path)]
    if wrong:   # the criteria it supersedes must exist (US-0101)
        raise DecideError("; ".join(wrong))
    change.set(story, status="planned")
    for r in _named(project, story):
        if reqs[r].get("status") == "proposed":
            change.set(reqs[r], status="planned")
    for ref, state in check.prerequisites(project, story):
        if state not in check.DONE:
            change.notes.append(f"prerequisite-open: {ident} depends on {ref}, which is {state}; "
                                f"it waits until {ref} is built")
    return f"spec: {ident} released for building"


def _withdraw(project: Project, ident: str, change: Change) -> str:
    if _kind(ident) == "requirement":
        req = _get(project, ident, "requirement")
        naming = _stories_naming(project, ident)
        if naming:
            raise DecideError(f"{ident} refines a criterion of {', '.join(s.id for s in naming)}: withdraw the story")
        if req.get("status") != "planned":
            raise DecideError(f"{ident} is {req.get('status')}, not planned")
        change.set(req, status="proposed")
        return f"spec: release of {ident} taken back"
    story = _get(project, ident, "story")
    if story.get("status") != "planned":
        raise DecideError(f"{ident} is {story.get('status')}, not planned: only a release nothing is built of "
                          f"can be taken back")
    reqs = project.by_id("requirement")
    named = [reqs[r] for r in _named(project, story) if r in reqs]
    built = [r.id for r in named if r.get("status") == "implemented"]
    if built:
        raise DecideError(f"{', '.join(built)} of {ident} is already implemented")
    change.set(story, status="open")
    for r in named:
        others = [s for s in _stories_naming(project, r.id) if s.id != ident and str(s.get("status")) in check.STARTED]
        if r.get("status") == "planned" and not others:
            change.set(r, status="proposed")
    return f"spec: release of {ident} taken back"


def _accept(project: Project, ident: str, change: Change) -> str:
    if _kind(ident) != "adr":
        raise DecideError(f"accept takes an ADR, not {ident}")
    adr = _get(project, ident, "adr")
    if adr.get("status") != "proposed":
        raise DecideError(f"{ident} is {adr.get('status')}, not proposed")
    change.set(adr, status="accepted")
    # what it supersedes is superseded with its acceptance, both sides at once (STANDARD 5, US-0095)
    superseded = []
    for ref in adr.list("supersedes"):
        if ":" in ref:
            change.notes.append(f"{ref} belongs to a neighbour: set it to superseded there, superseded_by "
                                f"{ident}")
            continue
        old = project.by_id("adr").get(ref)
        if old is None:
            raise DecideError(f"{ident} supersedes {ref}, which does not exist")
        if old.get("status") == "accepted":
            change.set(old, status="superseded", superseded_by=ident)
            superseded.append(ref)
        elif old.get("status") != "superseded":
            raise DecideError(f"{ident} supersedes {ref}, which is {old.get('status')}: only an accepted ADR "
                              f"can be superseded")
    return f"spec: {ident} accepted" + (f", supersedes {', '.join(superseded)}" if superseded else "")


def _reject(project: Project, ident: str, change: Change) -> str:
    if _kind(ident) != "adr":
        raise DecideError(f"reject takes an ADR, not {ident}; retire takes a story or requirement")
    adr = _get(project, ident, "adr")
    if adr.get("status") != "proposed":
        raise DecideError(f"{ident} is {adr.get('status')}, not proposed: an accepted ADR is superseded, "
                          f"not rejected")
    change.set(adr, status="rejected")
    return f"spec: {ident} rejected"


def _successor(project: Project, ident: str, by: Optional[str], kinds: Tuple[str, ...]) -> None:
    """The successor must exist and fit; one of a neighbour (name:ID) is checked by check."""
    if by is None or ":" in by:
        return
    try:
        kind = _kind(by)
    except DecideError:
        kind = None
    if kind not in kinds:
        raise DecideError(f"{by} cannot succeed {ident}: it must be a {' or '.join(kinds)}")
    _get(project, by, kind)


def inventory(project: Project, story: Artifact) -> bool:
    """A story that only lists requirements: finished, no criterion of its own, requirements listed
    (hub US-0103). Its behaviour lives in the requirements; it can be retired into its epic."""
    return (str(story.get("status")) in check.DONE and bool(story.list("requirements"))
            and not check.acceptance_criteria(project, story))


def _into_epic(project: Project, story: Artifact, epic: str, change: Change) -> str:
    """retire US-NNNN --by E-NAME: every requirement the story lists names the epic in `epic`, and
    the story is retired, superseded by its epic (hub US-0103 AC-1)."""
    ident = story.id
    _get(project, epic, "epic")
    if str(story.get("epic")) != epic:
        raise DecideError(f"{ident} belongs to {story.get('epic')}: it can be retired only into its own epic")
    if not inventory(project, story):
        raise DecideError(f"{ident} has criteria of its own or is not finished: only a finished story that "
                          f"only lists requirements is retired into its epic")
    reqs = project.by_id("requirement")
    for ref in story.list("requirements"):
        req = reqs.get(ref)
        if req is None:
            raise DecideError(f"{ident} lists {ref}, which is no requirement of this project")
        if req.get("epic") and str(req.get("epic")) != epic:
            raise DecideError(f"{ref} names epic {req.get('epic')}, not {epic}")
        if not req.get("epic"):
            change.set(req, epic=epic)
    change.set(story, status="retired", superseded_by=epic)
    return f"spec: {ident} retired into {epic}, its requirements name the epic"


def _retire(project: Project, ident: str, by: Optional[str], change: Change) -> str:
    kind = _kind(ident)
    if kind == "adr":
        raise DecideError(f"retire takes a story or requirement; an ADR is rejected or superseded by a new one")
    item = _get(project, ident, kind)
    status = str(item.get("status"))
    if status in check.GONE or status == "rejected":
        raise DecideError(f"{ident} is already {status}")
    if kind == "epic":
        raise DecideError(f"retire takes a story or requirement, not the epic {ident}")
    if kind == "story" and by and by.startswith("E-"):
        return _into_epic(project, item, by, change)
    if kind == "story":
        _successor(project, ident, by, ("story", "adr"))   # a story or a decision (US-0100)
        if status in check.DONE:
            if not by:
                raise DecideError(f"{ident} is {status}: retiring it needs its successor, --by US-NNNN or ADR-NNNN")
            change.set(item, status="retired", superseded_by=by)
            return f"spec: {ident} retired, superseded by {by}"
        if by:
            change.set(item, status="superseded", superseded_by=by)
            return f"spec: {ident} superseded by {by}"
        change.set(item, status="superseded")
        for r in _named(project, item):
            if not [s for s in _stories_naming(project, r) if s.id != ident]:
                change.notes.append(f"{r} refines only criteria of {ident}; retire it too if it goes with it")
        return f"spec: {ident} discarded"
    naming = [s for s in _stories_naming(project, ident)]
    if naming:
        raise DecideError(f"{ident} refines a criterion of {', '.join(s.id for s in naming)}: retire the story, "
                          f"or change its criterion first")
    _successor(project, ident, by, ("requirement", "adr"))
    if by:
        change.set(item, status="superseded", superseded_by=by)
        successor = project.by_id("requirement").get(by) if ":" not in by and _kind(by) == "requirement" else None
        if successor is not None and ident not in successor.list("supersedes"):
            refs = successor.list("supersedes") + [ident]  # the other side (US-0095)
            change.set(successor, supersedes=refs[0] if len(refs) == 1 else "[" + ", ".join(refs) + "]")
        return f"spec: {ident} superseded by {by}"
    if status == "implemented":
        raise DecideError(f"{ident} is implemented: retiring it needs its successor, --by REQ-NNNN or ADR-NNNN")
    change.set(item, status="rejected")
    return f"spec: {ident} rejected"


def _validate(project: Project, ident: str, change: Change, evidence: List[str], verification: Optional[str]) -> str:
    story = _get(project, ident, "story")
    if story.get("status") != "verified":
        raise DecideError(f"{ident} is {story.get('status')}, not verified")
    if not evidence and not (verification or "").strip():
        return _validate_by_acceptance(project, ident, story, change)
    if not evidence or not (verification or "").strip():
        raise DecideError("validate needs --evidence (the proof of the acceptance) and --verification "
                          "(how and by whom it was accepted)")
    absent = [e for e in evidence if not (project.root / e).exists()]
    if absent:
        raise DecideError(f"no such path: {', '.join(absent)}")
    change.set(story, status="validated", evidence="[" + ", ".join(json.dumps(e) for e in evidence) + "]",
               verification=json.dumps(verification.strip(), ensure_ascii=False))
    return f"accept: {ident} validated by hand"


def _validate_by_acceptance(project: Project, ident: str, story: Artifact, change: Change) -> str:
    """validated without a proof by hand: only when every criterion is proven in acceptance (US-0099)."""
    missing, changed = check.acceptance_missing(project, story)
    if not missing and not check.proven_in_acceptance(project, story):
        raise DecideError(f"{ident} has no criterion that needs a proof; validate it by hand with --evidence "
                          f"and --verification")
    if missing:
        raise DecideError(f"{ident}: {check.missing_text(missing, changed, 'not proven in acceptance')}; validate "
                          f"without --evidence and --verification needs every criterion accepted by its kind and "
                          f"a person's verdict on the story (ADR-0056)")
    change.set(story, status="validated")
    return f"accept: {ident} validated, every criterion accepted by its kind"


def _confirm(project: Project, ident: str, criterion: Optional[str], change: Change) -> str:
    story = _get(project, ident, "story")
    if not criterion:
        raise DecideError("confirm needs the criterion, e.g. decide confirm US-0001 AC-2")
    text = change.files.get(story.path) or story.path.read_text(encoding="utf-8")
    new, count = assumptions.confirm(text, criterion)
    if not count:
        raise DecideError(f"{ident} has no open assumption for {criterion}")
    change.files[story.path] = new
    return f"spec: assumptions of {ident} {criterion} confirmed"


def run(project: Project, action: str, ident: str, extra: List[str], evidence: List[str],
        verification: Optional[str], dry_run: bool = False, by: Optional[str] = None) -> Tuple[List[Path], str, List[str]]:
    """Write the decision: (files changed, commit message, notes). Raises DecideError and writes
    nothing when the decision is not permitted; with dry_run writes nothing either."""
    change = Change()
    if action == "release":
        message = _release(project, ident, change)
    elif action == "withdraw":
        message = _withdraw(project, ident, change)
    elif action == "accept":
        message = _accept(project, ident, change)
    elif action == "validate":
        message = _validate(project, ident, change, evidence, verification)
    elif action == "confirm":
        message = _confirm(project, ident, extra[0] if extra else None, change)
    elif action == "reject":
        message = _reject(project, ident, change)
    elif action == "retire":
        message = _retire(project, ident, by, change)
    else:
        raise DecideError(f"no action '{action}'; actions: {', '.join(ACTIONS)}")
    if not dry_run:
        for path, text in change.files.items():
            path.write_text(text, encoding="utf-8")
    return sorted(change.files), message, change.notes
