"""Requirements belong to an epic (hub US-0102, ADR-0054): the field `epic` at a requirement, the
valid requirements on the page of the epic, and the duty that a criterion names a requirement,
switched on in the profile."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from support import EPIC, PROFILE, REQUIREMENT, STORY, ProjectTest, criterion, replace

from docspine import project, render

CLI = Path(__file__).resolve().parents[1]
STORY_PATH = "docs/01-goals/stories/US-0001.md"
OTHER_PATH = "docs/01-goals/stories/US-0002.md"
EPIC_PATH = "docs/01-goals/epics/E-CORE.md"
SHOP_PATH = "docs/01-goals/epics/E-SHOP.md"
REQ_PATH = "docs/01-goals/requirements/REQ-0001.md"
REQ2_PATH = "docs/01-goals/requirements/REQ-0002.md"
REQ3_PATH = "docs/01-goals/requirements/REQ-0003.md"


def requirement(ident: str, status: str = "planned", epic: str = None, extra: str = "") -> str:
    text = replace(REQUIREMENT, "id: REQ-0001", f"id: {ident}")
    text = replace(text, "status: planned", f"status: {status}" + (f"\nepic: {epic}" if epic else "") + extra)
    return replace(text, "## REQ-0001", f"## {ident}")


def story(ident: str, status: str = "open", epic: str = "E-CORE", reqs: str = "[]", rows=()) -> str:
    text = replace(STORY, "id: US-0001", f"id: {ident}")
    text = replace(replace(text, "requirements: [REQ-0001]", f"requirements: {reqs}"), "status: open", f"status: {status}")
    text = replace(text, "epic: E-CORE", f"epic: {epic}")
    if rows:
        text += ("\n## Acceptance criteria\n\n| Criterion | Text | Refined by |\n|---|---|---|\n"
                 + "\n".join(f"| {ac} | {t} | {r} |" for ac, t, r in rows) + "\n")
    return text


SHOP = replace(EPIC, "E-CORE", "E-SHOP").replace("title: Core", "title: Shop")


class RequirementEpic(ProjectTest):
    """A project whose behaviour lives in requirements per epic; checked through the command line."""

    def spine(self, *argv: str):
        env = dict(os.environ, PYTHONPATH=str(CLI))
        done = subprocess.run([sys.executable, "-m", "docspine", "--root", str(self.root), *argv],
                              capture_output=True, text=True, env=env)
        return done.returncode, done.stdout, done.stderr

    def checked(self, files: dict):
        """Write the project, render it and check it as the person does; (exit code, output)."""
        self.write(files)
        code, out, err = self.spine("render")
        self.assertEqual(code, 0, out + err)
        code, out, err = self.spine("check", "--without-tests")
        return code, out + err

    def setUp(self):
        super().setUp()
        self.write({})
        (self.root / REQ_PATH).unlink()   # each test writes its own requirements

    @criterion("US-0102", "AC-1")
    def test_a_requirement_names_its_epic(self):
        code, out = self.checked({SHOP_PATH: SHOP, REQ_PATH: requirement("REQ-0001", epic="E-SHOP"),
                                  STORY_PATH: story("US-0001")})
        self.assertEqual(code, 0, out)
        self.assertIn("OK", out)

    @criterion("US-0102", "AC-1")
    def test_unknown_epic_is_error_3(self):
        code, out = self.checked({REQ_PATH: requirement("REQ-0001", epic="E-NONE"), STORY_PATH: story("US-0001")})
        self.assertEqual(code, 1, out)
        self.assertIn("REQ-0001.md: unknown-reference (error 3): 'epic' refers to epic 'E-NONE'", out)

    @criterion("US-0102", "AC-1")
    def test_requirement_without_epic_and_story_is_a_hint(self):
        files = {REQ_PATH: requirement("REQ-0001"), STORY_PATH: story("US-0001"),
                 REQ2_PATH: requirement("REQ-0002", status="superseded",
                                        extra="\nsuperseded_by: REQ-0001")}
        code, out = self.checked(files)
        self.assertEqual(code, 0, out)   # a hint, not an error: a requirement on its own is allowed
        self.assertIn("requirement-without-home: docs/01-goals/requirements/REQ-0001.md: REQ-0001 names no epic", out)
        self.assertNotIn("REQ-0002.md: requirement-without-home", out)   # superseded needs no home
        # named in a criterion of a story, it has a home
        files[STORY_PATH] = story("US-0001", rows=[("AC-1", "It works.", "REQ-0001")])
        code, out = self.checked(files)
        self.assertNotIn("requirement-without-home", out)

    @criterion("US-0102", "AC-2")
    def test_story_of_another_epic_lists_it(self):
        files = {SHOP_PATH: SHOP, REQ_PATH: requirement("REQ-0001", epic="E-SHOP"),
                 STORY_PATH: story("US-0001", reqs="[REQ-0001]")}
        code, out = self.checked(files)
        self.assertEqual(code, 1, out)
        self.assertIn("REQ-0001.md: requirement-epic-mismatch (error 44): requirement names epic E-SHOP, "
                      "but US-0001 of epic E-CORE lists it in 'requirements'", out)
        files[STORY_PATH] = story("US-0001", epic="E-SHOP", reqs="[REQ-0001]")
        code, out = self.checked(files)
        self.assertNotIn("requirement-epic-mismatch", out)

    @criterion("US-0102", "AC-3")
    def test_epic_page_lists_its_valid_requirements(self):
        files = {SHOP_PATH: SHOP,
                 REQ_PATH: requirement("REQ-0001", status="implemented", epic="E-SHOP"),
                 REQ2_PATH: requirement("REQ-0002", status="superseded", epic="E-SHOP",
                                        extra="\nsuperseded_by: REQ-0003"),
                 REQ3_PATH: requirement("REQ-0003", epic="E-SHOP", extra="\nsupersedes: REQ-0002"),
                 "docs/01-goals/requirements/REQ-0004.md": requirement("REQ-0004", status="rejected", epic="E-SHOP"),
                 STORY_PATH: story("US-0001", rows=[("AC-1", "It works.", "REQ-0003")])}
        self.checked(files)
        page = (self.root / SHOP_PATH).read_text(encoding="utf-8")
        self.assertIn("## Requirements\n\n<!-- generated:requirements -->\n| REQ | Statement | Status |", page)
        self.assertIn("| [REQ-0001](../requirements/REQ-0001.md) | The system shall do something. | implemented |", page)
        self.assertIn("| [REQ-0003](../requirements/REQ-0003.md) |", page)
        self.assertNotIn("REQ-0002", page)
        self.assertNotIn("REQ-0004", page)
        context = (self.root / REQ_PATH).read_text(encoding="utf-8")
        self.assertIn("**Context:** Epic [E-SHOP](../epics/E-SHOP.md) — Shop", context)
        # an epic without requirements gets no region
        self.assertNotIn("generated:requirements", (self.root / EPIC_PATH).read_text(encoding="utf-8"))

    @criterion("US-0102", "AC-3")
    def test_requirements_of_its_stories_count_for_the_epic(self):
        """Without the field, a requirement listed by a story counts for the epic of that story."""
        self.checked({REQ_PATH: requirement("REQ-0001"), STORY_PATH: story("US-0001", reqs="[REQ-0001]")})
        page = (self.root / EPIC_PATH).read_text(encoding="utf-8")
        self.assertIn("| [REQ-0001](../requirements/REQ-0001.md) |", page)

    @criterion("US-0102", "AC-4")
    def test_criterion_names_a_requirement_of_another_epic(self):
        files = {SHOP_PATH: SHOP, REQ_PATH: requirement("REQ-0001", epic="E-SHOP"),
                 STORY_PATH: story("US-0001", rows=[("AC-1", "Pays by card.", "REQ-0001")]),
                 OTHER_PATH: story("US-0002", epic="E-SHOP", rows=[("AC-1", "Pays again.", "REQ-0001")])}
        code, out = self.checked(files)
        self.assertEqual(code, 0, out)
        context = (self.root / REQ_PATH).read_text(encoding="utf-8")
        self.assertIn("named in: [US-0001](../stories/US-0001.md), [US-0002](../stories/US-0002.md)", context)

    @criterion("US-0102", "AC-5")
    def test_implemented_requirement_with_epic_needs_its_proof(self):
        files = {SHOP_PATH: SHOP, REQ_PATH: requirement("REQ-0001", status="implemented", epic="E-SHOP"),
                 STORY_PATH: story("US-0001", status="verified", rows=[("AC-1", "Pays.", "REQ-0001")]),
                 "req-results.json": json.dumps({"results": []})}
        self.write(files)
        self.spine("render")
        code, out, err = self.spine("check")
        self.assertEqual(code, 1, out + err)
        self.assertIn("REQ-0001.md: implemented-without-proof (error 8)", out + err)
        files["req-results.json"] = json.dumps({"results": [{"req": "REQ-0001", "result": "passed",
                                                             "level": "system"}]})
        self.write(files)
        self.spine("render", "--complete")
        code, out, err = self.spine("check")
        self.assertNotIn("implemented-without-proof", out + err)

    @criterion("US-0102", "AC-6")
    def test_profile_switches_on_the_duty_to_name_a_requirement(self):
        rows = [("AC-1", "Pays.", "REQ-0001"), ("AC-2", "Shows a receipt.", "—")]
        files = {REQ_PATH: requirement("REQ-0001"),
                 STORY_PATH: story("US-0001", status="planned", rows=rows),
                 OTHER_PATH: story("US-0002", status="verified", rows=[("AC-1", "Old.", "—")])}
        code, out = self.checked(files)
        self.assertNotIn("criterion-without-requirement", out)   # without the entry nothing changes
        files[".spine/PROFILE.md"] = PROFILE.replace("model:", "criteria_need_requirements: true\nmodel:")
        code, out = self.checked(files)
        self.assertEqual(code, 1, out)
        self.assertIn("US-0001.md: criterion-without-requirement (error 45): AC-2 names no requirement", out)
        self.assertNotIn("AC-1 names no requirement", out)
        self.assertNotIn("US-0002.md: criterion-without-requirement", out)   # finished stories are exempt
        for status in ("open", "in-progress"):
            files[STORY_PATH] = story("US-0001", status=status, rows=rows)
            code, out = self.checked(files)
            self.assertEqual("US-0001.md: criterion-without-requirement" in out, status == "in-progress", out)

    @criterion("US-0102", "AC-6")
    def test_superseded_criterion_is_exempt(self):
        files = {".spine/PROFILE.md": PROFILE.replace("model:", "criteria_need_requirements: true\nmodel:"),
                 REQ_PATH: requirement("REQ-0001"),
                 STORY_PATH: story("US-0001", status="in-progress", rows=[("AC-1", "Old way.", "—")]),
                 OTHER_PATH: story("US-0002", status="planned", rows=[("AC-1", "New way.", "REQ-0001")])
                 .replace("status: planned", "status: planned\nsupersedes_criteria: [US-0001 AC-1]")}
        code, out = self.checked(files)
        self.assertNotIn("criterion-without-requirement", out)

    @criterion("US-0102", "AC-6")
    def test_profile_value_must_be_true_or_false(self):
        code, out = self.checked({REQ_PATH: requirement("REQ-0001"), STORY_PATH: story("US-0001", reqs="[REQ-0001]"),
                                  ".spine/PROFILE.md": PROFILE.replace("model:", "criteria_need_requirements: yes please\nmodel:")})
        self.assertIn("field 'criteria_need_requirements' must be true or false", out)

    @criterion("US-0102", "AC-7")
    def test_query_gives_epic_and_its_requirements(self):
        self.write({SHOP_PATH: SHOP, REQ_PATH: requirement("REQ-0001", epic="E-SHOP"),
                    REQ2_PATH: requirement("REQ-0002"),
                    REQ3_PATH: requirement("REQ-0003", status="rejected", epic="E-SHOP"),
                    STORY_PATH: story("US-0001", reqs="[REQ-0002]")})
        code, out, err = self.spine("query", "requirement")
        self.assertEqual(code, 0, err)
        epics = {item["id"]: item["epic"] for item in json.loads(out)}
        self.assertEqual(epics, {"REQ-0001": "E-SHOP", "REQ-0002": "E-CORE", "REQ-0003": "E-SHOP"})
        code, out, err = self.spine("query", "epic")
        self.assertEqual(code, 0, err)
        reqs = {item["id"]: item["requirements"] for item in json.loads(out)}
        self.assertEqual(reqs, {"E-CORE": ["REQ-0002"], "E-SHOP": ["REQ-0001"]})
