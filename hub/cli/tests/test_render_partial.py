"""render leaves a cell at proven that a partial test run says nothing about; render --complete writes
it down, and check reports a cell that promises more than the results (US-0084)."""

from __future__ import annotations

import contextlib
import io
import os
import time
from pathlib import Path

from support import ProjectTest, criterion
from test_criteria import STORY_PATH, ac, results, table_story
from test_levels import profile
from test_reached import LEVELS

from docspine import check, project
from docspine.__main__ import main

STORY = table_story("in-progress", "| AC-1 | Shows up. | — |", "| AC-2 | Goes away. | — |")
ROOT = Path(__file__).resolve().parents[3]  # the monorepo


def accepted(criterion: str, result: str = "passed") -> dict:
    return ac(criterion, result, level="acceptance", execution="automated")


class RenderPartial(ProjectTest):
    def setUp(self):
        super().setUp()
        self.commit({".spine/PROFILE.md": profile(LEVELS), "src/app.py": "print('v1')\n", STORY_PATH: STORY})
        self.run_tests(ac("AC-1"), ac("AC-2"), accepted("AC-1"), accepted("AC-2"))
        self.cli("render")
        self.proven = self.story()

    def run_tests(self, *entries) -> None:
        (self.root / "req-results.json").write_text(results(*entries), encoding="utf-8")

    def cli(self, *argv: str):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = main(["--root", str(self.root), *argv])
        return code, out.getvalue()

    def story(self) -> str:
        return (self.root / STORY_PATH).read_text(encoding="utf-8")

    def rows(self, text: str) -> list:
        return [l for l in text.splitlines() if l.startswith("| AC-")]

    def head(self, text: str) -> str:
        return next(l for l in text.splitlines() if "Status" in l)

    def test_both_columns_proven_after_a_complete_run(self):
        self.assertTrue(all(r.count("✅ proven") == 2 for r in self.rows(self.proven)), self.rows(self.proven))
        self.assertIn("· level: system", self.head(self.proven))

    @criterion("US-0084", "AC-1")
    def test_partial_run_leaves_proven_cells(self):
        self.run_tests(ac("AC-1"), accepted("AC-1"))  # only the tests of AC-1 ran
        self.cli("render")
        self.assertEqual(self.rows(self.story()), self.rows(self.proven))

    @criterion("US-0084", "AC-1")
    def test_too_low_leaves_a_proven_cell(self):
        self.run_tests(ac("AC-1"), ac("AC-2", level="component"), accepted("AC-1"), accepted("AC-2"))
        self.cli("render")
        self.assertEqual(self.rows(self.story()), self.rows(self.proven))
        self.assertNotIn("⚠️", self.story())

    @criterion("US-0084", "AC-1")
    def test_partial_run_leaves_the_level(self):
        self.run_tests(ac("AC-1", level="component"), accepted("AC-1"))
        self.cli("render")
        self.assertEqual(self.head(self.story()), self.head(self.proven))

    @criterion("US-0084", "AC-1")
    def test_red_is_written(self):
        self.run_tests(ac("AC-2", "failed"), accepted("AC-2", "failed"))
        self.cli("render")
        rows = self.rows(self.story())
        self.assertEqual(rows[1].count("❌"), 2, rows[1])
        self.assertEqual(rows[0], self.rows(self.proven)[0])

    @criterion("US-0084", "AC-1")
    def test_cells_not_proven_are_written(self):
        self.run_tests(ac("AC-1", "failed"))
        self.cli("render")
        self.run_tests(ac("AC-2"))  # says nothing about AC-1, whose cell is red
        self.cli("render")
        self.assertIn("— no test", self.rows(self.story())[0])

    @criterion("US-0084", "AC-2")
    def test_render_names_the_cells_it_left(self):
        self.run_tests(ac("AC-1"), accepted("AC-1"))
        _, out = self.cli("render")
        hint = next(l for l in out.splitlines() if l.startswith("warning: left"))
        self.assertIn("left 2 cell(s) in 1 stories at proven", hint)
        self.assertIn("'render --complete'", hint)

    @criterion("US-0084", "AC-2")
    def test_no_hint_after_a_complete_run(self):
        _, out = self.cli("render")
        self.assertNotIn("warning: left", out)

    @criterion("US-0084", "AC-3")
    def test_complete_writes_cells_down(self):
        self.run_tests(ac("AC-1", level="component"), accepted("AC-1"))
        _, out = self.cli("render", "--complete")
        rows = self.rows(self.story())
        self.assertIn("| — no test | — gate suffices |", rows[1])   # acceptance: kind gate (ADR-0056)
        self.assertIn("⚠️ no system test", rows[0])
        self.assertIn("· level: no test, component 1/2", self.head(self.story()))
        self.assertNotIn("warning: left", out)

    @criterion("US-0084", "AC-3")
    def test_help_describes_complete(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            main(["--help"])
        self.assertIn("render: the test results come from a complete run", " ".join(out.getvalue().split()))

    @criterion("US-0084", "AC-3")
    def test_standard_describes_complete(self):
        text = " ".join((ROOT / "hub/standard/en/STANDARD.md").read_text(encoding="utf-8").split())
        self.assertIn("`render --complete` — the same, but the test results come from a complete run", text)
        self.assertIn("only `render --complete` writes it down", text)

    def findings(self):
        loaded = project.load(self.root)
        return [f for f in check.run(loaded) if f.code == 40]

    @criterion("US-0084", "AC-4")
    def test_check_reports_a_cell_ahead(self):
        self.run_tests(ac("AC-1"), accepted("AC-1"))
        self.cli("render")
        found = self.findings()
        self.assertEqual(len(found), 2, found)
        self.assertTrue(all("AC-2 shows proven" in f.message and "render --complete" in f.message for f in found))
        self.assertEqual({f.message.split("column ")[1].split(",")[0] for f in found}, {"gate", "acceptance"})

    @criterion("US-0084", "AC-4")
    def test_check_quiet_when_cells_agree(self):
        self.assertEqual(self.findings(), [])
        self.run_tests(ac("AC-1"), accepted("AC-1"))
        self.cli("render", "--complete")
        self.assertEqual(self.findings(), [])

    @criterion("US-0084", "AC-4")
    def test_check_quiet_without_results(self):
        (self.root / "req-results.json").unlink()
        self.assertEqual(self.findings(), [])

    @criterion("US-0084", "AC-4")
    def test_check_quiet_with_stale_results(self):
        self.run_tests(ac("AC-1"))
        then = time.time() - 3600
        os.utime(self.root / "req-results.json", (then, then))
        (self.root / "src/app.py").write_text("print('v2')\n", encoding="utf-8")
        _, out = self.cli("check")
        self.assertIn("test results are older", out)
        self.assertNotIn("shows proven", out)

    @criterion("US-0084", "AC-5")
    def test_workflow_recommends_complete(self):
        for rel in ("hub/standard/en/STANDARD.md", "hub/AGENTS.md",
                    "implementation/skills/spine-build-connect/SKILL.md",
                    "implementation/integrations/maven-junit5.md"):
            self.assertIn("render --complete", (ROOT / rel).read_text(encoding="utf-8"), rel)
