"""The hub is called hub in the documentation of every module (ADR-0040, REQ-0126)."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from support import level, req

FAMILY = Path(__file__).resolve().parents[3]
MODULES = ("hub", "specification", "implementation", "security", "acceptance")
NABE = re.compile(r"\bNabe")
# accepted ADRs are only superseded, never edited; changelogs are history; the decision and
# its requirement name the old word on purpose
FROZEN = re.compile(r"^status:\s*(accepted|superseded|deprecated)\s*$", re.M)
ON_PURPOSE = {"hub/docs/09-decisions/ADR-0040.md", "hub/docs/01-goals/requirements/REQ-0126.md",
              "hub/docs/01-goals/stories/US-0037.md"}


def documentation():
    for module in MODULES:
        root = FAMILY / module
        yield from (p for p in root.glob("*.md") if p.name != "CHANGELOG.md")
        yield from (root / "docs").rglob("*.md")


@req("REQ-0126")
@level("system")  # reads the documentation of every module as it is delivered
class HubIsAName(unittest.TestCase):
    def test_no_nabe_in_the_documentation(self):
        hits = []
        for path in documentation():
            rel = path.relative_to(FAMILY).as_posix()
            text = path.read_text(encoding="utf-8")
            if rel in ON_PURPOSE or ("/09-decisions/" in rel and FROZEN.search(text.split("\n---", 1)[0])):
                continue
            # generated regions quote other artifacts, such as the titles of accepted ADRs
            text = re.sub(r"<!-- generated:.*?<!-- /generated -->", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
            hits += [f"{rel}:{n}" for n, line in enumerate(text.splitlines(), 1) if NABE.search(line)]
        self.assertEqual(hits, [])

    def test_the_picture_may_explain_the_name(self):
        self.assertRegex((FAMILY / "README.md").read_text(encoding="utf-8"), r"\*\*Nabe\*\*")

    def test_the_readme_uses_nabe_only_in_the_picture(self):
        lines = [line for line in (FAMILY / "README.md").read_text(encoding="utf-8").splitlines() if NABE.search(line)]
        self.assertEqual(len(lines), 1)
        self.assertIn("hub", lines[0])
