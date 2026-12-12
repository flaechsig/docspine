"""Which tests prove the criteria of a story (US-0067)."""

from __future__ import annotations

from support import ProjectTest, criterion
from test_cli import run_main
from test_levels import profile, report, story

STORY_PATH = "docs/01-goals/stories/US-0001.md"
LEVELS = 'test_levels:\n  component: ["*.domain.*"]\n  system: ["*.ui.*"]\n'


class Proof(ProjectTest):
    def proof(self, *cases, criteria=("| AC-1 | Shows up. | — |", "| AC-2 | Sums up. | — |")):
        self.write({".spine/PROFILE.md": profile(LEVELS), STORY_PATH: story("in-progress", *criteria),
                    "target/reports/TEST-s.xml": report(*cases)})
        return run_main("--root", str(self.root), "proof", "US-0001")


@criterion("US-0067", "AC-1")
class TestsPerCriterion(Proof):
    def test_result_level_and_report(self):
        code, out, _ = self.proof(("app.ui.OrderWindowTest", "US-0001 AC-1: shows"),
                                  ("app.domain.OrderTest", "US_0001_AC1_shows"))
        self.assertEqual(code, 0)
        self.assertIn("US-0001 AC-1: proven\n", out)
        self.assertIn("  passed  system      app.ui.OrderWindowTest.US-0001 AC-1: shows  "
                      "(target/reports/TEST-s.xml)", out)
        self.assertIn("  passed  component   app.domain.OrderTest.US_0001_AC1_shows", out)

    def test_below_the_level_and_failed(self):
        code, out, _ = self.proof(("app.domain.OrderTest", "US-0001 AC-1: shows"))
        self.assertIn("US-0001 AC-1: proven only below level system", out)

    def test_via_a_requirement(self):
        self.write({"docs/01-goals/requirements/REQ-0001.md": None})
        code, out, _ = self.proof(("app.ui.OrderWindowTest", "REQ-0001: sums"),
                                  criteria=("| AC-1 | Shows up. | REQ-0001 |",))
        self.assertIn("  via REQ-0001: passed  system      app.ui.OrderWindowTest.REQ-0001: sums", out)

    def test_unknown_story(self):
        self.write({})
        code, _, err = run_main("--root", str(self.root), "proof", "US-0099")
        self.assertEqual((code, err.strip()), (2, "spine: proof: no story US-0099"))


@criterion("US-0067", "AC-2")
class WithoutTest(Proof):
    def test_says_so_with_the_forms(self):
        code, out, _ = self.proof(("app.ui.OrderWindowTest", "US-0001 AC-1: shows"))
        self.assertIn("US-0001 AC-2: no test\n  no test names US-0001 AC-2; permitted in a test name: "
                      "US-NNNN AC-n, US_NNNN_ACn, REQ-NNNN, REQ_NNNN", out)
