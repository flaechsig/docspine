"""Reading a project: acceptance criteria from the hub of spine, test cases and environments.

Only the standard library (ADR-0008). The acceptance criteria come from the checker of the
project (`query story`, ADR-0020); acceptance does not parse the stories itself.
"""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

STORIES = "docs/01-goals/stories"
ACCEPTANCE = "acceptance"
# development in the spine repository: a folder with the package docspine, used instead of the
# project's .spine/spine.pyz (ADR-0020, ADR-0021)
DOCSPINE_CLI = "ACCSPINE_DOCSPINE_CLI"


class DocspineMissing(Exception):
    """The project has no checker of spine that acceptance can ask (spine 0.24 or newer)."""


# a story ID followed by the acceptance criterion: "US-0012 AC-3"
REFERENCE = re.compile(r"\b(US-\d{4})[ \t:/]+(AC-\d+)\b")
# a test case that needs a capability of the environment (ADR-0010)
NEEDS = re.compile(r"braucht:([\w-]+)")


@dataclass
class Criterion:
    story: str
    id: str
    text: str
    # the fingerprint of the text, as the checker of the hub gives it (hub US-0045); "" from an
    # older checker
    hash: str = ""
    # the story that supersedes the criterion (hub US-0101): it needs no test case then
    superseded_by: str = ""
    # the kind of acceptance (hub ADR-0056): gate, test or person; "" from an older checker, which
    # knows no kinds: then every criterion needs a test case, as before
    kind: str = ""

    @property
    def needs_test(self) -> bool:
        """An acceptance test accepts the criterion (US-0019 AC-1)."""
        return self.kind in ("", "test")

    @property
    def key(self) -> str:
        return f"{self.story} {self.id}"

    @property
    def unclear(self) -> bool:
        return self.text.startswith("UNKNOWN")


@dataclass
class TestCase:
    name: str
    path: Path
    line: int
    story: str
    criterion: str
    needs: List[str] = field(default_factory=list)

    @property
    def key(self) -> str:
        return f"{self.story} {self.criterion}"


def language(root: Path) -> str:
    try:
        text = (root / ".spine" / "PROFILE.md").read_text(encoding="utf-8")
    except OSError:
        return "en"
    m = re.search(r"^language:[ \t]*(\w+)", text, re.M)
    return m.group(1) if m else "en"


def _docspine(root: Path) -> List[str]:
    cli = os.environ.get(DOCSPINE_CLI)
    if cli:
        return [sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv.pop(1)); "
                                      "from docspine.__main__ import main; sys.exit(main())", cli]
    pyz = root / ".spine" / "spine.pyz"
    if pyz.is_file():
        return [sys.executable, str(pyz)]
    raise DocspineMissing(f"no checker in {root}/.spine/spine.pyz; acceptance needs the hub of spine 0.24 or newer")


def query_stories(root: Path) -> List[dict]:
    """Every story as the checker of the hub reads it (`query story`): id, title, status, criteria."""
    run = subprocess.run([*_docspine(root), "--root", str(root), "query", "story"],
                         capture_output=True, text=True, encoding="utf-8")
    if run.returncode != 0:
        raise DocspineMissing(run.stderr.strip() or "query story of the checker failed; acceptance needs the hub of spine 0.24 or newer")
    return json.loads(run.stdout)


def criteria(root: Path, stories: Optional[List[dict]] = None) -> List[Criterion]:
    """All acceptance criteria of all stories, in story order, as the checker of the hub reads them."""
    return [Criterion(story["id"], c["id"], c["text"], str(c.get("criterion_hash") or ""),
                      str(c.get("superseded_by") or ""), str(c.get("acceptance_kind") or ""))
            for story in (query_stories(root) if stories is None else stories)
            for c in story.get("criteria", []) if c.get("id")]


def stories(root: Path) -> List[str]:
    return [p.stem for p in sorted((root / STORIES).glob("US-*.md"))]


def test_cases(root: Path) -> List[TestCase]:
    """Test cases under acceptance/tests/, found by their name "US-NNNN AC-n".

    A test case starts at a line that begins with its name (Robot Framework: a line at
    column 0 in the section "Test Cases"); the indented lines below it belong to it and may
    name capabilities it needs ("braucht:<name>"). For other tools, any line that names a
    story and a criterion counts as a test case.
    """
    from . import integration
    found = integration.active(root)
    names = found.patterns("test_name") if found else []   # US-0016: only these lines outside .robot
    out: List[TestCase] = []
    base = root / ACCEPTANCE / "tests"
    for path in sorted(p for p in base.rglob("*") if p.is_file()):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        current: Optional[TestCase] = None
        for number, line in enumerate(lines, 1):
            m = REFERENCE.search(line)
            if m and names and path.suffix != ".robot" and not any(n.search(line) for n in names):
                m = None
            if m and (not line[:1].isspace() or path.suffix != ".robot"):
                current = TestCase(line.strip(), path, number, m.group(1), m.group(2))
                out.append(current)
                current.needs += NEEDS.findall(line)
                continue
            if current is not None and line[:1].isspace():
                current.needs += NEEDS.findall(line)
            elif line.strip():
                current = None
    return out


def capabilities(root: Path, environment: str) -> Optional[set]:
    """Capabilities of an environment from acceptance/umgebungen/<name>.py, or None if missing.

    The file is a Robot Framework variable file; only the keys of FAEHIGKEITEN are read,
    without running the file.
    """
    path = root / ACCEPTANCE / "umgebungen" / f"{environment}.py"
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "FAEHIGKEITEN" for t in node.targets):
            try:
                return set(ast.literal_eval(node.value).keys())
            except (ValueError, AttributeError):
                return set()
    return set()


def by_key(items) -> Dict[str, list]:
    out: Dict[str, list] = {}
    for item in items:
        out.setdefault(item.key, []).append(item)
    return out


def split_key(key: str) -> Tuple[str, str]:
    story, criterion = key.split(" ", 1)
    return story, criterion
