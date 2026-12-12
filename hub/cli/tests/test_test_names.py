"""IDs in test names with underscores, and a warning for names that look like IDs (US-0062)."""

from __future__ import annotations

from pathlib import Path

from support import ProjectTest, criterion
from test_levels import report, story

from docspine import check, project

STORY_PATH = "docs/01-goals/stories/US-0001.md"
REPO = Path(__file__).resolve().parents[3]


class Names(ProjectTest):
    def load(self, *cases: tuple):
        self.write({STORY_PATH: story("in-progress", "| AC-1 | Shows up. | — |", "| AC-3 | Sums up. | — |"),
                    "target/reports/TEST-s.xml": report(*cases)})
        return project.load(self.root)


@criterion("US-0062", "AC-1")
class CriterionWithUnderscores(Names):
    def test_method_name_proves_the_criterion(self):
        loaded = self.load(("app.OrderTest", "US_0001_AC3_sumsUp"))
        self.assertEqual([(r.story, r.criterion) for r in loaded.acceptance], [("US-0001", "AC-3")])

    def test_same_outcome_as_with_hyphens(self):
        under = check.criteria_status(self.load(("app.OrderTest", "US_0001_AC1_showsUp")),
                                      project.load(self.root).by_id("story")["US-0001"])
        hyphen = check.criteria_status(self.load(("app.OrderTest", "US-0001 AC-1: shows up")),
                                       project.load(self.root).by_id("story")["US-0001"])
        self.assertEqual(under, hyphen)

    def test_story_in_the_class_name(self):
        loaded = self.load(("app.US_0001_OrderTest", "AC_test"))
        self.assertEqual([(r.story, r.criterion) for r in loaded.acceptance], [("US-0001", None)])

    def test_criterion_with_underscore_before_the_number(self):
        loaded = self.load(("app.OrderTest", "US_0001_AC_3_sumsUp"))
        self.assertEqual([r.criterion for r in loaded.acceptance], ["AC-3"])


@criterion("US-0062", "AC-2")
class RequirementWithUnderscores(Names):
    def test_counts_like_with_a_hyphen(self):
        loaded = self.load(("app.OrderTest", "REQ_0001_sums"), ("app.OrderTest", "REQ-0002: sums"))
        self.assertEqual([r.req for r in loaded.results], ["REQ-0001", "REQ-0002"])


@criterion("US-0062", "AC-3")
class WarnsAboutUnreadIds(Names):
    def test_forms_not_read(self):
        for name in ("US0001 shows", "us-0001 AC-1: shows", "US_1_AC1_shows", "REQ1 sums", "US-0001_AC1_x"):
            loaded = self.load(("app.OrderTest", name))
            self.assertEqual(len(loaded.warnings), 1, name)
            self.assertIn(f"app.OrderTest.{name}", loaded.warnings[0])
            self.assertIn("permitted: US-NNNN AC-n, US_NNNN_ACn, REQ-NNNN, REQ_NNNN", loaded.warnings[0])

    def test_forms_read_give_no_warning(self):
        loaded = self.load(("app.OrderTest", "US-0001 AC-1: shows"), ("app.OrderTest", "US_0001_AC3_sums"),
                           ("app.OrderTest", "REQ_0001_x"), ("app.UserServiceTest", "status123 bus42"))
        self.assertEqual(loaded.warnings, [])

    def test_a_warning_is_no_error(self):
        loaded = self.load(("app.OrderTest", "US0001 shows"))
        self.assertTrue(loaded.warnings)
        self.assertNotIn(10, {f.code for f in check.run(loaded)})


@criterion("US-0062", "AC-4")
class NamesTheCause(Names):
    def test_display_name_and_guides(self):
        warning = self.load(("app.OrderTest", "US0001 shows")).warnings[0]
        self.assertIn("may not write the display name into the report", warning)
        self.assertIn("integrations/", warning)


@criterion("US-0062", "AC-5")
class InTheStandard(ProjectTest):
    def test_both_forms_and_their_purpose(self):
        text = (REPO / "hub/standard/en/STANDARD.md").read_text(encoding="utf-8")
        self.assertIn("`US-0012 AC-3: …`", text)
        self.assertIn("`US_0012_AC3_…`", text)
        self.assertIn("`REQ_0012_…`", text)
        self.assertIn("a Java method name under Surefire 2", text)
