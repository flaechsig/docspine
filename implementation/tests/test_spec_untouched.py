"""Building agents do not change the specification (US-0042, hub ADR-0036).

Each test builds a project with Git, the specification on the main branch and a build commit on a
work branch with the trailer `Spoke: implementation`, the manifest that implementation delivers
(`spoke.yaml`) in place, and runs the check of the hub on the command line, as the build of a
project does (system level, hub ADR-0043).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Optional

from support import criterion, level

MODULE = Path(__file__).resolve().parents[1]
HUB_CLI = MODULE.parent / "hub" / "cli"
SKILLS = MODULE / "skills"
TRAILER = "Spoke: implementation"

STANDARD = "<!-- spine 0.1 · source: standard/en/STANDARD.md -->\n\n# Standard\n"
README = "<!-- spine 0.1 · from standard/en/README.md -->\n\n# Documentation\n"
PROFILE = '---\nlanguage: en\nmodel: "1.0"\n---\n'
EPIC = "---\nid: E-CORE\ntitle: Core\n---\n\n# E-CORE\n"
STORY = """\
---
id: US-0001
title: Orders
epic: E-CORE
requirements: [REQ-0001]
status: {status}
---

As a customer I want to see my orders.

## Acceptance criteria

| Criterion | Text | Refined by |
| --- | --- | --- |
| AC-1 | {text} | REQ-0001 |
"""
REQUIREMENT = """\
---
id: REQ-0001
statement: {statement}
obligation: MUST
status: {status}
decisions: [ADR-0001]
rationale: >-
  Because.
---

## REQ-0001 — Orders listed
"""
ADR = """\
---
id: ADR-0001
title: Orders in a file
status: accepted
date: 2026-10-12
---

## Context

{context}

## Decision

One file per customer.
"""
CRITERION = "My open orders show up in the list."
STATEMENT = "The system shall list the open orders of the customer."
CONTEXT = "Orders must survive a restart."
PASSED = json.dumps({"results": [{"req": "REQ-0001", "result": "passed", "test": "ui.OrdersTest", "level": "system"}]})


def spec(story_status: str = "planned", text: str = CRITERION, req_status: str = "planned",
         statement: str = STATEMENT, context: str = CONTEXT) -> Dict[str, str]:
    return {"docs/01-goals/stories/US-0001.md": STORY.format(status=story_status, text=text),
            "docs/01-goals/requirements/REQ-0001.md": REQUIREMENT.format(status=req_status, statement=statement),
            "docs/09-decisions/ADR-0001.md": ADR.format(context=context)}


@level("system")
class BuildCommit(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.git("init", "-q", "-b", "main")
        self.write({".spine/STANDARD.md": STANDARD, "docs/README.md": README, ".spine/PROFILE.md": PROFILE,
                    "docs/01-goals/epics/E-CORE.md": EPIC,
                    ".spine/spokes/implementation.yaml": (MODULE / "spoke.yaml").read_text(encoding="utf-8"),
                    **spec()})
        self.commit("the specification, released")
        self.git("switch", "-q", "-c", "feat/orders")

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, *args: str) -> str:
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.org",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.org")
        return subprocess.run(["git", *args], cwd=self.root, env=env, check=True, capture_output=True,
                              text=True).stdout

    def write(self, files: Dict[str, Optional[str]]) -> None:
        for rel, text in files.items():
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def spine(self, *args: str) -> subprocess.CompletedProcess:
        env = dict(os.environ, PYTHONPATH=str(HUB_CLI))
        return subprocess.run([sys.executable, "-m", "docspine", "--root", str(self.root), *args],
                              capture_output=True, text=True, env=env)

    def commit(self, message: str, files: Dict[str, str] = None) -> None:
        """Write the files, render as the skill does, and commit everything."""
        self.write(files or {})
        self.spine("render")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def build(self, files: Dict[str, str], trailer: bool = True) -> subprocess.CompletedProcess:
        """A build commit with the files, then the check of the project."""
        self.commit("build: orders listed" + (f"\n\n{TRAILER}" if trailer else ""), {"req-results.json": PASSED, **files})
        return self.spine("check")

    def out_of_scope(self, run: subprocess.CompletedProcess) -> list:
        return [line for line in (run.stdout + run.stderr).splitlines() if "spoke-out-of-scope" in line]


@criterion("US-0042", "AC-1")
class Reported(BuildCommit):
    def test_status_progress_of_what_was_built_is_fine(self):
        run = self.build(spec(story_status="in-progress", req_status="implemented"))
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("OK", run.stdout)

    def test_requirement_set_to_superseded_by_the_build(self):
        """The case of the trial in the Haushaltsbuch: the building agent superseded a requirement."""
        files = spec(req_status="superseded")
        files["docs/01-goals/requirements/REQ-0001.md"] = files["docs/01-goals/requirements/REQ-0001.md"].replace(
            "decisions: [ADR-0001]", "decisions: [ADR-0001]\nsuperseded_by: ADR-0001")
        lines = self.out_of_scope(self.build(files))
        self.assertTrue(any("sets REQ-0001 to superseded" in line for line in lines), lines)

    def test_requirement_text(self):
        lines = self.out_of_scope(self.build(spec(req_status="implemented", statement="The system shall list orders.")))
        self.assertTrue(any("changes statement of REQ-0001" in line for line in lines), lines)

    def test_criterion_text(self):
        lines = self.out_of_scope(self.build(spec(text="My orders show up in the list.")))
        self.assertTrue(any("changes the text of AC-1 of US-0001" in line for line in lines), lines)

    def test_decision_text(self):
        lines = self.out_of_scope(self.build(spec(context="Orders may get lost on a restart.")))
        self.assertTrue(any("changes the text of ADR-0001" in line for line in lines), lines)

    def test_decision_status(self):
        files = spec()
        files["docs/09-decisions/ADR-0001.md"] = files["docs/09-decisions/ADR-0001.md"].replace(
            "status: accepted", "status: rejected")
        lines = self.out_of_scope(self.build(files))
        self.assertTrue(any("sets ADR-0001 to rejected" in line for line in lines), lines)


@criterion("US-0042", "AC-2")
class AgainstTheManifest(BuildCommit):
    def test_skills_that_commit_a_build_name_the_trailer(self):
        for skill in ("spine-build-code", "spine-build-connect"):
            text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(TRAILER in text, f"{skill} does not name the trailer {TRAILER}")

    def test_commit_with_trailer_checked_against_the_delivered_manifest(self):
        """What the manifest of implementation allows passes (a new ADR), what it does not is
        reported (a new story)."""
        new_adr = ADR.format(context="Tests").replace("ADR-0001", "ADR-0002").replace("status: accepted",
                                                                                      "status: proposed")
        story = STORY.format(status="open", text="Another one.").replace("US-0001", "US-0002")
        lines = self.out_of_scope(self.build({**spec(), "docs/09-decisions/ADR-0002.md": new_adr,
                                              "docs/01-goals/stories/US-0002.md": story}))
        self.assertEqual(len(lines), 1, lines)
        self.assertIn("creates US-0002", lines[0])

    def test_commit_without_trailer_is_not_a_build_commit(self):
        """A commit without trailer counts as the person's (accepted gap, US-0042)."""
        self.assertEqual(self.out_of_scope(self.build(spec(text="My orders show up in the list."), trailer=False)), [])


@criterion("US-0042", "AC-3")
class OnlyWhatTheManifestAllows(BuildCommit):
    def test_story_verified_by_the_build_is_allowed(self):
        files = spec(story_status="verified", req_status="implemented")
        files["req-results.json"] = json.dumps({"results": [
            {"req": "REQ-0001", "result": "passed", "test": "ui.OrdersTest", "level": "system"}]})
        self.assertEqual(self.out_of_scope(self.build(files)), [])

    def test_story_validated_by_the_build_is_not(self):
        lines = self.out_of_scope(self.build(spec(story_status="validated", req_status="implemented")))
        self.assertTrue(any("sets US-0001 to validated" in line for line in lines), lines)

    def test_neither_text_of_requirement_nor_criterion_nor_decision(self):
        lines = self.out_of_scope(self.build(spec(req_status="implemented", statement="The system shall list orders.",
                                                  text="My orders show up.", context="Orders may get lost.")))
        self.assertEqual(len(lines), 3, lines)

    def test_generated_cells_are_no_change(self):
        """render writes Gate into the table of the criteria and the requirements into the ADR."""
        run = self.build(spec(story_status="in-progress", req_status="implemented"))
        story = (self.root / "docs/01-goals/stories/US-0001.md").read_text(encoding="utf-8")
        self.assertIn("| Gate |", story)
        self.assertIn("<!-- generated:requirements -->", (self.root / "docs/09-decisions/ADR-0001.md").read_text(encoding="utf-8"))
        self.assertEqual(self.out_of_scope(run), [])


@criterion("US-0042", "AC-4")
class AnErrorOfTheCheck(BuildCommit):
    def test_check_fails_with_spoke_out_of_scope(self):
        run = self.build(spec(text="My orders show up in the list."))
        self.assertNotEqual(run.returncode, 0)
        lines = self.out_of_scope(run)
        self.assertEqual(len(lines), 1, run.stdout + run.stderr)
        self.assertIn("spoke-out-of-scope (error 30)", lines[0])
        self.assertTrue(lines[0].startswith("docs/01-goals/stories/US-0001.md: "), lines[0])

    def test_explained(self):
        out = self.spine("explain", "spoke-out-of-scope").stdout
        self.assertIn("acceptance\ncriteria of a story", out)
        self.assertIn("text of an ADR", out)
