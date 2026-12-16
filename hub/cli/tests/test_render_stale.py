"""render leaves gate, acceptance and level as they are when the results are stale (US-0083)."""

from __future__ import annotations

import contextlib
import io
import os
import time

from support import ProjectTest, criterion
from test_criteria import STORY_PATH, ac, results, table_story
from test_levels import profile
from test_reached import LEVELS

from docspine.__main__ import main

STORY = table_story("in-progress", "| AC-1 | Shows up. | — |", "| AC-2 | Goes away. | — |")


class RenderStale(ProjectTest):
    def setUp(self):
        super().setUp()
        self.commit({".spine/PROFILE.md": profile(LEVELS), "src/app.py": "print('v1')\n", STORY_PATH: STORY,
                     "req-results.json": results(ac("AC-1"), ac("AC-2"))})
        self.age("src/app.py", 7200)
        self.age("req-results.json", 3600)
        self.cli("render")
        self.proven = self.story()

    def age(self, rel: str, seconds: int) -> None:
        then = time.time() - seconds
        os.utime(self.root / rel, (then, then))

    def cli(self, *argv: str):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = main(["--root", str(self.root), *argv])
        return code, out.getvalue()

    def story(self) -> str:
        return (self.root / STORY_PATH).read_text(encoding="utf-8")

    def rows(self, text: str) -> list:
        return [l for l in text.splitlines() if l.startswith("| AC-")]

    def old_results(self, *entries) -> None:
        """Results from an older state: written, then the code changed."""
        (self.root / "req-results.json").write_text(results(*entries), encoding="utf-8")
        self.age("req-results.json", 3600)
        (self.root / "src/app.py").write_text("print('v2')\n", encoding="utf-8")

    def test_proven_after_fresh_results(self):
        rows = self.rows(self.proven)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all("✅" in r for r in rows), rows)

    @criterion("US-0083", "AC-1")
    def test_stale_results_leave_the_cells(self):
        self.old_results(ac("AC-1"))  # says nothing about AC-2
        self.cli("render")
        self.assertEqual(self.rows(self.story()), self.rows(self.proven))

    @criterion("US-0083", "AC-1")
    def test_stale_results_leave_the_level(self):
        head = next(l for l in self.proven.splitlines() if "Status" in l)
        self.assertIn("· level: system", head)
        self.old_results(ac("AC-1", level="component"), ac("AC-2", level="component"))
        self.cli("render")
        self.assertIn(head, self.story().splitlines())

    @criterion("US-0083", "AC-1")
    def test_other_regions_are_renewed(self):
        path = self.root / STORY_PATH
        path.write_text(self.story().replace("Shows up.", "Shows up.").replace("# US-0001", "# US-0001 stale"), encoding="utf-8")
        self.old_results()
        self.cli("render")
        self.assertNotIn("# US-0001 stale", self.story())

    @criterion("US-0083", "AC-2")
    def test_hint_says_render_leaves_them(self):
        self.old_results()
        _, out = self.cli("render")
        hint = next(l for l in out.splitlines() if "test results are older" in l)
        self.assertIn("render leaves the columns gate and acceptance and the reached level as they are", hint)

    @criterion("US-0083", "AC-3")
    def test_fresh_results_write_the_cells(self):
        path = self.root / STORY_PATH
        path.write_text(self.story().replace("| AC-2 | Goes away. | — | ✅ proven |",
                                             "| AC-2 | Goes away. | — | ✅ proven |\n| AC-3 | Is new. | — |"),
                        encoding="utf-8")
        (self.root / "src/app.py").write_text("print('v2')\n", encoding="utf-8")
        (self.root / "req-results.json").write_text(results(ac("AC-1", "failed")), encoding="utf-8")  # the tests ran
        self.cli("render")
        rows = self.rows(self.story())
        self.assertIn("❌", rows[0])
        self.assertIn("— no test", rows[2])  # says nothing about AC-3, which was not proven

    @criterion("US-0083", "AC-4")
    def test_without_tests_ignores_fresh_results(self):
        (self.root / "req-results.json").write_text(results(ac("AC-1", "failed")), encoding="utf-8")
        self.cli("render", "--without-tests")
        self.assertEqual(self.rows(self.story()), self.rows(self.proven))

    @criterion("US-0083", "AC-4")
    def test_without_tests_ignores_old_results(self):
        self.old_results(ac("AC-1", "failed"))
        self.cli("render", "--without-tests")
        self.assertEqual(self.rows(self.story()), self.rows(self.proven))

    @criterion("US-0083", "AC-4")
    def test_help_describes_render(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            main(["--help"])
        self.assertIn("render: read no test results", " ".join(out.getvalue().split()))
