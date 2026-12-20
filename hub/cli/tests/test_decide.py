"""decide writes the decisions of the person as its scribe (hub US-0086, METHOD 3.4)."""

from __future__ import annotations

import contextlib
import io
from pathlib import Path

from support import EPIC, REQUIREMENT, ProjectTest, criterion, replace
from test_criteria import STORY_PATH, table_story
from test_git import REQ_PATH, status

from docspine import render
from docspine.__main__ import main

ROOT = Path(__file__).resolve().parents[3]
OPEN = table_story("open", "| AC-1 | Shows up. | REQ-0001 |", "| AC-2 | Is sorted. | — |")
PROPOSED = status(REQUIREMENT, "proposed")
REQ2_PATH = "docs/01-goals/requirements/REQ-0002.md"
LONE = status(replace(replace(REQUIREMENT, "REQ-0001", "REQ-0002"), "Something", "Other"), "proposed")
ADR_PATH = "docs/09-decisions/ADR-0001.md"
ADR = """\
---
id: ADR-0001
title: Store as JSON
status: proposed
date: 2026-12-20
---

## Context

Because.

## Decision

We store as JSON.

## Consequences

None.
"""


class Decide(ProjectTest):
    def setUp(self):
        super().setUp()
        self.commit({STORY_PATH: OPEN, REQ_PATH: PROPOSED, REQ2_PATH: LONE, ADR_PATH: ADR})
        self.cli("render")
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "rendered")

    def cli(self, *argv: str):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--root", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()

    def text(self, rel: str) -> str:
        return (self.root / rel).read_text(encoding="utf-8")

    def status_of(self, rel: str) -> str:
        return next(l for l in self.text(rel).splitlines() if l.startswith("status:"))[8:]

    def set_status(self, rel: str, value: str) -> None:
        (self.root / rel).write_text(status(self.text(rel), value), encoding="utf-8")
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", f"{rel} {value}")

    @criterion("US-0086", "AC-1")
    def test_release_story_with_its_requirements(self):
        code, out, _ = self.cli("decide", "release", "US-0001")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.status_of(STORY_PATH), "planned")
        self.assertEqual(self.status_of(REQ_PATH), "planned")
        self.assertEqual(self.status_of(REQ2_PATH), "proposed")

    @criterion("US-0086", "AC-1")
    def test_release_refused_with_open_question(self):
        (self.root / STORY_PATH).write_text(self.text(STORY_PATH).replace("Is sorted.", "UNKNOWN — open question: sorted how?"),
                                            encoding="utf-8")
        code, _, err = self.cli("decide", "release", "US-0001")
        self.assertEqual(code, 2)
        self.assertIn("open question in AC-2", err)
        self.assertEqual(self.status_of(STORY_PATH), "open")

    @criterion("US-0086", "AC-1")
    def test_release_refused_when_not_open(self):
        self.set_status(STORY_PATH, "planned")
        code, _, err = self.cli("decide", "release", "US-0001")
        self.assertEqual(code, 2)
        self.assertIn("is planned, not open", err)

    @criterion("US-0086", "AC-1")
    def test_release_names_an_open_prerequisite(self):
        (self.root / STORY_PATH).write_text(self.text(STORY_PATH).replace("status: open", "status: open\ndepends_on: [US-0002]"),
                                            encoding="utf-8")
        other = replace(replace(table_story("open", "| AC-1 | Exists. | — |"), "US-0001", "US-0002"), "requirements: [REQ-0001]", "requirements: []")
        (self.root / "docs/01-goals/stories/US-0002.md").write_text(other, encoding="utf-8")
        code, out, _ = self.cli("decide", "release", "US-0001")
        self.assertIn("prerequisite-open: US-0001 depends on US-0002, which is open", out)

    @criterion("US-0086", "AC-2")
    def test_release_requirement_without_criterion(self):
        code, out, _ = self.cli("decide", "release", "REQ-0002")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.status_of(REQ2_PATH), "planned")

    @criterion("US-0086", "AC-2")
    def test_release_requirement_of_a_criterion_points_to_the_story(self):
        code, _, err = self.cli("decide", "release", "REQ-0001")
        self.assertEqual(code, 2)
        self.assertIn("refines a criterion of US-0001: release the story", err)

    @criterion("US-0086", "AC-3")
    def test_withdraw_story_while_nothing_built(self):
        self.cli("decide", "release", "US-0001")
        code, out, _ = self.cli("decide", "withdraw", "US-0001")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.status_of(STORY_PATH), "open")
        self.assertEqual(self.status_of(REQ_PATH), "proposed")
        self.assertIn("commit message: spec: release of US-0001 taken back", out)

    @criterion("US-0086", "AC-3")
    def test_withdraw_refused_when_built(self):
        self.set_status(STORY_PATH, "planned")
        (self.root / REQ_PATH).write_text(status(self.text(REQ_PATH), "implemented"), encoding="utf-8")
        code, _, err = self.cli("decide", "withdraw", "US-0001")
        self.assertEqual(code, 2)
        self.assertIn("REQ-0001 of US-0001 is already implemented", err)

    @criterion("US-0086", "AC-3")
    def test_withdraw_requirement(self):
        self.cli("decide", "release", "REQ-0002")
        code, _, _ = self.cli("decide", "withdraw", "REQ-0002")
        self.assertEqual(code, 0)
        self.assertEqual(self.status_of(REQ2_PATH), "proposed")

    @criterion("US-0086", "AC-4")
    def test_accept_adr(self):
        code, out, _ = self.cli("decide", "accept", "ADR-0001")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.status_of(ADR_PATH), "accepted")
        self.assertIn("commit message: spec: ADR-0001 accepted", out)

    @criterion("US-0086", "AC-4")
    def test_validate_needs_both_fields_and_a_verified_story(self):
        (self.root / "docs/accepted.md").write_text("accepted\n", encoding="utf-8")
        code, _, err = self.cli("decide", "validate", "US-0001", "--evidence", "docs/accepted.md")
        self.assertEqual(code, 2)
        self.assertIn("is open, not verified", err)
        self.set_status(STORY_PATH, "verified")
        code, _, err = self.cli("decide", "validate", "US-0001", "--evidence", "docs/accepted.md")
        self.assertIn("validate needs --evidence", err)
        code, _, err = self.cli("decide", "validate", "US-0001", "--evidence", "docs/none.md", "--verification", "by Ann")
        self.assertIn("no such path: docs/none.md", err)
        self.assertEqual(self.status_of(STORY_PATH), "verified")

    @criterion("US-0086", "AC-4")
    def test_validate_writes_both_fields(self):
        self.set_status(STORY_PATH, "verified")
        (self.root / "docs/accepted.md").write_text("accepted\n", encoding="utf-8")
        self.cli("decide", "validate", "US-0001", "--evidence", "docs/accepted.md",
                 "--verification", "Accepted by Ann on 2026-12-20")
        text = self.text(STORY_PATH)
        self.assertIn("status: validated", text)
        self.assertIn('evidence: ["docs/accepted.md"]', text)
        self.assertIn('verification: "Accepted by Ann on 2026-12-20"', text)

    @criterion("US-0086", "AC-5")
    def test_only_the_fields_change(self):
        own = lambda text: render.GENERATED.sub("", text).splitlines()  # what render writes aside
        before = own(self.text(STORY_PATH))
        self.cli("decide", "release", "US-0001")
        after = own(self.text(STORY_PATH))
        self.assertEqual(len(before), len(after))
        self.assertEqual([(a, b) for a, b in zip(before, after) if a != b], [("status: open", "status: planned")])

    @criterion("US-0086", "AC-5")
    def test_renders_checks_and_does_not_commit(self):
        head = self.run_git("rev-parse", "HEAD")
        code, out, _ = self.cli("decide", "release", "US-0001")
        self.assertIn("written: docs/01-goals/stories/US-0001.md", out)
        self.assertIn("commit message: spec: US-0001 released for building", out)
        self.assertIn("🔵", self.text(STORY_PATH))  # the head was rendered
        self.assertEqual(self.run_git("rev-parse", "HEAD"), head)
        self.assertTrue(self.run_git("status", "--porcelain").strip())

    @criterion("US-0086", "AC-5")
    def test_dry_run_writes_nothing(self):
        before = self.text(STORY_PATH)
        code, out, _ = self.cli("decide", "release", "US-0001", "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("would write: docs/01-goals/stories/US-0001.md", out)
        self.assertIn("commit message: spec: US-0001 released for building", out)
        self.assertEqual(self.text(STORY_PATH), before)
        self.assertEqual(self.run_git("status", "--porcelain").strip(), "")

    @criterion("US-0086", "AC-5")
    def test_help_and_standard(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            main(["--help"])
        self.assertIn("decide: ACTION ID", " ".join(out.getvalue().split()))
        text = " ".join((ROOT / "hub/standard/en/STANDARD.md").read_text(encoding="utf-8").split())
        self.assertIn("`decide <action> <ID>`", text)
