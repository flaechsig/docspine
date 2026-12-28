"""The checks of `check`, one function per error class (STANDARD.md section 11)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional, Tuple
from urllib.parse import unquote

from . import assumptions as assumption_lines, criteria, diagram, frontmatter, model, modules, neighbours, render, repo, spokes
from .project import ACCEPTANCE, AUTOMATED, GATE_LEVELS, MANUAL, Artifact, Finding, Project
from .text import NOT_FOREIGN, TEXTS, blank, blank_code, blank_fences, strip_code

# The statuses that count as done for a story (ADR-0034: validated is verified and accepted).
STORY_DONE = ("verified", "validated")


FULL_BUILD = "full_build_before_merge"  # the profile field of US-0108

TEST_CHECKS = ("implemented_proof", "status_behind_result", "unknown_results", "validated_acceptance",
               "criteria_proven", "manual_execution", "cells_ahead")


def run(project: Project, with_tests: bool = True) -> List[Finding]:
    """All checks. Without tests, the checks that need test results (errors 8–10) are skipped."""
    findings = list(project.findings)
    for check in (schema, verdicts, ids, references, sources, story_proof, story_requirements,
                  superseded, implemented_proof, status_behind_result, unknown_results,
                  stale_regions, diagram_images, links, readme_version, evidence_paths, closed_risks,
                  acceptance, open_decisions, superseded_decisions, git_repository,
                  status_transitions, validated_acceptance, spoke_models, superseded_references,
                  open_question_done, closed_risk_without_story, spoke_scope, reserved_statuses,
                  model_version, criteria_proven, manual_execution, neighbour_text, corrected_decisions,
                  dependency_cycles, cells_ahead, assumptions, superseded_criteria_refs, acceptance_kind_refs,
                  requirement_homes, criteria_requirements):
        if not with_tests and check.__name__ in TEST_CHECKS:
            continue
        findings.extend(check(project))
    project.warnings.extend(prerequisite_hints(project))
    project.warnings.extend(assumption_hints(project))
    project.warnings.extend(superseded_story_hints(project))
    project.warnings.extend(overlaps(project))
    project.warnings.extend(home_hints(project))
    project.warnings.extend(statement_hints(project))
    return sorted(findings, key=lambda f: (f.path, f.code, f.message))


def own_text(language: str):
    """A file's text without what render writes: generated regions, the cells of the criteria
    table it fills, the note under it (US-0081 AC-2, US-0098)."""
    return lambda text: criteria.compared(render.GENERATED.sub("", text), language)


def overlap_entries(project: Project) -> List[Tuple[str, str, Optional[Path]]]:
    """(path, branch, working tree or None) for every file under docs/ whose own text changed on
    this branch and on another local branch not yet merged into the main branch (US-0069,
    US-0098); `query` gives them as data (US-0093)."""
    if not repo.is_repository(project.root):
        return []
    main = repo.main_branch(project.root, project.profile)
    if not main:
        return []
    own = own_text(project.language)
    here = list(dict.fromkeys(repo.changed_here(project.root, main, own)))
    if not here:
        return []
    where = {branch: path for path, branch in repo.worktrees(project.root) if branch}
    return [(path, branch, where.get(branch))
            for branch, paths in sorted(repo.other_branches(project.root, main, own).items())
            for path in here if path in paths]


def overlaps(project: Project) -> List[str]:
    """Hints, not errors: the overlaps of overlap_entries, one line each (US-0069)."""
    main = repo.main_branch(project.root, project.profile) if repo.is_repository(project.root) else None
    return sorted(f"{path}: also changed on branch '{branch}', not yet merged into {main}"
                  + (f", checked out in {worktree}" if worktree is not None else "")
                  for path, branch, worktree in overlap_entries(project))


def _profile_levels(project: Project, profile_rel: str) -> List[Finding]:
    """Error 1: test_levels or criterion_level names a level that is not one of the gate (REQ-0157)."""
    out = []
    permitted = ", ".join(GATE_LEVELS)
    levels = project.profile.get("test_levels")
    if levels is not None:
        if not isinstance(levels, dict):
            out.append(Finding(1, profile_rel, "field 'test_levels' must map a level to a list of patterns"))
        else:
            for level, patterns in levels.items():
                if level not in GATE_LEVELS:
                    out.append(Finding(1, profile_rel, f"field 'test_levels' names level '{level}', "
                                                       f"permitted: {permitted}"))
                elif not isinstance(patterns, list):
                    out.append(Finding(1, profile_rel, f"field 'test_levels' must give a list of patterns "
                                                       f"for '{level}'"))
    for key in ("build_assumptions", "criteria_need_requirements", "accept_before_merge", FULL_BUILD):
        if str(project.profile.get(key)).lower() not in ("none", "true", "false"):
            out.append(Finding(1, profile_rel, f"field '{key}' must be true or false"))
    if str(project.profile.get(FULL_BUILD)).lower() == "true" and not accept_before_merge(project):
        out.append(Finding(1, profile_rel, f"field '{FULL_BUILD}' needs 'accept_before_merge: true'"))
    level = project.profile.get("criterion_level")
    if level is not None and level not in GATE_LEVELS:
        out.append(Finding(1, profile_rel, f"field 'criterion_level' has value '{level}', permitted: {permitted}"))
    return out


def _f(project: Project, code: int, artifact: Artifact, message: str) -> Finding:
    return Finding(code, project.rel(artifact.path), message)


def schema(project: Project) -> List[Finding]:
    """Error 1: required field missing or value not permitted."""
    out = []
    required = ["language"]
    profile_rel = project.rel(project.config / "PROFILE.md")
    for key in required:
        if not project.profile.get(key):
            out.append(Finding(1, profile_rel, f"required field '{key}' missing"))
    for key in ("sources", "test_reports"):
        if project.profile.get(key) is not None and not isinstance(project.profile[key], list):
            out.append(Finding(1, profile_rel, f"field '{key}' must be a list"))
    out += _profile_levels(project, profile_rel)
    if project.profile.get("modules") is not None:  # the spokes in use (ADR-0044)
        reason = modules.invalid(project.profile["modules"])
        if reason:
            out.append(Finding(1, profile_rel, reason))
    out += [Finding(1, profile_rel, reason) for reason in neighbours.invalid(project)]  # ADR-0046

    for a in project.artifacts:
        fields, permitted, lists = model.schema(a.kind)
        for key in fields:
            if key not in a.fm or a.fm[key] is None or a.fm[key] == "":
                out.append(_f(project, 1, a, f"required field '{key}' missing"))
        for key, values in permitted.items():
            value = a.fm.get(key)
            values = values | spokes.extra_values(project.spokes, a.kind, key)
            if value is not None and str(value) not in values:
                allowed = ", ".join(sorted(values))
                # a required field with a wrong value is invalid; an optional one is unknown (REQ-0095)
                code = 1 if key in fields else 23
                out.append(_f(project, code, a, f"field '{key}' has value '{value}', permitted: {allowed}"))
        known = set(fields) | set(model.optional(a.kind)) | spokes.extra_fields(project.spokes, a.kind) | {"requires"}
        for key in a.fm:
            if key not in known:
                out.append(_f(project, 23, a, f"field '{key}' is defined neither by the model nor by a spoke "
                                              f"for a {a.kind}"))
        for key in lists:
            if key in a.fm and a.fm[key] is not None and not isinstance(a.fm[key], list):
                out.append(_f(project, 1, a, f"field '{key}' must be a list"))
        if a.kind == "adr" and "requires" in a.fm:
            # until 0.21 the ADR listed its requirements; since 0.22 the requirement names the ADR
            out.append(_f(project, 1, a, "field 'requires' is no longer used; name this ADR in "
                                         "'decisions' of each requirement instead"))
    return out


def verdicts(project: Project) -> List[Finding]:
    """Error 1: an experiment concluded without a verdict, or open with one (ADR-0048)."""
    out = []
    for a in project.of_kind("experiment"):
        status, verdict = a.get("status"), a.get("verdict")
        if status == "concluded" and verdict in (None, ""):
            out.append(_f(project, 1, a, "experiment is concluded, but 'verdict' is missing; "
                                         "permitted: confirmed, refuted, inconclusive"))
        elif status == "open" and verdict not in (None, ""):
            out.append(_f(project, 1, a, f"experiment is open, but has the verdict '{verdict}'; "
                                         "set 'status: concluded' or remove the verdict"))
    return out


def ids(project: Project) -> List[Finding]:
    """Error 2: ID does not match the file name, or is used twice."""
    out = []
    seen = {}
    for a in project.artifacts:
        if a.kind not in model.id_kinds() or a.id is None:
            continue
        if a.id != a.path.stem:
            out.append(_f(project, 2, a, f"id '{a.id}' does not match file name '{a.path.name}'"))
        elif not model.id_pattern(a.kind).match(a.id) and not (
                (extra := spokes.id_pattern(project.spokes, a.kind)) and extra.match(a.id)):
            out.append(_f(project, 2, a, f"id '{a.id}' does not follow the ID scheme for {a.kind}"))
        if a.id in seen:
            out.append(_f(project, 2, a, f"id '{a.id}' is also used by {project.rel(seen[a.id].path)}"))
        else:
            seen[a.id] = a
    return out


def references(project: Project) -> List[Finding]:
    """Error 3: reference to an ID that does not exist, here or, for <neighbour>:<ID> in the fields
    of neighbours.FIELDS, in the neighbour the profile names (REQ-0161)."""
    out = []
    epics = project.by_id("epic")
    stories = project.by_id("story")
    reqs = project.by_id("requirement")
    risks = project.by_id("risk")
    adrs = project.by_id("adr")
    experiments = project.by_id("experiment")
    every = project.by_id()

    def need(a: Artifact, key: str, targets: dict, what: str, kind: Optional[str] = None):
        for ref in a.list(key):
            if key in neighbours.FIELDS and neighbours.split(ref):
                found, why = neighbours.resolve(project, ref, kind)
                if found is None:
                    out.append(_f(project, 3, a, f"'{key}' refers to {why}"))
            elif ref not in targets:
                out.append(_f(project, 3, a, f"'{key}' refers to {what} '{ref}', which does not exist"))

    for a in project.artifacts:
        if a.kind == "story":
            need(a, "epic", epics, "epic", "epic")
            need(a, "requirements", reqs, "requirement", "requirement")
            need(a, "addresses", risks, "risk")
            need(a, "depends_on", stories, "story", "story")  # ADR-0053
        elif a.kind == "scenario":
            need(a, "stories", stories, "story", "story")
        elif a.kind == "requirement":
            need(a, "decisions", adrs, "decision", "adr")
            need(a, "epic", epics, "epic", "epic")  # hub US-0102
        elif a.kind == "experiment":
            need(a, "story", stories, "story", "story")
        if a.kind in ("requirement", "adr"):
            need(a, "experiments", experiments, "experiment")  # ADR-0048
        need(a, "supersedes", every, "artifact")
        need(a, "superseded_by", every, "artifact")
    return out


def sources(project: Project) -> List[Finding]:
    """Error 4: source not listed in the profile."""
    permitted = project.profile.get("sources") or []
    permitted = {str(s) for s in permitted} if isinstance(permitted, list) else set()
    out = []
    for a in project.of_kind("requirement"):
        source = a.get("source")
        if source and str(source) not in permitted:
            out.append(_f(project, 4, a, f"source '{source}' is not listed in the profile"))
    return out


def story_proof(project: Project) -> List[Finding]:
    """Error 5: story verified without requirements, acceptance criteria and evidence (REQ-0144).
    A story with acceptance criteria is proven through them (criterion-not-proven, ADR-0041)."""
    return [_f(project, 5, a, "story is verified without requirements, acceptance criteria and evidence")
            for a in project.of_kind("story")
            if a.get("status") in STORY_DONE and not a.list("requirements") and not a.list("evidence")
            and not any(ac for ac, _ in acceptance_criteria(project, a))]


def story_requirements(project: Project) -> List[Finding]:
    """Error 6: verified story refers to a requirement that is not implemented."""
    out = []
    for a in project.of_kind("story"):
        if a.get("status") not in STORY_DONE:
            continue
        for ref in a.list("requirements"):
            req = neighbours.lookup(project, ref, "requirement")
            if req is not None and req.get("status") != "implemented":
                out.append(_f(project, 6, a, f"story is verified, but {ref} is {req.get('status')}"))
    return out


def superseded(project: Project) -> List[Finding]:
    """Error 7: superseded or retired without superseded_by. A story superseded without a successor
    is discarded and needs none (hub US-0092)."""
    return [_f(project, 7, a, f"status is {a.get('status')}, but 'superseded_by' is missing")
            for a in project.artifacts
            if a.kind in model.id_kinds() and a.get("status") in ("superseded", "retired")
            and not a.list("superseded_by")
            and not (a.kind == "story" and a.get("status") == "superseded")]


def implemented_proof(project: Project) -> List[Finding]:
    """Error 8: requirement implemented without a passing test result and without a proof by hand.

    A proof by hand is `evidence` together with `verification`. Implementation paths alone prove nothing.
    """
    passed = project.passed()
    return [_f(project, 8, a, "requirement is implemented without a passing test result and without "
                              "a proof by hand (evidence and verification)")
            for a in project.of_kind("requirement")
            if a.get("status") == "implemented" and not passed.get(a.id)
            and not (a.list("evidence") and a.get("verification"))]


def status_behind_result(project: Project) -> List[Finding]:
    """Error 9: requirement planned or proposed, but a passing test result exists."""
    passed = project.passed()
    return [_f(project, 9, a, f"requirement is {a.get('status')}, but a passing test result exists")
            for a in project.of_kind("requirement")
            if a.get("status") in ("planned", "proposed") and passed.get(a.id)]


def unknown_results(project: Project) -> List[Finding]:
    """Error 10: test result for a requirement, story or acceptance criterion that does not exist."""
    stories = project.by_id("story")
    known = set(project.by_id("requirement")) | set(stories)
    for story in stories.values():
        known |= {f"{story.id} {ac}" for ac, _ in acceptance_criteria(project, story)}
    seen = set()
    out = []
    refs = [(r.path, r.req) for r in project.results]
    refs += [(r.path, f"{r.story} {r.criterion}" if r.criterion and r.story in stories else r.story)
             for r in project.acceptance]
    for path, ref in refs:
        if ref not in known and (path, ref) not in seen:
            seen.add((path, ref))
            out.append(Finding(10, path, f"test result for '{ref}', which does not exist"))
    return out


_LINK = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
_SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def links(project: Project) -> List[Finding]:
    """Error 13: broken relative link (outside code blocks and code spans)."""
    files = sorted(project.docs.rglob("*.md"))
    agents = project.root / "AGENTS.md"
    if agents.is_file():
        files.append(agents)
    out = []
    for path in files:
        if any(part in ("node_modules", ".git") for part in path.parts):
            continue
        text = path.read_text(encoding="utf-8")
        text = strip_code(text)
        for match in _LINK.finditer(text):
            target = match.group(1)
            if target.startswith("#") or _SCHEME.match(target):
                continue
            target = unquote(target.split("#", 1)[0].split("?", 1)[0])
            if not target:
                continue
            base = project.root if target.startswith("/") else path.parent
            if not (base / target.lstrip("/")).exists():
                out.append(Finding(13, project.rel(path), f"link '{match.group(1)}' points to nothing"))
    return out


_FRONT_MATTER = re.compile(r"\A---\n.*?\n---[ \t]*\n", re.S)


def neighbour_text(project: Project) -> List[Finding]:
    """Error 3: a reference <neighbour>:<ID> in the text of a document names a neighbour the profile
    does not name, one that holds no spine project, or an ID that does not exist there (REQ-0162).
    Other text, such as "hub ADR-0043", stays unchecked; so do code blocks and code spans, which
    show examples, the front matter, which references() checks, and the generated regions, whose
    references come from front matter or text checked at their source."""
    files = sorted(project.docs.rglob("*.md"))
    agents = project.root / "AGENTS.md"
    if agents.is_file():
        files.append(agents)
    pattern = neighbours.text_pattern(project)
    out = []
    for path in files:
        if any(part in ("node_modules", ".git") for part in path.parts):
            continue
        text = blank_code(blank(blank(path.read_text(encoding="utf-8"), _FRONT_MATTER), render.GENERATED))
        for match in pattern.finditer(text):
            found, why = neighbours.resolve(project, match.group(0))
            if found is None:
                line = text.count("\n", 0, match.start()) + 1
                out.append(Finding(3, project.rel(path), f"line {line}: the text refers to {why}"))
    return out


def stale_regions(project: Project) -> List[Finding]:
    """Error 11: generated region or view differs from what render would write."""
    return [Finding(11, project.rel(path), "generated content is out of date, run 'render'")
            for path in render.stale(project)]


_DIAGRAM_REASON = {
    "missing": "has no SVG next to it",
    "unstamped": "has an SVG that was not produced with 'diagram'",
    "outdated": "has an SVG produced from an older version of the source",
}


def diagram_images(project: Project) -> List[Finding]:
    """Error 12: diagram image not produced from the current version of its source."""
    return [Finding(12, project.rel(source),
                    f"diagram source {_DIAGRAM_REASON[state]}; run 'diagram {project.rel(source)}'")
            for source, state in diagram.stale(project)]


_README_VERSION = re.compile(r"^<!--\s*(?:spine|docspine)\s+(\S+)")


def _version(path: Path) -> Optional[str]:
    first = path.read_text(encoding="utf-8").lstrip().splitlines()[:1]
    match = _README_VERSION.match(first[0]) if first else None
    return match.group(1) if match else None


def readme_version(project: Project) -> List[Finding]:
    """Error 14: README.md was translated from a different version of spine than the installed STANDARD.md."""
    standard, readme = project.config / "STANDARD.md", project.docs / "README.md"
    for path in (standard, readme):
        if not path.is_file():
            return [Finding(14, project.rel(path), f"{path.name} from spine is missing")]
    installed, translated = _version(standard), _version(readme)
    if installed is None:
        return [Finding(14, project.rel(standard), "first line does not name the version of spine")]
    if translated is None:
        return [Finding(14, project.rel(readme),
                        "first line does not name the version of spine (<!-- spine X · … -->)")]
    if translated != installed:
        return [Finding(14, project.rel(readme), f"README was translated from spine {translated}, "
                                                 f"installed is {installed}; run spine-update")]
    return []


def evidence_paths(project: Project) -> List[Finding]:
    """Error 15: an evidence path does not exist."""
    out = []
    for a in project.artifacts:
        for path in a.list("evidence"):
            if not (project.root / path.lstrip("/")).exists():
                out.append(_f(project, 15, a, f"evidence path '{path}' does not exist"))
    return out


def closed_risks(project: Project) -> List[Finding]:
    """Error 16: risk closed, but a story that addresses it is neither verified nor superseded."""
    out = []
    for risk in project.of_kind("risk"):
        if risk.get("status") != "closed":
            continue
        for story in project.of_kind("story"):
            if risk.id in story.list("addresses") and story.get("status") not in (*STORY_DONE, "superseded"):
                out.append(_f(project, 16, risk, f"risk is closed, but {story.id} is {story.get('status')}"))
    return out


_HEADING = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t#]*$")
_TOP_ITEM = re.compile(r"^(?:[-*+]|\d+\.)[ \t]+")
_REQ_REF = re.compile(NOT_FOREIGN + r"\bREQ-\d{4}\b")


_AC_ID = re.compile(r"^(AC-\d+):[ \t]*")


def acceptance_items(project: Project, story: Artifact) -> List[str]:
    """The acceptance criteria of the story as items "AC-n: text (REQ-…)": the rows of its table
    (REQ-0146), or the top-level list items with their continuation lines (the earlier form)."""
    return _items(story.body, project.language)


def _items(body: str, language: str) -> List[str]:
    names = criteria.section_names(language)
    lines = blank_fences(body).splitlines()
    rows = criteria.section_rows(lines, language)
    if rows:
        return [criteria.item(criteria.cells(lines[i])) for i in rows[1:]
                if not criteria.is_separator(lines[i])]
    items, inside = [], False
    for line in lines:
        heading = _HEADING.match(line)
        if heading:
            if inside and len(heading.group(1)) <= 2:
                break
            inside = inside or (len(heading.group(1)) == 2 and heading.group(2).strip().lower() in names)
            continue
        if not inside:
            continue
        if _TOP_ITEM.match(line):
            items.append(_TOP_ITEM.sub("", line, count=1).strip())
        elif items and line.strip() and line[:1].isspace():
            items[-1] += " " + line.strip()
    return items


def acceptance_criteria(project: Project, story: Artifact) -> List[tuple]:
    """(AC-n or None, text after the ID) for every acceptance criterion of the story."""
    out = []
    for item in acceptance_items(project, story):
        m = _AC_ID.match(item)
        out.append((m.group(1), item[m.end():]) if m else (None, item))
    return out


GATE, TEST, PERSON = "gate", "test", "person"   # the kinds of acceptance (ADR-0056)
_KIND_FIELDS = (("accepted_by_test", TEST), ("accepted_by_person", PERSON))


def acceptance_kinds(project: Project, story: Artifact) -> dict:
    """AC-n -> gate, test or person: the kind of acceptance of every criterion (ADR-0056, US-0106).
    A criterion in accepted_by_person is person, in accepted_by_test test, else gate."""
    out = {ac: GATE for ac, _ in acceptance_criteria(project, story) if ac}
    for name, kind in _KIND_FIELDS:
        for entry in story.list(name):
            ac = str(entry).strip()
            if ac in out and out[ac] != PERSON:
                out[ac] = kind
    return out


def acceptance_kind_refs(project: Project) -> List[Finding]:
    """acceptance-kind-unknown (46): an entry of accepted_by_test or accepted_by_person that names
    no criterion of the story, or a criterion in both (US-0106 AC-1)."""
    out = []
    for story in project.of_kind("story"):
        acs = {ac for ac, _ in acceptance_criteria(project, story) if ac}
        named = {}
        for name, _ in _KIND_FIELDS:
            for entry in story.list(name):
                ac = str(entry).strip()
                if ac not in acs:
                    out.append(_f(project, 46, story, f"{name} names {ac}, which is no criterion of {story.id}"))
                elif ac in named:
                    out.append(_f(project, 46, story, f"{ac} stands in {named[ac]} and in {name}; give it one kind"))
                named.setdefault(ac, name)
    return out


def story_verdict(project: Project, story: Artifact) -> bool:
    """A person accepted the story as a whole: a passing result for the story without criterion,
    given by hand at level acceptance (ADR-0056, US-0106 AC-3)."""
    return any(r.story == story.id and not r.criterion and not r.in_gate and r.execution == MANUAL
               and r.result == "passed" for r in project.acceptance)


def acceptance(project: Project) -> List[Finding]:
    """Error 20: ID missing or twice; 3: unknown REQ. A criterion without requirement is no error
    (REQ-0136): it is proven by a test of its own."""
    reqs = project.by_id("requirement")
    out = []
    for story in project.of_kind("story"):
        seen = set()
        for ac, text in acceptance_criteria(project, story):
            short = text if len(text) <= 60 else text[:57] + "…"
            if ac is None:
                out.append(_f(project, 20, story, f"acceptance criterion has no ID (AC-n): '{short}'"))
            elif ac in seen:
                out.append(_f(project, 20, story, f"acceptance criterion ID {ac} is used twice"))
            seen.add(ac)
            for ref in _REQ_REF.findall(text):
                if ref not in reqs:
                    out.append(_f(project, 3, story, f"acceptance refers to requirement '{ref}', which does not exist"))
    return out


def open_decisions(project: Project) -> List[Finding]:
    """Error 18: requirement planned or implemented, but a decision it follows from is not accepted."""
    out = []
    reset = _reset_referred(project)  # reported once at the ADR, as error 37
    for r in project.of_kind("requirement"):
        if r.get("status") not in ("planned", "implemented"):
            continue
        for ref in r.list("decisions"):
            if ref in reset:
                continue
            adr = neighbours.lookup(project, ref, "adr")
            if adr is not None and adr.get("status") in ("proposed", "rejected"):
                out.append(_f(project, 18, r, f"requirement is {r.get('status')}, but {ref} is {adr.get('status')}"))
    return out


def superseded_decisions(project: Project) -> List[Finding]:
    """Error 19: an ADR supersedes an ADR that is neither accepted nor superseded; 35: an artifact is
    superseded by an ADR that is neither. A successor may be an artifact of a neighbour (REQ-0163)."""
    out = []
    reset = _reset_referred(project)  # reported once at the ADR, as error 37
    for a in project.of_kind("adr"):
        for ref in a.list("supersedes"):
            if ref in reset:
                continue
            old = neighbours.lookup(project, ref, "adr")
            if old is not None and old.get("status") not in ("accepted", "superseded"):
                out.append(_f(project, 19, a, f"supersedes {ref}, which is {old.get('status')}"))
    for a in project.artifacts:  # superseded-by-open-decision (REQ-0145)
        for ref in a.list("superseded_by"):
            if ref in reset:
                continue
            successor = neighbours.lookup(project, ref, "adr")
            if successor is not None and successor.get("status") not in ("accepted", "superseded"):
                out.append(_f(project, 35, a, f"superseded by {ref}, which is {successor.get('status')}"))
    return out


def git_repository(project: Project) -> List[Finding]:
    """not-a-git-repository: the project is not inside a Git repository (STANDARD 2.6)."""
    if repo.is_repository(project.root):
        return []
    return [Finding(29, ".", "the project is not inside a Git repository; run 'git init -b main'")]


def _status(text: Optional[str]) -> Optional[str]:
    if text is None:
        return None
    try:
        fm, _ = frontmatter.parse(text)
    except frontmatter.FrontMatterError:
        return None
    value = (fm or {}).get("status")
    return str(value) if value is not None else None


def _history(project: Project, kinds: tuple) -> dict:
    """{path: (artifact, steps)} for the artifacts of these kinds that have a status: one step
    (content, where, contents in its parents) for every commit since the main branch that touches
    them, oldest first, and last the working tree against HEAD, during a merge also against
    MERGE_HEAD. A commit is compared with its own
    parents, not with the commit before it in the log: after the main branch was merged into a
    branch, an older commit of the branch does not contain it (US-0085). Empty outside Git or
    without a main branch."""
    if not repo.is_repository(project.root):
        return {}
    branch = repo.main_branch(project.root, project.profile)
    base = repo.merge_base(project.root, branch) if branch else None
    if base is None:
        return {}
    artifacts = {project.rel(a.path): a for a in project.artifacts if a.kind in kinds and a.get("status")}
    folders = [f"docs/{model.folders()[k]}" for k in kinds]
    commits = [(c, [p for p in paths if p in artifacts]) for c, paths in repo.commits_since(project.root, base, folders)]
    parents = repo.parents(project.root, [c for c, paths in commits if paths])
    # during a merge the working tree has two parents, as the merge commit will (US-0097)
    tips = ["HEAD", "MERGE_HEAD"] if repo._exists(project.root, "MERGE_HEAD") else ["HEAD"]
    wanted = [(tip, p) for tip in tips for p in artifacts]
    wanted += [(ref, p) for c, paths in commits for p in paths for ref in [c, *parents.get(c, [])]]
    content = repo.blobs(project.root, wanted)
    out = {}
    for path, a in artifacts.items():
        steps = [(content.get((c, path)), f"in commit {c[:7]}", [content.get((p, path)) for p in parents.get(c, [])])
                 for c, paths in commits if path in paths]
        steps.append((None, "in the working tree", [content.get((tip, path)) for tip in tips]))
        out[path] = (a, steps)
    return out


def _parent_statuses(parents: list) -> List[Tuple[str, Optional[str]]]:
    return [(s, text) for s, text in ((_status(p), p) for p in parents) if s is not None]


def status_transitions(project: Project) -> List[Finding]:
    """status-transition: since the main branch, commit by commit against its parents and then in
    the working tree against HEAD, a story or requirement changed its status in a way the model
    does not permit. A merge that keeps the status of one of its parents changes nothing (US-0085)."""
    from . import archive  # a file whose earlier content lies in the archive is new (US-0104 AC-2)
    out = []
    for a, steps in _history(project, ("story", "requirement")).values():
        permitted = model.transitions(a.kind)
        rel = project.rel(a.path)
        for text, where, parents in steps:
            parents = [p for p in parents if not archive.archived(project, rel, p)]
            status = str(a.get("status")) if where == "in the working tree" else _status(text)
            before = [s for s, _ in _parent_statuses(parents)]
            if status is None or not before or status in before:
                continue
            if any(p not in permitted or status in permitted[p] for p in before):
                continue
            previous = before[0]
            allowed = ", ".join(permitted[previous]) or "none, it is final"
            out.append(_f(project, 25, a, f"status changed from {previous} to {status} {where}, which the "
                                          f"model does not permit; from {previous} it permits: {allowed}"))
    return out


def _resets(project: Project) -> dict:
    """ADR ID -> (artifact, where, content of the accepted version before) for every ADR that was set
    back from accepted to proposed since the main branch, to be corrected (US-0046), each step
    against its parents (US-0085). The last such step counts."""
    if "resets" not in project.memo:
        found = {}
        for a, steps in _history(project, ("adr",)).values():
            for text, where, parents in steps:
                status = str(a.get("status")) if where == "in the working tree" else _status(text)
                accepted = [p for s, p in _parent_statuses(parents) if s == "accepted"]
                if status == "proposed" and accepted:
                    found[a.id] = (a, where, accepted[0])
        project.memo["resets"] = found
    return project.memo["resets"]


def _referrers(project: Project, ident: str) -> List[str]:
    """What refers to a local ADR so that it can no longer be corrected (REQ-0168): a requirement in
    decisions, an artifact in superseded_by, an artifact other than a proposed ADR in supersedes."""
    out = []
    for a in project.artifacts:
        if a.kind == "requirement" and ident in a.list("decisions"):
            out.append(f"{a.id} (decisions)")
        if ident in a.list("superseded_by"):
            out.append(f"{a.id} (superseded_by)")
        if ident in a.list("supersedes") and not (a.kind == "adr" and a.get("status") == "proposed"):
            out.append(f"{a.id} (supersedes)")
    return out


def _reset_referred(project: Project) -> dict:
    """ADR ID -> (artifact, where, referrers) for every ADR set back to proposed and still proposed,
    to which something refers (error 37)."""
    out = {}
    for ident, (a, where, _) in _resets(project).items():
        if a.get("status") == "proposed":
            referrers = _referrers(project, ident)
            if referrers:
                out[ident] = (a, where, referrers)
    return out


def corrected_decisions(project: Project) -> List[Finding]:
    """decision-reset-while-referred (37): an ADR set back from accepted to proposed since the main
    branch, while something refers to it. correction-not-noted (38): an ADR set back from accepted
    to proposed whose text changed, without a new line under its consequences that names the date
    of the correction (US-0046)."""
    out = []
    for ident, (a, where, referrers) in _reset_referred(project).items():
        out.append(_f(project, 37, a, f"{ident} was set back from accepted to proposed {where}, but "
                                      f"{', '.join(referrers)} refer to it; set it back to accepted and "
                                      f"supersede it with a new ADR"))
    t = TEXTS.get(project.language, TEXTS["en"])
    for ident, (a, where, accepted) in _resets(project).items():
        if accepted is None or _adr_text(_body(accepted)) == _adr_text(a.body):
            continue
        if _corrections(a.body, project.language) > _corrections(_body(accepted), project.language):
            continue
        out.append(_f(project, 38, a, f"{ident} was set back from accepted to proposed {where} and its text "
                                      f"changed, but its section '{t['adr.consequences']}' names no new "
                                      f"correction; add a line '{t['adr.corrected']} YYYY-MM-DD: …' there"))
    return out


def _corrections(body: str, language: str) -> int:
    """The number of correction notes ('Corrected on YYYY-MM-DD', in the project language or in
    English) in the section Consequences of an ADR."""
    phrases = {TEXTS.get(language, TEXTS["en"])["adr.corrected"], TEXTS["en"]["adr.corrected"]}
    headings = {TEXTS.get(language, TEXTS["en"])["adr.consequences"], TEXTS["en"]["adr.consequences"]}
    section, inside = [], False
    for line in body.splitlines():
        if re.match(r"#{1,2}\s", line):
            inside = line.lstrip("#").strip() in headings
        elif inside:
            section.append(line)
    pattern = re.compile(r"(?:%s)\s+\d{4}-\d{2}-\d{2}" % "|".join(re.escape(p) for p in phrases))
    return len(pattern.findall("\n".join(section)))


def validated_acceptance(project: Project) -> List[Finding]:
    """validated-without-acceptance: a validated story with an acceptance criterion that has
    neither a passing acceptance result nor a proof by hand at the story."""
    out = []
    for story in project.of_kind("story"):
        if story.get("status") != "validated" or (story.list("evidence") and story.get("verification")):
            continue
        missing, changed = acceptance_missing(project, story)
        if missing:
            out.append(_f(project, 26, story, f"story is validated, but "
                                              f"{missing_text(missing, changed, 'has no passing acceptance result')}"
                                              f", and the story has no proof by hand (evidence and verification)"))
    return out


PROVEN, FAILED, NO_TEST = "proven", "failed", "none"
LOW = "low"  # proven but without a passing result at the required level (ADR-0043, REQ-0156)
CHANGED = "changed"  # in acceptance: a verdict was given for another text of the criterion (US-0045)


def _outcome(results: List[str]) -> str:
    return FAILED if "failed" in results else PROVEN if "passed" in results else NO_TEST


def _in_acceptance(results: list, text: str) -> tuple:
    """(outcome in acceptance, the results that make it) for the results at level acceptance of a
    criterion with today's `text` (US-0045). A result whose criterion_hash is not the fingerprint
    of the text was given for another text: it proves nothing, and the outcome is changed, unless
    a valid result failed. A result without criterion_hash counts as before."""
    current = criteria.fingerprint(text)
    stale = [r for r in results if r.criterion_hash and r.criterion_hash != current]
    valid = [r for r in results if not (r.criterion_hash and r.criterion_hash != current)]
    outcome = _outcome([r.result for r in valid])
    if outcome != FAILED and stale:
        return CHANGED, stale
    wanted = {FAILED: "failed", PROVEN: "passed"}.get(outcome)
    return outcome, [r for r in valid if r.result == wanted]


# a story that is released and not gone supersedes the criteria it names (US-0101)
_CRITERION_REF = re.compile(r"^(US-\d{4}) (AC-\d+)$")
SUPERSEDING = ("planned", "in-progress", "verified", "validated")


def superseded_criteria(project: Project) -> dict:
    """(story ID, AC-n) -> the ID of the story that supersedes the criterion: a story released for
    building or further names it in `supersedes_criteria` (US-0101). Several: the first by ID."""
    cached = getattr(project, "_superseded_criteria", None)
    if cached is not None:
        return cached
    out: dict = {}
    for story in sorted(project.of_kind("story"), key=lambda s: s.id):
        if story.get("status") not in SUPERSEDING:
            continue
        for entry in story.list("supersedes_criteria"):
            m = _CRITERION_REF.match(" ".join(entry.split()))
            if m and m.group(1) != story.id:
                out.setdefault((m.group(1), m.group(2)), story.id)
    project._superseded_criteria = out
    return out


def superseded_criteria_refs(project: Project) -> List[Finding]:
    """superseded-criterion-unknown: an entry of supersedes_criteria that names no criterion of
    another story (US-0101)."""
    out = []
    stories = project.by_id("story")
    for story in project.of_kind("story"):
        for entry in story.list("supersedes_criteria"):
            m = _CRITERION_REF.match(" ".join(entry.split()))
            if not m:
                why = "is not of the form 'US-NNNN AC-n'"
            elif m.group(1) == story.id:
                why = "names a criterion of the story itself; a criterion whose content changes gets a new ID"
            elif m.group(1) not in stories:
                why = f"names {m.group(1)}, which does not exist"
            elif m.group(2) not in {ac for ac, _ in acceptance_criteria(project, stories[m.group(1)]) if ac}:
                why = f"names {m.group(2)}, which {m.group(1)} does not have"
            else:
                continue
            out.append(_f(project, 43, story, f"supersedes_criteria '{entry}' {why}"))
    return out


def superseded_story_hints(project: Project) -> List[str]:
    """criteria-superseded: every criterion of a story that is not gone is superseded; it can be
    retired (US-0101)."""
    gone = superseded_criteria(project)
    hints = []
    for story in project.of_kind("story"):
        if story.get("status") in (*GONE, "rejected"):
            continue
        acs = [ac for ac, _ in acceptance_criteria(project, story) if ac]
        by = list(dict.fromkeys(gone[(story.id, ac)] for ac in acs if (story.id, ac) in gone))
        if acs and all((story.id, ac) in gone for ac in acs):
            hints.append(f"criteria-superseded: {project.rel(story.path)}: every criterion of {story.id} is "
                         f"superseded (by {', '.join(by)}); retire it: decide retire {story.id} --by {by[0]}")
    return sorted(hints)


STORY_VERDICT = "the verdict on the story as a whole"


def acceptance_missing(project: Project, story: Artifact) -> Tuple[List[str], List[str]]:
    """(what is missing for validated, the criteria of it whose text changed since the verdict);
    superseded criteria need no proof (US-0099, US-0101).

    Each criterion is accepted by its kind (ADR-0056, US-0106 AC-3): gate proven in the gate, test
    by a passing automated result at level acceptance, person by a verdict by hand; and the story by
    one verdict of a person on the whole. A failing result in acceptance keeps a criterion of any
    kind from being accepted (AC-7). A story whose every criterion has a passing result in
    acceptance is accepted as before, those results stand for the verdict on the story (AC-5)."""
    status = criteria_status(project, story)
    sources = acceptance_sources(project, story)
    kinds = acceptance_kinds(project, story)
    needed = [ac for ac, _ in acceptance_criteria(project, story) if ac and not status[ac].get("superseded_by")]
    if needed and all(status[ac]["acceptance"] == PROVEN for ac in needed):
        return [], []   # accepted criterion by criterion, as before ADR-0056 (AC-5)
    missing = []
    for ac in needed:
        kind, state = kinds.get(ac, GATE), status[ac]
        executions = sources.get(ac, {}).get("executions", [])
        if kind == GATE:   # a failing verdict in acceptance stands against the gate (US-0106 AC-7)
            ok = state["acceptance"] != FAILED and (state["gate"] == PROVEN or state["acceptance"] == PROVEN)
        elif kind == TEST:
            ok = state["acceptance"] == PROVEN and AUTOMATED in executions
        else:
            ok = state["acceptance"] == PROVEN and MANUAL in executions
        if not ok:
            missing.append(ac)
    changed = [ac for ac in missing if status[ac]["acceptance"] == CHANGED]
    if needed and not story_verdict(project, story):
        missing.append(STORY_VERDICT)
    return missing, changed


def acceptance_state(project: Project, story: Artifact) -> dict:
    """What `query story` says about the acceptance of a story (US-0106 AC-8): per criterion the
    state in the gate and in acceptance and whether it is accepted by its kind; whether a person
    accepted the story as a whole, on either way (a verdict on the whole, or every criterion
    proven in acceptance, AC-5); and what validated still needs, from acceptance_missing."""
    status = criteria_status(project, story)
    kinds = acceptance_kinds(project, story)
    missing, _ = acceptance_missing(project, story)
    needed = [ac for ac in status if not status[ac].get("superseded_by")]
    criteria = {ac: {"gate": s["gate"], "acceptance": s["acceptance"],
                     "accepted": None if s.get("superseded_by") else ac not in missing}
                for ac, s in status.items()}
    whole = story_verdict(project, story) or (
        bool(needed) and all(status[ac]["acceptance"] == PROVEN for ac in needed))
    gaps = [{"what": "story_verdict"} if m == STORY_VERDICT else
            {"what": "criterion", "criterion": m, "kind": kinds.get(m, GATE), "gate": status[m]["gate"],
             "acceptance": status[m]["acceptance"]} for m in missing]
    return {"criteria": criteria, "accepted_as_whole": whole, "validation_missing": gaps}


def missing_text(missing: List[str], changed: List[str], what: str) -> str:
    """The words for what acceptance_missing found: the criteria, then the verdict on the story."""
    acs = [m for m in missing if m != STORY_VERDICT]
    why = f" ({', '.join(changed)}: text changed since the verdict)" if changed else ""
    parts = [f"{', '.join(acs)} {what}{why}"] if acs else []
    if STORY_VERDICT in missing:
        parts.append("no person accepted the story as a whole (a passing result by hand at level acceptance "
                     "without criterion)")
    return "; ".join(parts)


def proven_in_acceptance(project: Project, story: Artifact) -> bool:
    """The story has criteria that need a proof, and each of them is proven in acceptance."""
    gone = superseded_criteria(project)
    needed = [ac for ac, _ in acceptance_criteria(project, story) if ac and (story.id, ac) not in gone]
    return bool(needed) and not acceptance_missing(project, story)[0]


def criteria_status(project: Project, story: Artifact) -> dict:
    """AC-n -> {"gate": …, "acceptance": …}, each proven, failed or none; the gate also low
    (ADR-0041, ADR-0043, REQ-0140, REQ-0155), the acceptance also changed (US-0045).

    In the gate a criterion is proven if it has a passing result of its own or names a
    requirement, none of its results failed, every requirement it names is implemented and
    passed, and it or one of these requirements has a passing result at criterion_level or
    above; without that it is low, unless the project has no test results at all. In acceptance
    only the results at level acceptance count, and only those given for today's text."""
    reqs = project.by_id("requirement")
    passed = project.passed()
    for req in reqs.values():  # a proof by hand counts like a passing test (error 8), at no level
        if req.id not in passed and req.list("evidence") and req.get("verification"):
            passed[req.id] = True
    required = GATE_LEVELS.index(project.criterion_level())

    def high(level) -> bool:
        return level in GATE_LEVELS and GATE_LEVELS.index(level) >= required

    high_reqs = {r.req for r in project.results if r.in_gate and r.result == "passed" and high(r.level)}
    own: dict = {}
    accepted: dict = {}
    own_high = set()
    for r in project.acceptance:
        if r.story == story.id and r.criterion:
            if r.in_gate:
                own.setdefault(r.criterion, []).append(r.result)
            else:
                accepted.setdefault(r.criterion, []).append(r)
            if r.in_gate and r.result == "passed" and high(r.level):
                own_high.add(r.criterion)
    out = {}
    for ac, text in acceptance_criteria(project, story):
        if not ac:
            continue
        gate = _outcome(own.get(ac, []))
        refs = _REQ_REF.findall(text)
        if refs and gate != FAILED:
            states = [passed.get(ref) for ref in refs]
            if any(state is False for state in states):
                gate = FAILED
            elif all(state and reqs.get(ref) is not None and reqs[ref].get("status") == "implemented"
                     for ref, state in zip(refs, states)):
                gate = PROVEN
            else:
                gate = NO_TEST
        # a project without test results knows no levels; there a proof by hand counts as before
        if gate == PROVEN and project.tests_loaded and ac not in own_high and not any(ref in high_reqs for ref in refs):
            gate = LOW
        out[ac] = {"gate": gate, "acceptance": _in_acceptance(accepted.get(ac, []), text)[0]}
        by = superseded_criteria(project).get((story.id, ac))
        if by:
            out[ac]["superseded_by"] = by   # needs no proof (US-0101)
    return out


def acceptance_sources(project: Project, story: Artifact) -> dict:
    """AC-n -> {"executions": …, "deciding": …} for the outcome in acceptance: how the results that
    make it came about, manual first (US-0051), and the result that decides the cell (US-0044).
    Red: the failed results; proven: the passed ones; changed: those given for another text
    (US-0045); without test: none."""
    accepted: dict = {}  # AC-n -> [(position, result)] at level acceptance, in the order read
    for i, r in enumerate(project.acceptance):
        if r.story == story.id and r.criterion and not r.in_gate:
            accepted.setdefault(r.criterion, []).append((i, r))
    texts = {ac: text for ac, text in acceptance_criteria(project, story) if ac}
    out = {}
    for ac, entries in accepted.items():
        if ac not in texts:
            continue  # reported as error 10
        _, making = _in_acceptance([r for _, r in entries], texts[ac])
        shown = [(i, r) for i, r in entries if any(r is m for m in making)]
        out[ac] = {"executions": [e for e in (MANUAL, AUTOMATED) if any(r.execution == e for _, r in shown)],
                   "deciding": _deciding(shown)}
    return out


_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _newest(entry: tuple) -> tuple:
    """Sort key for "newest": the last date (YYYY-MM-DD) in the name of the protocol in the field
    test, then the position in the order the results were read (US-0044)."""
    position, result = entry
    dates = _DATE.findall(result.test.replace("\\", "/").rsplit("/", 1)[-1])
    return (dates[-1] if dates else "", position)


def _deciding(shown: List[tuple]):
    """The result that decides the acceptance cell: of the shown ones (all red, or all passed) the
    newest manual one, else the newest automated one (US-0044 AC-3)."""
    manual = [e for e in shown if e[1].execution == MANUAL]
    pool = manual or shown
    return max(pool, key=_newest)[1] if pool else None


def manual_execution(project: Project) -> List[Finding]:
    """manual-below-acceptance: a manual result at a level other than acceptance (US-0051); a proof
    by hand counts at no level of the gate (ADR-0043)."""
    out = []
    for r in [*project.results, *project.acceptance]:
        if r.execution == MANUAL and r.level != ACCEPTANCE:
            what = r.req if hasattr(r, "req") else f"{r.story} {r.criterion}" if r.criterion else r.story
            where = f"level {r.level}" if r.level else "no level, which counts in the gate"
            out.append(Finding(36, r.path, f"manual result for {what} ('{r.test}') at {where}; "
                                           f"a manual result is permitted only at level {ACCEPTANCE}"))
    return out


# where the levels are set, named with every low criterion (US-0060 AC-2)
LEVEL_FIELDS = ("the level of a test is set by 'test_levels' in the profile, the level a criterion "
                "requires by 'criterion_level'")


def passing_level(project: Project, story: Artifact, ac: str, text: str) -> str:
    """The highest level at which the criterion, or a requirement it names, has a passing result in
    the gate, said as part of a finding (US-0060 AC-1)."""
    refs = set(_REQ_REF.findall(text))
    levels = [r.level for r in project.acceptance
              if r.story == story.id and r.criterion == ac and r.in_gate and r.result == "passed"]
    levels += [r.level for r in project.results if r.req in refs and r.in_gate and r.result == "passed"]
    known = [lv for lv in levels if lv in GATE_LEVELS]
    if known:
        return f"its highest passing test is at level {max(known, key=GATE_LEVELS.index)}"
    return "its passing tests have no level" if levels else "it has no passing test with a level"


# what a criterion reached, for the level next to the status (US-0065): no passing test, passing
# tests without a level, then the levels of the gate
REACHED = ("none", "unleveled", *GATE_LEVELS)


def reached_levels(project: Project, story: Artifact) -> List[int]:
    """For every acceptance criterion of the story, the index in REACHED of the highest level at
    which it, or a requirement it names, has a passing result in the gate."""
    out = []
    for ac, text in acceptance_criteria(project, story):
        if not ac:
            continue
        refs = set(_REQ_REF.findall(text))
        levels = [r.level for r in project.acceptance
                  if r.story == story.id and r.criterion == ac and r.in_gate and r.result == "passed"]
        levels += [r.level for r in project.results if r.req in refs and r.in_gate and r.result == "passed"]
        known = [REACHED.index(lv) for lv in levels if lv in GATE_LEVELS]
        out.append(max(known) if known else 1 if levels else 0)
    return out


def cells_ahead(project: Project) -> List[Finding]:
    """cell-ahead-of-results: a cell in gate or acceptance shows proven, but the fresh test results do
    not prove the criterion, as when render left it after a partial run or a test was removed (US-0084).
    Not with stale results or without any: they say nothing about the working tree."""
    if not project.tests_loaded or project.results_stale:
        return []
    proven = TEXTS.get(project.language, TEXTS["en"])["crit.proven"]
    out = []
    for story in project.of_kind("story"):
        status = criteria_status(project, story)
        for ac, written in criteria.current_cells(story.body, project.language).items():
            state = status.get(ac)
            if state is None or state.get("superseded_by"):
                continue
            columns = []
            if written[:1] == [proven] and state["gate"] != PROVEN:
                columns.append(("gate", state["gate"]))
            if len(written) > 1 and written[1].startswith(proven) and state["acceptance"] != PROVEN:
                columns.append(("acceptance", state["acceptance"]))
            for column, says in columns:
                out.append(_f(project, 40, story, f"{ac} shows proven in the column {column}, but the test results "
                                                  f"say {says}; after a complete test run, run 'render --complete'"))
    return out


def criteria_proven(project: Project) -> List[Finding]:
    """criterion-not-proven: a verified or validated story with a criterion that is not proven
    in the gate (REQ-0141). Open questions are reported by verified-with-open-question."""
    out = []
    for story in project.of_kind("story"):
        if story.get("status") not in STORY_DONE:
            continue
        status = criteria_status(project, story)
        for ac, text in acceptance_criteria(project, story):
            if ac and not text.startswith("UNKNOWN") and status[ac]["gate"] != PROVEN \
                    and not status[ac].get("superseded_by"):
                gate = status[ac]["gate"]
                why = ("a test failed" if gate == FAILED
                       else f"it has no passing test at level {project.criterion_level()}, neither its own nor "
                            f"at a requirement it names; {passing_level(project, story, ac, text)}; "
                            f"{LEVEL_FIELDS}" if gate == LOW
                       else "it has no passing test")
                out.append(_f(project, 34, story, f"story is {story.get('status')}, but {ac} is not proven "
                                                  f"in the gate: {why}"))
    return out


def model_version(project: Project) -> List[Finding]:
    """model-not-migrated, model-too-new: the model recorded in the profile is not the checker's
    (ADR-0037, REQ-0099, REQ-0109)."""
    from .migrate import parse_version
    recorded = project.profile.get("model")
    have, own = parse_version(recorded), parse_version(model.version())
    profile_rel = project.rel(project.config / "PROFILE.md")
    if have < own:
        what = f"model {recorded}" if recorded else "no model version"
        return [Finding(32, profile_rel, f"the profile records {what}, this checker has model {model.version()}; "
                                         f"run 'migrate' (first with --dry-run)")]
    if have > own:
        return [Finding(28, profile_rel, f"the profile records model {recorded}, newer than this checker's "
                                         f"model {model.version()}; install a newer spine")]
    return []


def spoke_models(project: Project) -> List[Finding]:
    """spoke-model-mismatch: a spoke manifest names model versions that exclude the project's."""
    version = model.version()
    return [Finding(27, project.rel(s.path), f"spoke {s.name} works with model versions '{s.model}', "
                                             f"the project has model {version}")
            for s in project.spokes if not spokes.accepts(s.model, version)]


def superseded_references(project: Project) -> List[Finding]:
    """story-names-superseded: a story still in work names a superseded or rejected requirement,
    here or in a neighbour."""
    out = []
    for story in project.of_kind("story"):
        if story.get("status") in (*STORY_DONE, "superseded", "retired"):
            continue
        named = list(story.list("requirements"))
        named += [ref for _, text in acceptance_criteria(project, story) for ref in _REQ_REF.findall(text)]
        for ref in dict.fromkeys(named):
            r = neighbours.lookup(project, ref, "requirement")
            if r is None or r.get("status") not in ("superseded", "rejected"):
                continue
            successor = ", ".join(r.list("superseded_by")) or "no successor"
            out.append(_f(project, 21, story, f"story is {story.get('status')}, but names {ref}, which is "
                                              f"{r.get('status')} ({successor})"))
    return out


def open_question_done(project: Project) -> List[Finding]:
    """verified-with-open-question: a verified or validated story has an open question."""
    out = []
    for story in project.of_kind("story"):
        if story.get("status") not in STORY_DONE:
            continue
        gone = superseded_criteria(project)
        open_ = [ac for ac, text in acceptance_criteria(project, story)
                 if ac and text.startswith("UNKNOWN") and (story.id, ac) not in gone]
        if open_:
            out.append(_f(project, 22, story, f"story is {story.get('status')}, but {', '.join(open_)} "
                                              f"is still an open question"))
    return out


def closed_risk_without_story(project: Project) -> List[Finding]:
    """risk-closed-without-story: a risk is closed, but no story addresses it."""
    addressed = {r for s in project.of_kind("story") for r in s.list("addresses")}
    return [_f(project, 24, risk, "risk is closed, but no story names it in 'addresses'; a risk that "
                                  "applies no longer without being fixed is accepted or superseded")
            for risk in project.of_kind("risk") if risk.get("status") == "closed" and risk.id not in addressed]


def _fm(text: Optional[str]) -> Optional[dict]:
    if text is None:
        return None
    try:
        data, _ = frontmatter.parse(text)
    except frontmatter.FrontMatterError:
        return None
    return data or {}


def _kind_of(path: str) -> Optional[str]:
    folder = path.rsplit("/", 1)[0]
    return next((k for k, f in model.folders().items() if folder == f"docs/{f}"), None)


def _since_main(project: Project):
    """(main branch, base commit, changes of docs/ since then) or None."""
    if not repo.is_repository(project.root):
        return None
    branch = repo.main_branch(project.root, project.profile)
    base = repo.merge_base(project.root, branch) if branch else None
    if base is None:
        return None
    return branch, base, repo.changes_since(project.root, base, "docs")


def spoke_scope(project: Project) -> List[Finding]:
    """spoke-out-of-scope: a commit with the trailer Spoke changes something outside the write
    scope in that spoke's manifest, or names a spoke without a manifest (ADR-0036)."""
    since = _since_main(project)
    if since is None:
        return []
    _, _, commits = since
    manifests = {s.name: s for s in project.spokes}
    wanted = []
    for sha, spoke, changes in commits:
        if spoke:
            wanted += [(f"{sha}^", p) for st, p in changes if st.startswith("M")] + [(sha, p) for st, p in changes if st[:1] in "AM"]
    content = repo.blobs(project.root, wanted)
    out = []
    for sha, spoke, changes in commits:
        if not spoke:
            continue
        manifest = manifests.get(spoke)
        if manifest is None:
            out.append(Finding(30, ".", f"commit {sha[:7]} carries 'Spoke: {spoke}', but no manifest "
                                        f".spine/spokes/{spoke}.yaml exists"))
            continue
        writes = manifest.writes
        for status, path in changes:
            kind = _kind_of(path)
            if kind is None or not path.endswith(".md") or path.endswith("README.md"):
                continue
            name = path.rsplit("/", 1)[1][:-3]
            where = f"commit {sha[:7]} (Spoke: {spoke})"
            if status.startswith("A"):
                prefix = name.split("-", 1)[0]
                if prefix not in writes.get("create", {}).get(kind, []):
                    out.append(Finding(30, path, f"{where} creates {name}, but {spoke} may not create a {kind} "
                                                 f"with the prefix {prefix}"))
            elif status.startswith("D"):
                out.append(Finding(30, path, f"{where} deletes {name}; no spoke may delete artifacts"))
            elif status.startswith("M"):
                before, after = _fm(content.get((f"{sha}^", path))), _fm(content.get((sha, path)))
                if before is None or after is None:
                    continue
                changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
                fields = [k for k in changed if k not in writes.get("fields", {}).get(kind, [])]
                if fields:
                    out.append(Finding(30, path, f"{where} changes {', '.join(fields)} of {name}, outside "
                                                 f"the fields {spoke} may change"))
                new = str(after.get("status")) if "status" in changed else None
                if new and new not in writes.get("status", {}).get(kind, []):
                    out.append(Finding(30, path, f"{where} sets {name} to {new}, a status {spoke} may not set"))
                out += _text_changes(project, kind, path, name, where, spoke, writes,
                                     content.get((f"{sha}^", path)), content.get((sha, path)))
                if kind == "story" and spoke == "implementation":
                    out += _kinds_lowered(path, name, where, before, after)
    return out


# the text of the specification a spoke may change only where its manifest says so under
# writes.text (implementation US-0042): the rows of the acceptance criteria of a story and the
# text of an ADR; the statement of a requirement is a field and is checked with the fields
_TEXT_PARTS = {"story": "criteria", "adr": "body"}
_HEADED_REGION = re.compile(r"(?:^#{1,6}[ \t][^\n]*\n\s*)?<!-- generated:[^>]*-->.*?<!-- /generated -->", re.S | re.M)


def _body(text: Optional[str]) -> str:
    try:
        return frontmatter.parse(text or "")[1]
    except frontmatter.FrontMatterError:
        return ""


def _criteria_texts(body: str, language: str) -> dict:
    """AC-n -> the words of its text: without the cells render writes and without Refined by."""
    out = {}
    for item in _items(body, language):
        m = _AC_ID.match(item)
        ident, text = (m.group(1), item[m.end():]) if m else (None, item)
        out[ident or text] = " ".join(criteria.split_refs(text)[0].split())
    return out


def _adr_text(body: str) -> str:
    """The text of an ADR outside the regions render writes (and the heading render puts above a
    region it adds), whitespace collapsed."""
    return " ".join(_HEADED_REGION.sub(" ", body).split())


def _text_changes(project: Project, kind: str, path: str, name: str, where: str, spoke: str, writes: dict,
                  before: Optional[str], after: Optional[str]) -> List[Finding]:
    part = _TEXT_PARTS.get(kind)
    if part is None or before is None or after is None or part in writes.get("text", {}).get(kind, []):
        return []
    if kind == "story":
        old, new = _criteria_texts(_body(before), project.language), _criteria_texts(_body(after), project.language)
        changed = [ac for ac in dict.fromkeys([*old, *new]) if old.get(ac) != new.get(ac)]
        if changed:
            return [Finding(30, path, f"{where} changes the text of {', '.join(changed)} of {name}; {spoke} may not "
                                      f"change the acceptance criteria of a story")]
    elif _adr_text(_body(before)) != _adr_text(_body(after)):
        return [Finding(30, path, f"{where} changes the text of {name}; {spoke} may not change the text of an ADR")]
    return []


_KIND_RANK = {GATE: 0, TEST: 1, PERSON: 2}


def _kinds_of(fm: dict) -> dict:
    out = {}
    for name, kind in _KIND_FIELDS:
        value = fm.get(name) or []
        for ac in (value if isinstance(value, list) else [value]):
            if _KIND_RANK[kind] > _KIND_RANK.get(out.get(str(ac).strip()), -1):
                out[str(ac).strip()] = kind
    return out


def _kinds_lowered(path: str, name: str, where: str, before: dict, after: dict) -> List[Finding]:
    """spoke-out-of-scope: the build lowers the kind of acceptance of a criterion; it may only raise
    it (ADR-0056, US-0106 AC-4): gate < test < person."""
    old, new = _kinds_of(before), _kinds_of(after)
    lowered = [f"{ac} from {kind} to {new.get(ac, GATE)}" for ac, kind in old.items()
               if _KIND_RANK[new.get(ac, GATE)] < _KIND_RANK[kind]]
    if not lowered:
        return []
    return [Finding(30, path, f"{where} lowers the kind of acceptance of {name}: {', '.join(lowered)}; a build may "
                              f"only raise it, lowering it is the person's decision (ADR-0056)")]


def reserved_statuses(project: Project) -> List[Finding]:
    """reserved-status: a status that the model reserves for a spoke was set by a commit without
    that spoke's trailer, or in the working tree, and there is no proof by hand (ADR-0036). A step
    sets a status when none of its parents has it: a merge that brings a story accepted on the main
    branch into the branch sets nothing, pending or committed (US-0085 AC-5)."""
    since = _since_main(project)
    if since is None:
        return []
    spokes_by_commit = {f"in commit {sha[:7]}": spoke for sha, spoke, _ in since[2]}
    out = []
    kinds = tuple(kind for kind in model.folders() if model.reserved(kind))
    for a, steps in _history(project, kinds).values():
        if a.list("evidence") and a.get("verification"):
            continue  # accepted by hand
        if a.kind == "story" and a.get("status") == "validated" and proven_in_acceptance(project, a):
            continue  # every criterion proven in acceptance: the person's decision (US-0099)
        reserved = model.reserved(a.kind)
        for text, where, parents in steps:
            status = str(a.get("status")) if where == "in the working tree" else _status(text)
            spoke = spokes_by_commit.get(where, "")
            if (status not in reserved or spoke in reserved[status]
                    or status in [before for before, _ in _parent_statuses(parents)]):
                continue
            by = f" (Spoke: {spoke})" if spoke else ""
            out.append(_f(project, 31, a, f"{a.id} set to {status} {where}{by}; only {', '.join(reserved[status])} "
                                          f"may set it, or a person who accepted it by hand: then evidence names the proof "
                                          f"of the acceptance (such as a protocol) and verification how and by whom "
                                          f"it was accepted"))
    return out


# a prerequisite is done when it is built and proven; started stories wait on the others (ADR-0053)
DONE = ("verified", "validated")
GONE = ("superseded", "retired")
STARTED = ("planned", "in-progress", "verified", "validated")


def prerequisites(project: Project, story: Artifact, stories: Optional[dict] = None) -> List[Tuple[str, Optional[str]]]:
    """(reference, status or None if it cannot be read) of every story in `depends_on`; local ones
    from `stories` (default: the project's), those of a neighbour from its working tree (ADR-0053)."""
    stories = project.by_id("story") if stories is None else stories
    out = []
    for ref in story.list("depends_on"):
        ref = str(ref)
        target = neighbours.lookup(project, ref, "story") if neighbours.split(ref) else stories.get(ref)
        out.append((ref, str(target.get("status")) if target is not None and target.get("status") else None))
    return out


def waiting_on(prereqs: List[Tuple[str, Optional[str]]]) -> List[str]:
    """The prerequisites a story waits on: neither verified nor validated, or unreadable."""
    return [ref for ref, status in prereqs if status not in DONE]


def prerequisite_hints(project: Project) -> List[str]:
    """Hints, not errors, each starting with its fixed key (ADR-0053, US-0082 AC-3, AC-4):
    prerequisite-open, a started story waits on a story not yet built; prerequisite-gone, a story
    names a superseded or retired story in depends_on."""
    hints = []
    for story in project.of_kind("story"):
        status = str(story.get("status"))
        if status in GONE:
            continue
        for ref, state in prerequisites(project, story):
            if state in GONE:
                hints.append(f"prerequisite-gone: {project.rel(story.path)}: {story.id} depends on {ref}, "
                             f"which is {state}; update depends_on")
            elif status in STARTED and state is not None and state not in DONE:
                hints.append(f"prerequisite-open: {project.rel(story.path)}: {story.id} is {status}, "
                             f"but its prerequisite {ref} is {state}")
    return sorted(hints)


def assumptions(project: Project) -> List[Finding]:
    """Errors 41 and 42 (hub US-0089): an assumption that does not follow the form or names a
    criterion the story does not have; any assumption while the profile does not set
    build_assumptions (specification ADR-0039)."""
    allowed = assumptions_allowed(project)
    out = []
    for story in project.of_kind("story"):
        found, malformed = assumption_lines.read(story.body)
        criteria_ids = {ac for ac, _ in acceptance_criteria(project, story) if ac}
        for _, line in malformed:
            out.append(_f(project, 41, story, f"the line '{line}' under assumptions does not follow the form "
                                              f"'- AC-n (build, open): sentence' or '- AC-n (build): sentence'"))
        for a in found:
            if a.criterion not in criteria_ids:
                out.append(_f(project, 41, story, f"an assumption names {a.criterion}, which the story does not have"))
        if (found or malformed) and not allowed:
            out.append(_f(project, 42, story, f"the story has assumptions, but the profile does not set "
                                              f"'build_assumptions: true'"))
    return out


def assumptions_allowed(project: Project) -> bool:
    """The profile switches the mode on (specification ADR-0039); front matter values are text."""
    return str(project.profile.get("build_assumptions")).lower() == "true"


def accept_before_merge(project: Project) -> bool:
    """The profile wants a story accepted on its branch before the merge (US-0107)."""
    return str(project.profile.get("accept_before_merge")).lower() == "true"


def full_build_before_merge(project: Project) -> bool:
    """The profile wants stories accepted before the full build, which then runs before the merge (US-0108)."""
    return accept_before_merge(project) and str(project.profile.get(FULL_BUILD)).lower() == "true"


def failed_tests(project: Project) -> List[str]:
    """What a red test of the gate names: a requirement, or a story with its criterion (US-0108)."""
    found = [r.req for r in project.results if r.in_gate and r.result == "failed"]
    found += [f"{r.story} {r.criterion}" if r.criterion else r.story
              for r in project.acceptance if r.in_gate and r.result == "failed"]
    return sorted(dict.fromkeys(found))


def for_lack_of_results(project: Project, story: Artifact, finding: Finding) -> bool:
    """The finding says only that the tests of another story or requirement did not run, as after a
    partial run (US-0108 AC-5): errors 8, 26, 34 and 40, never at `story` or what it names, and
    never where a test failed or a person's or an acceptance test's verdict is missing."""
    if finding.code not in (8, 26, 34, 40):
        return False
    other = next((a for a in project.artifacts if project.rel(a.path) == finding.path), None)
    own = {story.id, *story.list("requirements")}
    own |= {ref for _, text in acceptance_criteria(project, story) for ref in _REQ_REF.findall(text)}
    if other is None or other.id in own:
        return False
    if other.kind == "requirement":
        return other.id not in project.passed()
    states = criteria_status(project, other)
    if any(FAILED in (s["gate"], s["acceptance"]) for s in states.values()):
        return False
    kinds = acceptance_kinds(project, other)
    return finding.code != 26 or all(m != STORY_VERDICT and kinds.get(m) == GATE
                                     for m in acceptance_missing(project, other)[0])


def open_assumptions(project: Project) -> List[Tuple[Artifact, object]]:
    """(story, assumption) for every open assumption (hub US-0089)."""
    return [(story, a) for story in project.of_kind("story") for a in assumption_lines.read(story.body)[0] if a.open]


def assumption_hints(project: Project) -> List[str]:
    """Hints, not errors, with the fixed key assumption-open (hub US-0089 AC-3)."""
    return sorted(f"assumption-open: {project.rel(story.path)}: {story.id} {a.criterion}: {a.text}"
                  for story, a in open_assumptions(project))


def dependency_cycles(project: Project) -> List[Finding]:
    """Error 39: a story names itself in depends_on, or depends_on forms a cycle (ADR-0053).
    Each cycle is reported once, at the story with the lowest ID, starting there."""
    stories = project.by_id("story")
    edges = {sid: [str(r) for r in a.list("depends_on") if str(r) in stories] for sid, a in stories.items()}
    cycles = set()
    out = []
    state = {}  # absent: not seen; 1: on the current path; 2: done. Linear, every edge once.
    path: List[str] = []

    def visit(node: str) -> None:
        state[node] = 1
        path.append(node)
        for nxt in edges.get(node, []):
            if state.get(nxt) == 1:
                cycle = path[path.index(nxt):]
                start = cycle.index(min(cycle))
                key = tuple(cycle[start:] + cycle[:start])
                if key not in cycles:
                    cycles.add(key)
                    ring = " → ".join(key + (key[0],))
                    out.append(_f(project, 39, stories[key[0]], f"depends_on forms a cycle: {ring}"))
            elif nxt not in state:
                visit(nxt)
        path.pop()
        state[node] = 2

    for sid in sorted(edges):
        if sid not in state:
            visit(sid)
    return out


# --- requirements per epic (hub ADR-0054, US-0102) ------------------------------------------------

REQ_GONE = ("superseded", "rejected")


def owning_stories(artifacts: List[Artifact], req_id: str) -> List[Artifact]:
    """The stories that list the requirement in `requirements`: the stories it belongs to."""
    return [s for s in artifacts if s.kind == "story" and req_id in s.list("requirements")]


def naming_stories(project: Project, artifacts: List[Artifact], req_id: str) -> List[Artifact]:
    """The stories that list the requirement or name it in one of their criteria (US-0102 AC-4)."""
    out = []
    for s in artifacts:
        if s.kind != "story":
            continue
        if req_id in s.list("requirements") or any(
                req_id in _REQ_REF.findall(text) for _, text in acceptance_criteria(project, s)):
            out.append(s)
    return out


def requirement_epic(artifacts: List[Artifact], req: Artifact) -> Optional[str]:
    """The epic of a requirement: its field `epic`, else the epic of the first story it belongs to."""
    if req.get("epic"):
        return str(req.get("epic"))
    owners = sorted(owning_stories(artifacts, req.id), key=lambda s: s.id or "")
    return str(owners[0].get("epic")) if owners and owners[0].get("epic") else None


def epic_requirements(artifacts: List[Artifact], epic_id: str) -> List[Artifact]:
    """The valid requirements of an epic, neither superseded nor rejected (US-0102 AC-3)."""
    return sorted((r for r in artifacts if r.kind == "requirement" and r.get("status") not in REQ_GONE
                   and (r.get("epic") == epic_id or (not r.get("epic") and any(
                       s.get("epic") == epic_id for s in owning_stories(artifacts, r.id))))),
                  key=lambda r: r.id or "")


def requirement_homes(project: Project) -> List[Finding]:
    """requirement-epic-mismatch (44): a requirement names an epic, but a story of another epic
    lists it in `requirements` (hub US-0102 AC-2)."""
    out = []
    for req in project.of_kind("requirement"):
        epic = req.get("epic")
        if not epic or req.get("status") in REQ_GONE:
            continue
        for s in owning_stories(project.artifacts, req.id):
            if s.get("epic") and str(s.get("epic")) != str(epic):
                out.append(_f(project, 44, req, f"requirement names epic {epic}, but {s.id} of epic "
                                                f"{s.get('epic')} lists it in 'requirements'"))
    return out


def home_hints(project: Project) -> List[str]:
    """Hints, not errors, with the fixed key requirement-without-home (hub US-0102 AC-1): a valid
    requirement names no epic, and no story names it. A hint, because a requirement on its own,
    such as a quality, is allowed (STANDARD 3.4)."""
    return sorted(f"requirement-without-home: {project.rel(r.path)}: {r.id} names no epic, and no story "
                  f"names it; give it the field 'epic' or name it in a story"
                  for r in project.of_kind("requirement")
                  if r.get("status") not in REQ_GONE and not r.get("epic")
                  and not naming_stories(project, project.artifacts, r.id))


def criteria_need_requirements(project: Project) -> bool:
    """The profile switches the duty on (hub US-0102 AC-6); front matter values are text."""
    return str(project.profile.get("criteria_need_requirements")).lower() == "true"


def criteria_requirements(project: Project) -> List[Finding]:
    """criterion-without-requirement (45): with `criteria_need_requirements: true`, a criterion of a
    story on planned or in-progress names no requirement; superseded criteria are exempt."""
    if not criteria_need_requirements(project):
        return []
    gone = superseded_criteria(project)
    out = []
    for story in project.of_kind("story"):
        if story.get("status") not in ("planned", "in-progress"):
            continue
        for ac, text in acceptance_criteria(project, story):
            if ac and (story.id, ac) not in gone and not _REQ_REF.findall(text):
                out.append(_f(project, 45, story, f"{ac} names no requirement in Refined by, but the "
                                                  f"profile sets 'criteria_need_requirements: true'"))
    return out


def statement_hints(project: Project) -> List[str]:
    """Hints, not errors, with the fixed key statement-pattern (hub US-0105 AC-2): the statement of
    a valid requirement follows no EARS pattern of the statement language. Languages without
    patterns are not checked."""
    from . import ears
    lang = ears.language(project.profile)
    return sorted(f"statement-pattern: {project.rel(r.path)}: {r.id} follows no EARS pattern in '{lang}' "
                  f"(STANDARD 3.4)"
                  for r in project.of_kind("requirement")
                  if r.get("status") not in REQ_GONE and r.get("statement")
                  and ears.follows(str(r.get("statement")), lang) is False)
