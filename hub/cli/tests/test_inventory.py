"""Stories that only list requirements are retired into their epic (hub US-0103): `decide retire
US-NNNN --by E-NAME` sets `epic` at every requirement the story lists and retires the story."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from support import EPIC, STORY, ProjectTest, criterion, replace
from test_requirement_epic import requirement

CLI = Path(__file__).resolve().parents[1]
BESTAND = "docs/01-goals/stories/US-0001.md"
CHANGE = "docs/01-goals/stories/US-0002.md"
REQ1 = "docs/01-goals/requirements/REQ-0001.md"
REQ2 = "docs/01-goals/requirements/REQ-0002.md"


def story(ident: str, status: str, reqs: str, rows=(), epic: str = "E-CORE") -> str:
    text = replace(STORY, "id: US-0001", f"id: {ident}")
    text = replace(replace(text, "requirements: [REQ-0001]", f"requirements: {reqs}"), "status: open", f"status: {status}")
    text = replace(text, "epic: E-CORE", f"epic: {epic}")
    if rows:
        text += ("\n## Acceptance criteria\n\n| Criterion | Text | Refined by |\n|---|---|---|\n"
                 + "\n".join(f"| {ac} | {t} | {r} |" for ac, t, r in rows) + "\n")
    return text


RESULTS = json.dumps({"results": [{"req": "REQ-0001", "result": "passed", "level": "system", "test": "t1"},
                                  {"req": "REQ-0002", "result": "passed", "level": "system", "test": "t2"},
                                  {"story": "US-0002", "criterion": "AC-1", "result": "passed",
                                   "level": "system", "test": "t3"}]})


class RetireIntoEpic(ProjectTest):
    """A project with one story „Bestand“ per epic, as deskspine carries it since 2026-12-24."""

    def spine(self, *argv: str):
        env = dict(os.environ, PYTHONPATH=str(CLI))
        done = subprocess.run([sys.executable, "-m", "docspine", "--root", str(self.root), *argv],
                              capture_output=True, text=True, env=env)
        return done.returncode, done.stdout + done.stderr

    def setUp(self):
        super().setUp()
        self.commit({BESTAND: story("US-0001", "verified", "[REQ-0001, REQ-0002]"),
                     CHANGE: story("US-0002", "verified", "[]", rows=[("AC-1", "Works.", "REQ-0002")]),
                     REQ1: requirement("REQ-0001", status="implemented"),
                     REQ2: requirement("REQ-0002", status="implemented"),
                     "req-results.json": RESULTS})
        code, out = self.spine("render", "--complete")
        self.assertEqual(code, 0, out)
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "rendered")
        code, out = self.spine("check")
        self.assertEqual(code, 0, out)

    def fm(self, rel: str) -> str:
        return (self.root / rel).read_text(encoding="utf-8").split("---")[1]

    @criterion("US-0103", "AC-1")
    def test_query_marks_the_story_that_only_lists_requirements(self):
        code, out = self.spine("query", "story")
        self.assertEqual(code, 0, out)
        marks = {item["id"]: item["inventory"] for item in json.loads(out)}
        self.assertEqual(marks, {"US-0001": True, "US-0002": False})

    @criterion("US-0103", "AC-1")
    def test_dry_run_lists_and_writes_nothing(self):
        before = {p: (self.root / p).read_text(encoding="utf-8") for p in (BESTAND, REQ1, REQ2)}
        code, out = self.spine("decide", "retire", "US-0001", "--by", "E-CORE", "--dry-run")
        self.assertEqual(code, 0, out)
        for path in (BESTAND, REQ1, REQ2):
            self.assertIn(path, out)
            self.assertEqual((self.root / path).read_text(encoding="utf-8"), before[path])
        self.assertIn("spec: US-0001 retired into E-CORE", out)

    @criterion("US-0103", "AC-1", "AC-2")
    def test_retire_into_its_epic(self):
        code, out = self.spine("decide", "retire", "US-0001", "--by", "E-CORE")
        self.assertEqual(code, 0, out)
        self.assertIn("status: retired", self.fm(BESTAND))
        self.assertIn("superseded_by: E-CORE", self.fm(BESTAND))
        self.assertIn("epic: E-CORE", self.fm(REQ1))
        self.assertIn("epic: E-CORE", self.fm(REQ2))
        # AC-2: check reports OK, with the same test results as before
        self.assertEqual(self.spine("render", "--complete")[0], 0)
        code, out = self.spine("check")
        self.assertEqual(code, 0, out)
        self.assertIn("OK", out)
        page = (self.root / "docs/01-goals/epics/E-CORE.md").read_text(encoding="utf-8")
        self.assertIn("| [REQ-0001](../requirements/REQ-0001.md) |", page)
        self.assertIn("| [REQ-0002](../requirements/REQ-0002.md) |", page)
        self.assertNotIn("requirement-without-home", out)
        code, out = self.spine("query", "requirement")
        self.assertEqual({i["id"]: i["epic"] for i in json.loads(out)}, {"REQ-0001": "E-CORE", "REQ-0002": "E-CORE"})

    @criterion("US-0103", "AC-1")
    def test_refuses_a_story_with_criteria_of_its_own(self):
        code, out = self.spine("decide", "retire", "US-0002", "--by", "E-CORE")
        self.assertEqual(code, 2, out)
        self.assertIn("has criteria of its own or is not finished", out)
        self.assertIn("status: verified", self.fm(CHANGE))

    @criterion("US-0103", "AC-1")
    def test_refuses_another_epic(self):
        (self.root / "docs/01-goals/epics/E-SHOP.md").write_text(EPIC.replace("E-CORE", "E-SHOP"), encoding="utf-8")
        code, out = self.spine("decide", "retire", "US-0001", "--by", "E-SHOP")
        self.assertEqual(code, 2, out)
        self.assertIn("can be retired only into its own epic", out)
        self.assertNotIn("epic:", self.fm(REQ1))
        code, out = self.spine("decide", "retire", "US-0001", "--by", "E-NONE")
        self.assertEqual(code, 2, out)
        self.assertIn("no epic E-NONE", out)

    @criterion("US-0103", "AC-1")
    def test_refuses_an_unfinished_story(self):
        path = self.root / BESTAND
        path.write_text(path.read_text(encoding="utf-8").replace("status: verified", "status: in-progress"),
                        encoding="utf-8")
        code, out = self.spine("decide", "retire", "US-0001", "--by", "E-CORE")
        self.assertEqual(code, 2, out)
        self.assertIn("is not finished", out)
