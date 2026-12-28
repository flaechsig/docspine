"""Loading a project: profile, artifacts and test results."""

from __future__ import annotations

import fnmatch
import json
import os
import re
import time
import xml.etree.ElementTree as ElementTree
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import agents, frontmatter, model, rules, spokes


SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__"}
RESULTS_FILE = "req-results.json"
CONFIG = ".spine"  # configuration: STANDARD.md, PROFILE.md, the checker (hub ADR-0038)
LEGACY_CONFIG = ".docspine"  # the folder of docspine up to 0.24; spine-update moves it (REQ-0122)
# the test levels a result may name (ADR-0041, REQ-0137); a result without one counts in the gate
LEVELS = ("component", "integration", "system", "acceptance")
ACCEPTANCE = "acceptance"
# where acceptance writes its protocols; a result there without a level is acceptance (REQ-0138)
ACCEPTANCE_RUNS = "acceptance/runs/"
# what an acceptance leaves behind: evidence, nothing the tests of the gate run against (US-0078 AC-5)
ACCEPTANCE_RECORDS = (ACCEPTANCE_RUNS, "acceptance/protocols/")
# the levels in the gate, lowest first; an acceptance criterion needs a passing result at
# criterion_level or above (ADR-0043, REQ-0155)
GATE_LEVELS = ("component", "integration", "system")
SYSTEM = "system"
# how a result came about (US-0051, acceptance ADR-0022); without the field a result is automated
EXECUTIONS = ("automated", "manual")
AUTOMATED, MANUAL = EXECUTIONS


@dataclass
class Finding:
    code: int
    path: str
    message: str

    def __str__(self) -> str:
        return f"{self.path}: {rules.label(self.code)}: {self.message}"


@dataclass
class Artifact:
    kind: str
    path: Path
    fm: dict
    body: str

    @property
    def id(self) -> Optional[str]:
        value = self.fm.get("id")
        return str(value) if value is not None else None

    def get(self, key: str, default=None):
        value = self.fm.get(key, default)
        return default if value is None else value

    def list(self, key: str) -> List[str]:
        value = self.fm.get(key)
        if value is None:
            return []
        if isinstance(value, list):
            return [str(v) for v in value]
        return [str(value)]


@dataclass
class Result:
    req: str
    result: str
    test: str
    path: str
    level: Optional[str] = None  # ADR-0041; None counts in the gate
    execution: str = AUTOMATED  # US-0051; manual only at level acceptance (manual-below-acceptance)

    @property
    def in_gate(self) -> bool:
        return self.level != ACCEPTANCE


@dataclass
class AcceptanceResult:
    """A test case named after a story, counted only for the story and its criterion: in the gate
    or, at level acceptance, for the acceptance (ADR-0041)."""
    story: str
    result: str
    test: str
    path: str
    criterion: Optional[str] = None  # AC-n of the story, if the test names one (ADR-0031)
    level: Optional[str] = None
    execution: str = AUTOMATED  # US-0051
    # the fingerprint of the criterion's text the result was given for (US-0045); None counts as before
    criterion_hash: Optional[str] = None

    @property
    def in_gate(self) -> bool:
        return self.level != ACCEPTANCE


@dataclass
class Project:
    root: Path
    profile: dict
    artifacts: List[Artifact] = field(default_factory=list)
    results: List[Result] = field(default_factory=list)
    acceptance: List[AcceptanceResult] = field(default_factory=list)
    findings: List[Finding] = field(default_factory=list)
    # hints that are no error: a test name that looks like an ID but is not read as one (US-0062)
    warnings: List[str] = field(default_factory=list)
    spokes: list = field(default_factory=list)  # spoke manifests (spokes.Spoke)
    config_folder: str = CONFIG  # LEGACY_CONFIG while the project still has the old layout
    tests_loaded: bool = False  # test results were read (render keeps the criteria overview otherwise)
    results_stale: bool = False  # the test results are older than the working tree (US-0078)
    complete: bool = False  # render --complete: the results are complete, cells may go down (US-0084)
    held: Dict[tuple, bool] = field(default_factory=dict)  # (story, AC-n, column) render left at proven
    result_files: List[Path] = field(default_factory=list)  # the files the test results came from (US-0078)
    neighbour_cache: dict = field(default_factory=dict, repr=False)  # name -> Project or None (neighbours)
    memo: dict = field(default_factory=dict, repr=False)  # results several checks share (check._resets)

    @property
    def docs(self) -> Path:
        return self.root / "docs"

    @property
    def config(self) -> Path:
        return self.root / self.config_folder

    @property
    def language(self) -> str:
        return str(self.profile.get("language") or "en")

    def rel(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    def of_kind(self, kind: str) -> List[Artifact]:
        return [a for a in self.artifacts if a.kind == kind]

    def by_id(self, kind: Optional[str] = None) -> Dict[str, Artifact]:
        return {a.id: a for a in self.artifacts if a.id and (kind is None or a.kind == kind)}

    def level_for(self, name: str) -> Optional[str]:
        """The level test_levels in the profile gives a test: the first pattern, in profile order,
        that matches the class name of a JUnit test or the field test of a result in a
        req-results.json (REQ-0160); None if none matches or the field is not a valid map."""
        levels = self.profile.get("test_levels")
        if not isinstance(levels, dict):
            return None
        for level, patterns in levels.items():
            if level in GATE_LEVELS and isinstance(patterns, list):
                if any(fnmatch.fnmatchcase(name, str(p)) for p in patterns):
                    return level
        return None

    def criterion_level(self) -> str:
        """The level an acceptance criterion must be proven at (REQ-0155); system by default."""
        level = self.profile.get("criterion_level")
        return level if level in GATE_LEVELS else SYSTEM

    def passed(self) -> Dict[str, bool]:
        """Requirement ID -> passed (at least one passed and none failed)."""
        outcome: Dict[str, List[str]] = {}
        for r in self.results:
            if r.in_gate:  # an acceptance result never proves a requirement (ADR-0041)
                outcome.setdefault(r.req, []).append(r.result)
        return {req: ("passed" in res and "failed" not in res) for req, res in outcome.items()}


class ProjectError(Exception):
    pass


def load(root: Path, with_tests: bool = True) -> Project:
    """Load profile and artifacts; with_tests=False skips test results and reports."""
    root = root.resolve()
    profile_path = root / CONFIG / "PROFILE.md"
    legacy = not profile_path.is_file() and (root / LEGACY_CONFIG / "PROFILE.md").is_file()
    if legacy:
        profile_path = root / LEGACY_CONFIG / "PROFILE.md"
    elif not profile_path.is_file():
        raise ProjectError(f"no {CONFIG}/PROFILE.md below {root}; run spine-init to set up the documentation")
    project = Project(root=root, profile={}, config_folder=LEGACY_CONFIG if legacy else CONFIG)
    if legacy:
        # REQ-0121: say what to do instead of stopping at "no profile"
        project.findings.append(Finding(33, f"{LEGACY_CONFIG}/PROFILE.md",
                                        f"the project still has the layout of docspine ({LEGACY_CONFIG}/); "
                                        f"run spine-update, it moves it to {CONFIG}/"))
    try:
        profile, _ = frontmatter.parse(profile_path.read_text(encoding="utf-8"))
    except frontmatter.FrontMatterError as exc:
        project.findings.append(Finding(1, project.rel(profile_path), str(exc)))
        profile = None
    project.profile = profile or {}

    try:
        project.spokes = spokes.load(project.root)
    except spokes.ManifestError as exc:
        project.findings.append(Finding(1, str(spokes.FOLDER), str(exc)))

    for kind, folder in model.folders().items():
        directory = project.docs / folder
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.md")):
            if path.name == "README.md":
                continue
            try:
                fm, body = frontmatter.parse(path.read_text(encoding="utf-8"))
            except frontmatter.FrontMatterError as exc:
                project.findings.append(Finding(1, project.rel(path), str(exc)))
                continue
            if fm is None:
                project.findings.append(Finding(1, project.rel(path), "front matter missing"))
                continue
            project.artifacts.append(Artifact(kind, path, fm, body))

    if with_tests:
        for path in _find_results(root):
            _load_results(project, path)
        _load_test_reports(project)
        project.tests_loaded = bool(project.results or project.acceptance)
    region = agents.missing(root)
    if region:
        project.warnings.append(region)
    return project


def artifacts_at(project: Project, ref: str) -> List[Artifact]:
    """The artifacts as committed on `ref`, a commit, branch or tag (hub ADR-0051, US-0076); an
    artifact whose front matter cannot be read is left out, as check reports it in the working tree."""
    from . import repo
    wanted = []
    for kind, folder in model.folders().items():
        for name in repo.names_on(project.root, ref, f"docs/{folder}"):
            if name.endswith(".md") and name != "README.md":
                wanted.append((kind, f"docs/{folder}/{name}"))
    content = repo.blobs(project.root, [(ref, path) for _, path in wanted])
    found: List[Artifact] = []
    for kind, path in wanted:
        try:
            fm, body = frontmatter.parse(content.get((ref, path), ""))
        except frontmatter.FrontMatterError:
            continue
        if fm is not None:
            found.append(Artifact(kind, project.root / path, fm, body))
    return found


def gate_result_files(project: Project) -> List[Path]:
    """The files with test results outside acceptance/runs/: what a run of the tests wrote."""
    return [path for path in project.result_files if not project.rel(path).startswith(ACCEPTANCE_RUNS)]


def last_change(project: Project) -> Tuple[Optional[str], float]:
    """(path, time) of the file changed last in the working tree outside docs/, the configuration,
    the records of an acceptance and the test results themselves; (None, 0.0) without one. Only
    files Git tracks or would track count (US-0078)."""
    from . import repo
    own = {path.resolve() for path in project.result_files}
    newest, changed = None, 0.0
    for rel in repo.files(project.root):
        if (rel.startswith(("docs/", f"{CONFIG}/", f"{LEGACY_CONFIG}/", *ACCEPTANCE_RECORDS))
                or Path(rel).name == RESULTS_FILE):
            continue
        path = project.root / rel
        try:
            mtime = path.stat().st_mtime
        except OSError:  # deleted, not yet committed
            continue
        if mtime > changed and path.resolve() not in own:
            newest, changed = rel, mtime
    return newest, changed


def _stamp(moment: float) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(moment))


def outdated_results(project: Project) -> Tuple[List[Tuple[str, float]], Optional[str], float]:
    """(path, time) of every file with test results outside acceptance/runs/ that is older than the
    last change, oldest first, and that change with its time (US-0108)."""
    newest, changed = last_change(project)
    old = [(project.rel(path), path.stat().st_mtime) for path in gate_result_files(project) if path.exists()]
    return sorted((e for e in old if newest and e[1] < changed), key=lambda e: (e[1], e[0])), newest, changed


def any_outdated(project: Project) -> Optional[str]:
    """Why the results do not all come from a run on this working tree: one file older than the last
    change is enough, as after a full run, a change and a partial run (US-0108 AC-7)."""
    old, newest, changed = outdated_results(project)
    if not old:
        return None
    rel, written = old[0]
    count = f"; {len(old)} files are older" if len(old) > 1 else ""
    return (f"{rel} was written {_stamp(written)}, {newest} was changed {_stamp(changed)}{count}; remove the "
            f"old results and run the full build: old results together with a partial run do not suffice")


def stale_results(project: Project) -> Optional[str]:
    """A hint when every test result is older than the file changed last in the working tree
    outside docs/, the configuration and the test results themselves, as after switching to
    another branch; None otherwise (US-0078). Only files Git tracks or would track count.

    Verdicts of an acceptance say nothing about when the tests ran: acceptance/runs/ counts only
    where there are no other results, and the protocols are no change of the product (AC-5)."""
    if not project.result_files:
        return None
    try:
        written = max(path.stat().st_mtime for path in gate_result_files(project) or project.result_files)
    except OSError:
        return None
    newest, changed = last_change(project)
    if newest is None or changed <= written:
        return None
    return (f"the test results are older than the working tree: the newest was written {_stamp(written)}, "
            f"{newest} was changed {_stamp(changed)}; run the tests again: until then render leaves the "
            f"columns gate and acceptance and the reached level as they are, and errors 8, 9 and 34 "
            f"rest on an older state")


def _own_repository(path: Path) -> bool:
    """A folder below the root with its own .git: a nested repository or a worktree (REQ-0073).
    Its results belong to that repository, not to this one."""
    return (path / ".git").exists()


def _find_results(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not _own_repository(Path(dirpath) / d))
        if RESULTS_FILE in filenames:
            yield Path(dirpath) / RESULTS_FILE


def _load_results(project: Project, path: Path) -> None:
    project.result_files.append(path)
    rel = project.rel(path)
    in_runs = rel.startswith(ACCEPTANCE_RUNS)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        entries = data["results"]
        for entry in entries:
            # an own level wins; else acceptance below acceptance/runs/, else test_levels (REQ-0160)
            if "level" in entry:
                level = entry["level"]
            elif in_runs:
                level = ACCEPTANCE
            else:
                level = project.level_for(str(entry.get("test", "")))
            if level is not None and level not in LEVELS:
                project.findings.append(Finding(10, rel, f"test result with level '{level}', permitted: "
                                                         f"{', '.join(LEVELS)}"))
                continue
            execution = entry.get("execution", AUTOMATED)
            if execution not in EXECUTIONS:
                project.findings.append(Finding(10, rel, f"test result with execution '{execution}', permitted: "
                                                         f"{', '.join(EXECUTIONS)}"))
                continue
            if "story" in entry:
                project.acceptance.append(AcceptanceResult(
                    story=str(entry["story"]),
                    result=str(entry["result"]),
                    test=str(entry.get("test", "")),
                    path=rel,
                    criterion=str(entry["criterion"]) if entry.get("criterion") else None,
                    level=level,
                    execution=execution,
                    criterion_hash=str(entry["criterion_hash"]) if entry.get("criterion_hash") else None,
                ))
                continue
            project.results.append(Result(
                req=str(entry["req"]),
                result=str(entry["result"]),
                test=str(entry.get("test", "")),
                path=rel,
                level=level,
                execution=execution,
            ))
    except (ValueError, KeyError, TypeError) as exc:
        project.findings.append(Finding(10, rel, f"test results cannot be read: {exc}"))


# IDs in test names: "REQ-0012", "US-0012 AC-3", or with underscores where a name cannot hold a
# hyphen, as a Java method name: "REQ_0012", "US_0012_AC3" (US-0062)
_REQ_ID = re.compile(r"(?<![A-Za-z0-9])REQ[-_](\d{4})(?![0-9])")
_STORY_ID = re.compile(r"(?<![A-Za-z0-9])US[-_](\d{4})(?![0-9])")
# a story ID, optionally followed by the acceptance criterion it tests
_STORY_CRITERION = re.compile(r"(?<![A-Za-z0-9])US-(\d{4})(?![0-9])(?:[ \t:/]*\bAC-(\d+)\b)?"
                              r"|(?<![A-Za-z0-9])US_(\d{4})(?![0-9])(?:_AC_?(\d+)(?![0-9]))?")
# what looks like a story or requirement ID but is none of the forms above
_ID_LIKE = re.compile(r"(?<![A-Za-z])(?:US|REQ)[-_ ]?\d+(?:[-_ ]?AC[-_ ]?\d+)?", re.I)
_ID_FORMS = re.compile(r"(?:US-\d{4}(?: AC-\d+)?|US_\d{4}(?:_AC_?\d+)?|REQ[-_]\d{4})")
ID_FORMS = "US-NNNN AC-n, US_NNNN_ACn, REQ-NNNN, REQ_NNNN"


def _criteria(text: str) -> List[tuple]:
    """(US-NNNN, AC-n or "") for every story the test names, in either form."""
    out = []
    for m in _STORY_CRITERION.finditer(text):
        story, ac = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        out.append((f"US-{story}", f"AC-{ac}" if ac else ""))
    return out


def _unread(text: str) -> List[str]:
    """The parts of a test name that look like an ID but are not read as one (US-0062)."""
    return [m.group(0) for m in _ID_LIKE.finditer(text) if not _ID_FORMS.fullmatch(m.group(0))]


DISCOVERY_SKIP = SKIP_DIRS | {"docs", ".spine", ".docspine", ".agents", ".claude"}


def _load_test_reports(project: Project) -> None:
    """Read JUnit XML reports.

    With `test_reports` in the profile, only those locations are read. Without it, every
    XML file in the repository whose root is a test suite is read, so that new modules
    and tool chains are found without configuration. Every test case counts for each
    requirement ID in its name or class name, unless it names a story: then it counts only for
    the story and its criterion, in the gate (ADR-0041).
    """
    if project.profile.get("test_reports") is None:
        for path in _discover_reports(project.root):
            _load_junit_xml(project, path)
        return
    locations = project.profile.get("test_reports")
    if not isinstance(locations, list):
        return  # reported as error 1 by the schema check
    profile_rel = project.rel(project.config / "PROFILE.md")
    for location in locations:
        base = project.root / str(location)
        if not base.exists():
            project.findings.append(Finding(10, profile_rel, f"test report location '{location}' does not exist; "
                                                             "run the tests first, or check --without-tests"))
            continue
        files = [base] if base.is_file() else sorted(base.rglob("*.xml"))
        for path in files:
            _load_junit_xml(project, path)


def _load_junit_xml(project: Project, path: Path) -> None:
    project.result_files.append(path)
    rel = project.rel(path)
    try:
        root = ElementTree.parse(path).getroot()
    except ElementTree.ParseError as exc:
        project.findings.append(Finding(10, rel, f"test report cannot be read: {exc}"))
        return
    if root.tag not in ("testsuite", "testsuites"):
        return  # another kind of XML file next to the reports
    parents = {child: parent for parent in root.iter() for child in parent}
    for case in root.iter("testcase"):
        name, classname = case.get("name", ""), case.get("classname", "")
        unread = _unread(f"{classname} {name}")
        if unread:
            project.warnings.append(
                f"{rel}: test case '{classname}.{name}' names {', '.join(dict.fromkeys(unread))}, which is "
                f"not read as an ID; permitted: {ID_FORMS}. If the name in the code is right, the build "
                f"tool may not write the display name into the report: see the guides under "
                f"integrations/ in the spine repository")
        stories = dict.fromkeys(f"US-{n}" for n in _STORY_ID.findall(f"{classname} {name}"))
        ids = {} if stories else dict.fromkeys(f"REQ-{n}" for n in _REQ_ID.findall(f"{classname} {name}"))
        if not ids and not stories:
            continue
        if case.find("failure") is not None or case.find("error") is not None:
            outcome = "failed"
        elif case.find("skipped") is not None:
            outcome = "skipped"
        else:
            outcome = "passed"
        level = project.level_for(classname)
        # the property execution of the test case, else of its test suite (US-0051)
        execution = _property(case, "execution") or _property(parents.get(case), "execution") or AUTOMATED
        if execution not in EXECUTIONS:
            project.findings.append(Finding(10, rel, f"test case '{classname}.{name}' with execution "
                                                     f"'{execution}', permitted: {', '.join(EXECUTIONS)}"))
            continue
        for story, criterion in dict.fromkeys(_criteria(f"{classname} {name}")):
            project.acceptance.append(AcceptanceResult(story=story, result=outcome, test=f"{classname}.{name}",
                                                       path=rel, criterion=criterion or None, level=level,
                                                       execution=execution))
        for req in ids:
            project.results.append(Result(req=req, result=outcome, test=f"{classname}.{name}", path=rel,
                                          level=level, execution=execution))


def _property(element, name: str) -> Optional[str]:
    """The value of a JUnit property (<properties><property name=… value=…/>) of a test case or
    suite, or None."""
    if element is None:
        return None
    for prop in element.findall("properties/property"):
        if prop.get("name") == name:
            return prop.get("value")
    return None


def _discover_reports(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in DISCOVERY_SKIP and not _own_repository(Path(dirpath) / d))
        for name in sorted(filenames):
            if not name.endswith(".xml"):
                continue
            path = Path(dirpath) / name
            try:
                with open(path, "rb") as handle:
                    head = handle.read(4096)
            except OSError:
                continue
            if b"<testsuite" in head:
                yield path
