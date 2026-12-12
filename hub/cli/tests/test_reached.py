"""The level the criteria of a story reached, next to its status (US-0065)."""

from __future__ import annotations

from support import PROFILE, STORY, ProjectTest, criterion
from test_levels import profile, report, story

from docspine import check, project, render

STORY_PATH = "docs/01-goals/stories/US-0001.md"
LEVELS = 'test_levels:\n  component: ["*.domain.*"]\n  integration: ["*.store.*"]\n  system: ["*.ui.*"]\n'
CRITERIA = ("| AC-1 | Shows up. | — |", "| AC-2 | Sums up. | — |", "| AC-3 | Keeps it. | — |")
CLASS = {"component": "app.domain.OrderTest", "integration": "app.store.OrderStoreTest",
         "system": "app.ui.OrderWindowTest", None: "app.OrderTest"}


class Reached(ProjectTest):
    language = "en"

    def render(self, *levels, status="in-progress", criteria=CRITERIA):
        """One passing test per criterion at the given level; a level "-" means no test."""
        cases = [(CLASS[lv], f"US-0001 AC-{i}: x") for i, lv in enumerate(levels, 1) if lv != "-"]
        cases.append(("app.OtherTest", "US-0002 AC-1: x"))  # test results exist, else the level stays
        self.write({".spine/PROFILE.md": profile(LEVELS).replace("language: en", f"language: {self.language}"),
                    STORY_PATH: story(status, *criteria), "target/reports/TEST-s.xml": report(*cases)})
        render.run(project.load(self.root))
        head = (self.root / STORY_PATH).read_text(encoding="utf-8").split("<!-- generated:head -->")[1]
        overview = (self.root / "docs/01-goals/README.md").read_text(encoding="utf-8")
        row = next(line for line in overview.splitlines() if line.startswith("| [US-0001]"))
        return head.split("<!-- /generated -->")[0].strip().splitlines()[-1], row


@criterion("US-0065", "AC-1")
class LowestLevel(Reached):
    def test_in_head_and_overview(self):
        head, row = self.render("component", "component", "component")
        self.assertTrue(head.endswith("Status: 🟡 in progress · level: component"), head)
        self.assertTrue(row.endswith("| 🟡 in progress · level: component |"), row)

    def test_in_the_project_language(self):
        self.language = "de"
        head, _ = self.render("system", "system", "system")
        self.assertTrue(head.endswith("· Stufe: system"), head)

    def test_requirement_of_a_criterion_counts(self):
        self.write({})
        head, _ = self.render("integration", "integration", "integration")
        self.assertIn("level: integration", head)


@criterion("US-0065", "AC-2")
class NextLevel(Reached):
    def test_how_many_reach_the_next(self):
        head, row = self.render("integration", "component", "system")
        self.assertTrue(head.endswith("· level: component, integration 2/3"), head)
        self.assertIn("· level: component, integration 2/3 |", row)


@criterion("US-0065", "AC-3")
class WithoutTest(Reached):
    def test_no_test_is_the_lowest(self):
        head, _ = self.render("-", "component", "component")
        self.assertTrue(head.endswith("· level: no test, component 2/3"), head)

    def test_german(self):
        """Without any test result the level stays as it was (AView); here another story has one."""
        self.language = "de"
        head, _ = self.render("-", "-", "-")
        self.assertTrue(head.endswith("· Stufe: ohne Test"), head)

    def test_passing_without_level(self):
        head, _ = self.render(None, None, None)
        self.assertTrue(head.endswith("· level: no level"), head)


@criterion("US-0065", "AC-4")
class NoLevel(Reached):
    def test_from_verified_on(self):
        head, row = self.render("system", "system", "system", status="verified")
        self.assertNotIn("level:", head + row)

    def test_story_without_criteria(self):
        head, row = self.render(criteria=())
        self.assertNotIn("level:", head + row)


class AView(Reached):
    """Like the gate column, the level depends on test results: not compared, kept without them."""

    def test_kept_without_test_results_and_not_compared(self):
        self.render("component", "component", "system")
        before = (self.root / STORY_PATH).read_text(encoding="utf-8")
        (self.root / "target/reports/TEST-s.xml").unlink()
        render.run(project.load(self.root))
        self.assertEqual((self.root / STORY_PATH).read_text(encoding="utf-8"), before)
        self.assertEqual(check.run(project.load(self.root, with_tests=False), with_tests=False), [])

    def test_changed_level_is_not_stale(self):
        self.render("component", "component", "component")
        self.write({"target/reports/TEST-s.xml": report((CLASS["system"], "US-0001 AC-1: x"))}, base=False)
        self.assertEqual(render.stale(project.load(self.root)), [])
