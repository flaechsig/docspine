"""`coverage`: acceptance criterion → test case, and the layers of the test cases.

REQ-0001 to REQ-0003 (coverage), REQ-0018 and REQ-0036 (layer violations). Works on the test code alone;
no results of a run are needed (ADR-0005, ADR-0006).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from . import project

# what a test case or keyword must not contain (ADR-0014): technique belongs into the adapter
_URL = re.compile(r"\bhttps?://")
_SELECTOR = re.compile(r"(?<![\w-])(?:css|xpath|id|text|data-testid)=")
# test driver libraries a Robot test case or keyword file must not import directly
DRIVER_LIBRARIES = {"Browser", "SeleniumLibrary", "RequestsLibrary", "AppiumLibrary", "RESTinstance"}
_LIBRARY = re.compile(r"^Library[ \t]{2,}(\S+)")
# keywords of the test drivers above; a keyword file calls them only through the adapter
DRIVER_KEYWORDS = (
    "GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS",
    "GET On Session", "POST On Session", "PUT On Session", "PATCH On Session", "DELETE On Session",
    "Create Session", "New Browser", "New Context", "New Page", "Go To", "Close Browser", "Close Page",
    "Click", "Fill Text", "Type Text", "Get Text", "Get Element", "Get Elements", "Get Element Count",
    "Get Attribute", "Wait For Elements State", "Check Checkbox", "Select Options By", "Hover",
    "Get Url", "Take Screenshot", "Open Browser", "Click Element", "Input Text", "Element Text Should Be",
)
_CELLS = re.compile(r"\s{2,}|\t")
_ASSIGNED = re.compile(r"^[$@&]\{[^}]*\}\s*=?$")
# a path: absolute ("/api/…"), from the test folder ("${CURDIR}/…") or a file with extension
_PATH = re.compile(r"^(?:\w+=)?(?:/[A-Za-z]|\$\{CURDIR\}|[\w.${}-]*/[\w./${}-]*\.\w{2,5}$)")
# a status code: a three-digit code where the line speaks of a status
_STATUS = re.compile(r"expected_status|status_code|\bstatus\b.*(?<![\w.])[1-5]\d\d(?![\w.])", re.I)
# a field of a response: the body of a response, or a field read from a variable
_RESPONSE = re.compile(r"\.json\(|\}\[[\"']?[A-Za-z_]\w*[\"']?\]")
_DICTIONARY = "getfromdictionary"


@dataclass
class Finding:
    kind: str      # missing, unknown, unclear, layer
    where: str
    message: str

    @property
    def is_error(self) -> bool:
        return self.kind not in ("unclear", "note")

    def __str__(self) -> str:
        return f"{self.where}: {self.message}"


def run(root: Path) -> List[Finding]:
    criteria = project.criteria(root)
    tests = project.test_cases(root)
    known = {c.key for c in criteria}
    stories = set(project.stories(root))
    tested = {t.key for t in tests}
    out: List[Finding] = []
    for c in criteria:
        if c.superseded_by:
            continue   # needs no test case; one that still names it is no error (hub US-0101)
        if c.unclear:
            out.append(Finding("unclear", c.key, "acceptance criterion is an open question; it cannot be tested yet"))
        elif c.key not in tested and c.needs_test:   # gate and person need none (US-0019 AC-1)
            out.append(Finding("missing", c.key, "acceptance criterion of kind test has no test case"
                               if c.kind else "acceptance criterion has no test case"))
    for t in tests:
        if t.key in known:
            continue
        what = "story" if t.story not in stories else "acceptance criterion"
        out.append(Finding("unknown", _where(root, t.path, t.line),
                           f"test case names {t.key}, but the {what} does not exist"))
    out += layer_violations(root)
    out += report_folder(root)
    return out


def report_folder(root: Path) -> List[Finding]:
    """US-0018 AC-2: the folder of the acceptance reports must not lie where the gate reads."""
    from . import integration
    found = integration.active(root)
    if found is None or not found.reports:
        return []
    reports = found.reports
    gate = _gate_locations(root)
    if gate is None:
        if reports.split("/")[0] in _SKIPPED_BY_GATE:
            return []
        return [Finding("reports", reports, f"acceptance reports go to {reports}, and without test_reports in the "
                                            f"profile the gate reads every JUnit XML of the repository; name the "
                                            f"gate's report folders in test_reports")]
    out = []
    for location in gate:
        loc = location.strip("/")
        if reports == loc or reports.startswith(loc + "/") or loc.startswith(reports + "/"):
            out.append(Finding("reports", reports, f"acceptance reports go to {reports}, where the gate reads its "
                                                   f"reports ({loc}); give the integration another folder"))
    return out


# folders the gate does not search without test_reports (hub project.DISCOVERY_SKIP)
_SKIPPED_BY_GATE = {".git", "node_modules", ".venv", "venv", "__pycache__", "docs", ".spine", ".docspine",
                    ".agents", ".claude"}


def _gate_locations(root: Path) -> Optional[List[str]]:
    """test_reports of the profile, or None if it is not set."""
    try:
        text = (root / ".spine" / "PROFILE.md").read_text(encoding="utf-8")
    except OSError:
        return None
    from . import integration
    value = integration.front_matter(text).get("test_reports")
    if value is None:
        return None
    return [str(v) for v in (value if isinstance(value, list) else [value])]


def layer_violations(root: Path) -> List[Finding]:
    from . import integration
    found = integration.active(root)
    own = found.patterns("technique") if found else []   # US-0016: technique in other tools
    unchecked = False
    out = []
    for folder, what in (("tests", "test case"), ("keywords", "keyword")):
        base = root / project.ACCEPTANCE / folder
        for path in sorted(p for p in base.rglob("*") if p.is_file()):
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeDecodeError):
                continue
            robot = path.suffix in (".robot", ".resource")
            if not robot and not own:
                unchecked = True
                continue
            for number, line in enumerate(lines, 1):
                stripped = line.strip()
                if stripped.startswith("#") or stripped.lower().startswith(("[documentation]", "documentation")):
                    continue
                if not robot:
                    hit = next((p for p in own if p.search(line)), None)
                    if hit is not None:
                        out.append(Finding("layer", _where(root, path, number),
                                           f"{what} contains technique ({hit.pattern}); it belongs into the adapter"))
                    continue
                reason = _technique(line) if folder == "tests" else _technique(line) or _interface(line)
                if reason:
                    out.append(Finding("layer", _where(root, path, number),
                                       f"{what} contains {reason}; it belongs into the adapter"))
    if unchecked:   # US-0016 AC-3: said once
        out.append(Finding("note", "acceptance", "layers are checked only in .robot files here: the integration "
                                                 "names no patterns for technique (technique)"))
    return out


def _technique(line: str) -> Optional[str]:
    """What neither a test case nor a keyword may contain (REQ-0018, REQ-0036)."""
    if _URL.search(line):
        return "a URL"
    if _SELECTOR.search(line):
        return "a selector"
    m = _LIBRARY.match(line)
    if m and m.group(1) in DRIVER_LIBRARIES:
        return f"the test driver {m.group(1)}"
    return None


def _interface(line: str) -> Optional[str]:
    """What a keyword may not contain beyond that (REQ-0036): driver calls and the interface."""
    cells = [c for c in _CELLS.split(line.strip()) if c]
    keyword = _called(cells)
    if _norm(keyword) in _DRIVER_NORMS:
        return f"a call of the test driver ({keyword})"
    if _STATUS.search(line):
        return "a status code"
    if _RESPONSE.search(line) or _DICTIONARY in {_norm(c) for c in cells}:
        return "a field of a response"
    if any(_PATH.match(c) for c in cells[1:] if line[:1].isspace() or cells[0].startswith("${")):
        return "a path"
    return None


def _norm(name: str) -> str:
    """Robot compares keyword names case-insensitively, ignoring spaces and underscores."""
    return re.sub(r"[\s_]+", "", name).lower()


_DRIVER_NORMS = {_norm(k) for k in DRIVER_KEYWORDS}


def _called(cells: List[str]) -> str:
    """The keyword a step calls: the first cell that is not an assignment or a setting."""
    if not cells or cells[0] == "...":
        return ""
    if cells[0].startswith("["):
        if cells[0].lower() not in ("[setup]", "[teardown]"):
            return ""
        cells = cells[1:]
    while cells and _ASSIGNED.match(cells[0]):
        cells = cells[1:]
    return cells[0] if cells else ""


def _where(root: Path, path: Path, line: int) -> str:
    return f"{path.relative_to(root).as_posix()}:{line}"
