"""decide writes the decisions of the person as its scribe (hub US-0086, METHOD 3.4)."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path

from support import EPIC, REQUIREMENT, ProjectTest, criterion, replace
from test_criteria import STORY_PATH, table_story
from test_git import REQ_PATH, status

from docspine import check, project, render
from docspine.criteria import fingerprint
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


class DecideTest(ProjectTest):
    """A small project with a story, two requirements and an ADR; no tests of its own."""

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


class Decide(DecideTest):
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

    # reject and retire (hub US-0092)

    def second_story(self) -> None:
        other = table_story("open", "| AC-1 | Shows up elsewhere. | — |").replace("US-0001", "US-0002")
        (self.root / "docs/01-goals/stories/US-0002.md").write_text(other, encoding="utf-8")

    def field(self, rel: str, key: str):
        return next((l.split(":", 1)[1].strip() for l in self.text(rel).split("---")[1].splitlines()
                     if l.startswith(key + ":")), None)

    @criterion("US-0092", "AC-1")
    def test_reject_proposed_adr(self):
        code, out, _ = self.cli("decide", "reject", "ADR-0001")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.status_of(ADR_PATH), "rejected")
        self.assertIn("commit message: spec: ADR-0001 rejected", out)

    @criterion("US-0092", "AC-1")
    def test_reject_refused_when_accepted(self):
        self.set_status(ADR_PATH, "accepted")
        before = self.text(ADR_PATH)
        code, _, err = self.cli("decide", "reject", "ADR-0001")
        self.assertEqual(code, 2)
        self.assertIn("not proposed", err)
        self.assertEqual(self.text(ADR_PATH), before)

    @criterion("US-0092", "AC-2")
    def test_retire_open_story_discards_it(self):
        code, out, _ = self.cli("decide", "retire", "US-0001")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.status_of(STORY_PATH), "superseded")
        self.assertIsNone(self.field(STORY_PATH, "superseded_by"))
        self.assertIn("commit message: spec: US-0001 discarded", out)
        self.assertTrue((self.root / STORY_PATH).is_file())  # not deleted

    @criterion("US-0092", "AC-2")
    def test_retire_open_story_with_successor(self):
        self.second_story()
        code, out, _ = self.cli("decide", "retire", "US-0001", "--by", "US-0002")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.status_of(STORY_PATH), "superseded")
        self.assertEqual(self.field(STORY_PATH, "superseded_by"), "US-0002")

    @criterion("US-0092", "AC-2")
    def test_retire_verified_story_needs_successor(self):
        self.second_story()
        self.set_status(STORY_PATH, "verified")
        code, _, err = self.cli("decide", "retire", "US-0001")
        self.assertEqual(code, 2)
        self.assertIn("needs its successor", err)
        self.assertEqual(self.status_of(STORY_PATH), "verified")
        code, out, _ = self.cli("decide", "retire", "US-0001", "--by", "US-0002")
        self.assertEqual(self.status_of(STORY_PATH), "retired")
        self.assertEqual(self.field(STORY_PATH, "superseded_by"), "US-0002")

    @criterion("US-0092", "AC-3")
    def test_discarded_story_is_no_error_retired_without_successor_is(self):
        self.write({STORY_PATH: status(OPEN, "superseded")}, base=False)
        codes = [f.code for f in check.run(project.load(self.root, with_tests=False), with_tests=False)]
        self.assertNotIn(7, codes)
        self.write({STORY_PATH: status(OPEN, "retired")}, base=False)
        codes = [f.code for f in check.run(project.load(self.root, with_tests=False), with_tests=False)]
        self.assertIn(7, codes)

    @criterion("US-0092", "AC-4")
    def test_retire_requirement(self):
        code, out, _ = self.cli("decide", "retire", "REQ-0002")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.status_of(REQ2_PATH), "rejected")
        self.assertIn("commit message: spec: REQ-0002 rejected", out)

    @criterion("US-0092", "AC-4")
    def test_retire_requirement_with_successor_and_implemented(self):
        self.set_status(REQ2_PATH, "implemented")
        code, _, err = self.cli("decide", "retire", "REQ-0002")
        self.assertEqual(code, 2)
        self.assertIn("needs its successor", err)
        code, out, _ = self.cli("decide", "retire", "REQ-0002", "--by", "ADR-0001")
        self.assertEqual(self.status_of(REQ2_PATH), "superseded")
        self.assertEqual(self.field(REQ2_PATH, "superseded_by"), "ADR-0001")

    @criterion("US-0092", "AC-4")
    def test_retire_requirement_of_a_criterion_points_to_the_story(self):
        code, _, err = self.cli("decide", "retire", "REQ-0001")
        self.assertEqual(code, 2)
        self.assertIn("refines a criterion of US-0001: retire the story", err)
        self.assertEqual(self.status_of(REQ_PATH), "proposed")

    @criterion("US-0092", "AC-5")
    def test_successor_must_exist_and_fit(self):
        before = self.text(STORY_PATH)
        for by in ("US-0099", "REQ-0002"):
            code, _, err = self.cli("decide", "retire", "US-0001", "--by", by)
            self.assertEqual(code, 2, by)
            self.assertIn("nothing written", err)
        self.assertEqual(self.text(STORY_PATH), before)

    @criterion("US-0092", "AC-5")
    def test_standard_and_changelog_describe_reject_and_retire(self):
        text = " ".join((ROOT / "hub/standard/en/STANDARD.md").read_text(encoding="utf-8").split())
        self.assertIn("`reject` a proposed ADR", text)
        self.assertIn("`retire` a story or requirement", text)
        self.assertIn("A story `superseded` without `superseded_by` is discarded", text)
        changelog = (ROOT / "hub/CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("hub US-0092", changelog[:changelog.index("## 0.52")])

    # both sides of a supersession (hub US-0095)

    ADR2_PATH = "docs/09-decisions/ADR-0002.md"

    def successor_adr(self, supersedes: str = "ADR-0001") -> None:
        new = (ADR.replace("ADR-0001", "ADR-0002").replace("Store as JSON", "Store as YAML")
               .replace("date: 2026-12-20", f"date: 2026-12-21\nsupersedes: {supersedes}"))
        (self.root / self.ADR2_PATH).write_text(new, encoding="utf-8")

    @criterion("US-0095", "AC-1")
    def test_accept_supersedes_the_old_adr(self):
        self.set_status(ADR_PATH, "accepted")
        self.successor_adr()
        code, out, _ = self.cli("decide", "accept", "ADR-0002")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.status_of(self.ADR2_PATH), "accepted")
        self.assertEqual(self.status_of(ADR_PATH), "superseded")
        self.assertEqual(self.field(ADR_PATH, "superseded_by"), "ADR-0002")
        self.assertIn(f"written: {ADR_PATH}", out)
        self.assertIn(f"written: {self.ADR2_PATH}", out)
        self.assertIn("commit message: spec: ADR-0002 accepted, supersedes ADR-0001\n", out)

    @criterion("US-0095", "AC-2")
    def test_accept_refused_when_the_old_one_is_not_accepted_or_missing(self):
        self.successor_adr()
        for supersedes, why in (("ADR-0001", "which is proposed"), ("ADR-0009", "which does not exist")):
            self.successor_adr(supersedes)
            before = (self.text(ADR_PATH), self.text(self.ADR2_PATH))
            code, _, err = self.cli("decide", "accept", "ADR-0002")
            self.assertEqual(code, 2)
            self.assertIn(why, err)
            self.assertEqual((self.text(ADR_PATH), self.text(self.ADR2_PATH)), before)

    @criterion("US-0095", "AC-2")
    def test_accept_names_a_neighbours_adr_as_hint(self):
        self.successor_adr("acc:ADR-0007")
        _, out, _ = self.cli("decide", "accept", "ADR-0002")
        self.assertEqual(self.status_of(self.ADR2_PATH), "accepted")
        self.assertIn("warning: acc:ADR-0007 belongs to a neighbour", out)

    @criterion("US-0095", "AC-3")
    def test_retire_requirement_by_another_writes_its_supersedes(self):
        code, out, _ = self.cli("decide", "retire", "REQ-0002", "--by", "REQ-0001")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.status_of(REQ2_PATH), "superseded")
        self.assertEqual(self.field(REQ_PATH, "supersedes"), "REQ-0002")
        self.assertIn(f"written: {REQ_PATH}", out)

    @criterion("US-0095", "AC-4")
    def test_standard_and_changelog_describe_both_sides(self):
        text = " ".join((ROOT / "hub/standard/en/STANDARD.md").read_text(encoding="utf-8").split())
        self.assertIn("`accept` an ADR (and sets each ADR it names in `supersedes` to `superseded`", text)
        self.assertIn("adds the requirement to `supersedes` of its successor", text)
        changelog = (ROOT / "hub/CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("hub US-0095", changelog[:changelog.index("## 0.55")])


class ValidateByAcceptance(DecideTest):
    """decide validate without a proof by hand, when every criterion is proven in acceptance (US-0099)."""

    RESULTS = "acceptance/runs/req-results.json"

    def accepted(self, *entries: dict) -> None:
        (self.root / "acceptance/runs").mkdir(parents=True, exist_ok=True)
        (self.root / self.RESULTS).write_text(json.dumps({"results": list(entries)}), encoding="utf-8")

    @staticmethod
    def verdict(ac: str, result: str = "passed", **extra) -> dict:
        return dict({"story": "US-0001", "criterion": ac, "result": result, "level": "acceptance",
                     "execution": "manual", "test": "lokal: acceptance/protocols/2026-12-21-acceptance-US-0001.md"},
                    **extra)

    @criterion("US-0099", "AC-1")
    def test_validated_when_every_criterion_proven_in_acceptance(self):
        self.set_status(STORY_PATH, "verified")
        self.accepted(self.verdict("AC-1"), self.verdict("AC-2"))
        head = lambda: self.text(STORY_PATH).split("\n---\n", 1)[0]   # the front matter
        before = head()
        code, out, err = self.cli("decide", "validate", "US-0001")
        self.assertNotEqual(code, 2, err)   # 1: the gate of this small project is not proven; check says so
        self.assertIn("commit message: accept: US-0001 validated, every criterion proven in acceptance", out)
        self.assertEqual(head(), before.replace("status: verified", "status: validated"))

    @criterion("US-0099", "AC-2")
    def test_refused_naming_the_criteria_not_proven(self):
        self.set_status(STORY_PATH, "verified")
        self.accepted(self.verdict("AC-1"), self.verdict("AC-2", criterion_hash=fingerprint("Was sorted.")))
        code, _, err = self.cli("decide", "validate", "US-0001")
        self.assertEqual(code, 2)
        self.assertIn("AC-2 not proven in acceptance (AC-2: text changed since the verdict)", err)
        self.assertIn("nothing written", err)
        self.assertEqual(self.status_of(STORY_PATH), "verified")
        self.accepted(self.verdict("AC-1"), self.verdict("AC-2", "failed"))
        code, _, err = self.cli("decide", "validate", "US-0001")
        self.assertEqual(code, 2)
        self.assertIn("US-0001: AC-2 not proven in acceptance;", err)
        self.accepted(self.verdict("AC-1"))
        code, _, err = self.cli("decide", "validate", "US-0001")
        self.assertIn("AC-2 not proven", err)
        self.assertEqual(self.status_of(STORY_PATH), "verified")

    @criterion("US-0099", "AC-3")
    def test_one_of_the_two_fields_still_refused(self):
        self.set_status(STORY_PATH, "verified")
        self.accepted(self.verdict("AC-1"), self.verdict("AC-2"))
        code, _, err = self.cli("decide", "validate", "US-0001", "--verification", "by Ann")
        self.assertEqual(code, 2)
        self.assertIn("validate needs --evidence", err)
        (self.root / "docs/accepted.md").write_text("accepted\n", encoding="utf-8")
        code, _, err = self.cli("decide", "validate", "US-0001", "--evidence", "docs/accepted.md")
        self.assertIn("validate needs --evidence", err)
        self.assertEqual(self.status_of(STORY_PATH), "verified")
        code, out, err = self.cli("decide", "validate", "US-0001", "--evidence", "docs/accepted.md",
                                  "--verification", "by Ann")
        self.assertNotEqual(code, 2, err)
        self.assertIn("accept: US-0001 validated by hand", out)

    @criterion("US-0099", "AC-4")
    def test_method_standard_and_changelog(self):
        flat = lambda rel: " ".join((ROOT / rel).read_text(encoding="utf-8").split())
        self.assertIn("or without both when every acceptance criterion is proven in acceptance",
                      flat("hub/standard/en/STANDARD.md"))
        self.assertIn("or without them, after the person's verdicts were transferred, when every acceptance "
                      "criterion is proven in acceptance", flat("specification/standard/en/METHOD.md"))
        changelog = (ROOT / "hub/CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("hub US-0099", changelog[:changelog.index("## 0.59")])


    @criterion("US-0101", "AC-7")
    def test_validated_by_acceptance_is_no_reserved_status(self):
        self.set_status(STORY_PATH, "verified")
        self.run_git("switch", "-q", "-c", "feat/accept")   # error 31 looks at the commits since main
        self.accepted(self.verdict("AC-1"), self.verdict("AC-2"))
        _, out, _ = self.cli("decide", "validate", "US-0001")
        self.assertNotIn("reserved-status", out)
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "accept: US-0001 validated, every criterion proven in acceptance")
        codes = [f.code for f in check.run(project.load(self.root))]
        self.assertNotIn(31, codes)
        self.accepted(self.verdict("AC-1"))   # no longer proven: the status needs the spoke or a proof by hand
        self.assertIn(31, [f.code for f in check.run(project.load(self.root))])

class RetireByDecision(DecideTest):
    """A story retired with a decision as its successor (US-0100)."""

    def field(self, rel: str, key: str):
        return next((l.split(":", 1)[1].strip() for l in self.text(rel).split("---")[1].splitlines()
                     if l.startswith(key + ":")), None)

    @criterion("US-0100", "AC-1")
    def test_open_story_superseded_by_a_decision(self):
        self.set_status(ADR_PATH, "accepted")
        code, out, err = self.cli("decide", "retire", "US-0001", "--by", "ADR-0001")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.status_of(STORY_PATH), "superseded")
        self.assertEqual(self.field(STORY_PATH, "superseded_by"), "ADR-0001")
        self.assertIn("commit message: spec: US-0001 superseded by ADR-0001", out)

    @criterion("US-0100", "AC-1")
    def test_verified_story_retired_by_a_decision(self):
        self.set_status(ADR_PATH, "accepted")
        self.set_status(STORY_PATH, "verified")
        code, out, err = self.cli("decide", "retire", "US-0001", "--by", "ADR-0001")
        self.assertNotEqual(code, 2, err)
        self.assertEqual(self.status_of(STORY_PATH), "retired")
        self.assertEqual(self.field(STORY_PATH, "superseded_by"), "ADR-0001")
        self.assertIn("commit message: spec: US-0001 retired, superseded by ADR-0001", out)

    @criterion("US-0100", "AC-2")
    def test_other_successors_still_refused(self):
        before = self.text(STORY_PATH)
        for by, why in (("REQ-0002", "must be a story or adr"), ("ADR-0009", "no adr ADR-0009"),
                        ("US-0009", "no story US-0009")):
            with self.subTest(by=by):
                code, _, err = self.cli("decide", "retire", "US-0001", "--by", by)
                self.assertEqual(code, 2)
                self.assertIn(why, err)
                self.assertIn("nothing written", err)
                self.assertEqual(self.text(STORY_PATH), before)

    @criterion("US-0100", "AC-3")
    def test_standard_and_changelog(self):
        text = " ".join((ROOT / "hub/standard/en/STANDARD.md").read_text(encoding="utf-8").split())
        self.assertIn("with `--by <successor>`, a story or an ADR,", text)
        changelog = (ROOT / "hub/CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("hub US-0100", changelog[:changelog.index("## 0.60")])
