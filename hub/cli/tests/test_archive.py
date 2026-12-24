"""Set up a specification anew (hub US-0104, ADR-0055): `archive <folder> --by ADR-NNNN` moves
epics, stories and requirements into the neighbour `alt`, numbering starts again at 0001, and
`renumber` takes a list of pairs."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from support import EPIC, STORY, ProjectTest, criterion, replace
from test_requirement_epic import requirement

CLI = Path(__file__).resolve().parents[1]
STORIES = "docs/01-goals/stories"
ADR = """\
---
id: ADR-0001
title: Die Spezifikation neu aufsetzen
status: {status}
date: 2026-12-24
---

## Kontext

Gewachsen.
"""
EXPERIMENT = """\
---
id: EXP-0001
title: Probe
status: open
story: US-0001
---

Probe zu US-0001.
"""
CHAPTER = """\
# Konzepte

Siehe [US-0001](01-goals/stories/US-0001.md) und REQ-0001, nicht US-00011.
"""


def story(ident: str, status: str, reqs: str = "[]", epic: str = "E-CORE") -> str:
    text = replace(STORY, "id: US-0001", f"id: {ident}")
    text = replace(replace(text, "requirements: [REQ-0001]", f"requirements: {reqs}"), "status: open", f"status: {status}")
    return replace(text, "epic: E-CORE", f"epic: {epic}")


class Archive(ProjectTest):
    """A project whose stories and requirements are on main; the archive is made on a branch."""

    def spine(self, *argv: str):
        env = dict(os.environ, PYTHONPATH=str(CLI))
        done = subprocess.run([sys.executable, "-m", "docspine", "--root", str(self.root), *argv],
                              capture_output=True, text=True, env=env)
        return done.returncode, done.stdout + done.stderr

    def setUp(self, adr_status: str = "accepted"):
        super().setUp()
        self.commit({f"{STORIES}/US-0001.md": story("US-0001", "verified", "[REQ-0001]"),
                     f"{STORIES}/US-0002.md": story("US-0002", "open"),
                     "docs/01-goals/requirements/REQ-0001.md": requirement("REQ-0001", status="implemented",
                                                                           extra="\nevidence: [src]\nverification: by hand"),
                     "docs/09-decisions/ADR-0001.md": ADR.format(status=adr_status),
                     "docs/01-goals/experiments/EXP-0001.md": EXPERIMENT,
                     "docs/08-concepts.md": CHAPTER, "src/App.java": "// builds US-0001\n"})
        (self.root / "src").mkdir(exist_ok=True)
        self.spine("render")
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "main")
        self.run_git("checkout", "-q", "-b", "spec/neu")

    def text(self, rel: str) -> str:
        return (self.root / rel).read_text(encoding="utf-8")

    @criterion("US-0104", "AC-1")
    def test_moves_into_the_neighbour_and_rewrites_references(self):
        code, out = self.spine("archive", "archiv", "--by", "ADR-0001")
        self.assertEqual(code, 0, out)
        for rel in ("docs/01-goals/stories/US-0001.md", "docs/01-goals/stories/US-0002.md",
                    "docs/01-goals/requirements/REQ-0001.md", "docs/01-goals/epics/E-CORE.md"):
            self.assertFalse((self.root / rel).exists(), rel)
            self.assertTrue((self.root / "archiv" / rel).is_file(), rel)
        self.assertIn("neighbours:\n  alt: archiv", self.text(".spine/PROFILE.md"))
        self.assertTrue((self.root / "archiv/.spine/PROFILE.md").is_file())
        chapter = self.text("docs/08-concepts.md")
        self.assertIn("[alt:US-0001](../archiv/docs/01-goals/stories/US-0001.md)", chapter)
        self.assertIn("und alt:REQ-0001, nicht US-00011.", chapter)
        self.assertIn("story: alt:US-0001", self.text("docs/01-goals/experiments/EXP-0001.md"))
        self.assertIn("Probe zu alt:US-0001.", self.text("docs/01-goals/experiments/EXP-0001.md"))
        self.assertIn("still names an archived ID, adjust by hand (as alt:ID): src/App.java", out)
        self.assertEqual(self.text("src/App.java"), "// builds US-0001\n")   # outside docs/ only reported
        self.assertIn("commit message: spec: specification archived into archiv, anew from 0001 (ADR-0001)", out)

    @criterion("US-0104", "AC-1")
    def test_dry_run_writes_nothing(self):
        code, out = self.spine("archive", "archiv", "--by", "ADR-0001", "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("would write: archiv/docs/01-goals/stories/US-0001.md", out)
        self.assertFalse((self.root / "archiv").exists())
        self.assertTrue((self.root / STORIES / "US-0001.md").is_file())

    @criterion("US-0104", "AC-2")
    def test_numbers_start_again_without_status_transition(self):
        self.assertEqual(self.spine("archive", "archiv", "--by", "ADR-0001")[0], 0)
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "archived")
        code, out = self.spine("next-id", "US")
        self.assertEqual((code, out.strip()), (0, "US-0001"))
        self.write({"docs/01-goals/epics/E-NEU.md": EPIC.replace("E-CORE", "E-NEU"),
                    f"{STORIES}/US-0001.md": story("US-0001", "open", epic="E-NEU")}, base=False)
        self.assertEqual(self.spine("next-id", "US")[1].strip(), "US-0002")
        self.spine("render")
        code, out = self.spine("check", "--without-tests")
        self.assertNotIn("status-transition", out)
        self.assertEqual(code, 0, out)
        # in the same commit as the archive, too
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "new story")
        code, out = self.spine("check", "--without-tests")
        self.assertEqual(code, 0, out)

    @criterion("US-0104", "AC-2")
    def test_a_changed_story_on_the_branch_is_still_checked(self):
        """Only a file whose earlier content lies unchanged in the archive counts as archived."""
        self.write({f"{STORIES}/US-0001.md": story("US-0001", "open", "[REQ-0001]")}, base=False)
        code, out = self.spine("check", "--without-tests")
        self.assertIn("status-transition", out)

    @criterion("US-0104", "AC-4")
    def test_refuses_without_the_decision_of_the_person(self):
        code, out = self.spine("archive", "archiv")
        self.assertEqual(code, 2, out)
        self.assertIn("archive needs the decision of the person: --by ADR-NNNN", out)
        code, out = self.spine("archive", "archiv", "--by", "ADR-0009")
        self.assertIn("no ADR ADR-0009", out)
        self.assertFalse((self.root / "archiv").exists())
        self.assertTrue((self.root / STORIES / "US-0001.md").is_file())


class ArchiveProposed(Archive):
    def setUp(self):
        super().setUp(adr_status="proposed")

    @criterion("US-0104", "AC-4")
    def test_refuses_with_an_open_decision(self):
        code, out = self.spine("archive", "archiv", "--by", "ADR-0001")
        self.assertEqual(code, 2, out)
        self.assertIn("ADR-0001 is proposed, not accepted: the person decides first", out)
        self.assertFalse((self.root / "archiv").exists())

    # the tests of the parent need an accepted ADR
    test_moves_into_the_neighbour_and_rewrites_references = None
    test_dry_run_writes_nothing = None
    test_numbers_start_again_without_status_transition = None
    test_a_changed_story_on_the_branch_is_still_checked = None
    test_refuses_without_the_decision_of_the_person = None


class RenumberList(ProjectTest):
    def spine(self, *argv: str):
        env = dict(os.environ, PYTHONPATH=str(CLI))
        done = subprocess.run([sys.executable, "-m", "docspine", "--root", str(self.root), *argv],
                              capture_output=True, text=True, env=env)
        return done.returncode, done.stdout + done.stderr

    @criterion("US-0104", "AC-3")
    def test_overlapping_numbers_in_one_step(self):
        self.write({f"{STORIES}/US-0001.md": story("US-0001", "open", "[REQ-0001]"),
                    f"{STORIES}/US-0002.md": story("US-0002", "open").replace("helps.", "helps. See US-0003."),
                    f"{STORIES}/US-0003.md": story("US-0003", "open").replace("helps.", "helps. After US-0002.")})
        code, out = self.spine("renumber", "US-0002", "US-0001", "US-0003", "US-0002", "US-0001", "US-0003")
        self.assertEqual(code, 0, out)
        one, two, three = (self.text(f"{STORIES}/US-000{n}.md") for n in (1, 2, 3))
        self.assertIn("id: US-0001", one)
        self.assertIn("See US-0002.", one)     # the old US-0002 referred to the old US-0003
        self.assertIn("id: US-0002", two)
        self.assertIn("After US-0001.", two)
        self.assertIn("id: US-0003", three)
        self.assertIn("requirements: [REQ-0001]", three)

    @criterion("US-0104", "AC-3")
    def test_refuses_a_collision_with_an_id_that_stays(self):
        self.write({f"{STORIES}/US-0002.md": story("US-0002", "open")})
        code, out = self.spine("renumber", "US-0002", "US-0003", "US-0001", "US-0002")
        self.assertEqual(code, 0, out)
        code, out = self.spine("renumber", "US-0003", "US-0002", "REQ-0001", "REQ-0005")
        self.assertEqual(code, 2, out)
        self.assertIn("'US-0002' already exists and is not renumbered itself", out)

    def text(self, rel: str) -> str:
        return (self.root / rel).read_text(encoding="utf-8")
