"""The model as a schema the checker reads (ADR-0034, US-0029)."""

from __future__ import annotations

from support import EPIC, REQUIREMENT, STORY, ProjectTest, replace, req

from docspine import model, render
from docspine.project import load

REQ_PATH = "docs/01-goals/requirements/REQ-0001.md"
STORY_PATH = "docs/01-goals/stories/US-0001.md"
WILL = replace(REQUIREMENT, "obligation: MUST", "obligation: WILL")


@req("REQ-0091")
class ModelAsSchema(ProjectTest):
    def test_kinds_and_folders_come_from_the_model(self):
        self.assertEqual(model.folders()["requirement"], "01-goals/requirements")
        self.assertEqual(set(model.id_kinds()), {"epic", "story", "requirement", "adr", "risk", "experiment"})
        self.assertEqual(model.version(), "1.0")

    def test_a_value_removed_from_the_model_is_reported(self):
        self.assertEqual(self.codes({REQ_PATH: WILL}), [])
        changed = model.bundled()
        changed["kinds"]["requirement"]["fields"]["values"]["obligation"] = ["MUST", "SHOULD"]
        with model.override(changed):
            self.assertEqual(self.codes({REQ_PATH: WILL}), [1])

    def test_a_status_added_to_the_model_is_accepted(self):
        paused = replace(REQUIREMENT, "status: planned", "status: paused")
        self.assertEqual(self.codes({REQ_PATH: paused}), [1])
        changed = model.bundled()
        changed["kinds"]["requirement"]["status"]["paused"] = ["planned"]
        with model.override(changed):
            self.assertEqual(self.codes({REQ_PATH: paused}), [])

    def test_a_required_field_added_to_the_model_is_demanded(self):
        changed = model.bundled()
        changed["kinds"]["epic"]["fields"]["required"].append("owner")
        with model.override(changed):
            findings = self.findings()
        self.assertEqual([(f.code, f.path) for f in findings], [(1, "docs/01-goals/epics/E-CORE.md")])
        self.assertIn("owner", findings[0].message)

    def test_validated_counts_like_verified(self):
        validated = replace(STORY, "status: open", "status: validated")
        findings = self.findings({STORY_PATH: validated})
        self.assertEqual([f.code for f in findings], [6])
        self.assertIn("REQ-0001 is planned", findings[0].message)

    def test_epic_with_validated_stories_is_verified(self):
        self.write({STORY_PATH: replace(STORY, "status: open", "status: validated")})
        stories = load(self.root).of_kind("story")
        self.assertEqual(render.epic_status(stories), "verified")
