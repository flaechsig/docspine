"""Assumptions of a build in the story, open or confirmed (hub US-0089, specification ADR-0039)."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path

from support import PROFILE, ProjectTest, criterion
from test_criteria import STORY_PATH, table_story

from docspine import check, project
from docspine.__main__ import main

ROOT = Path(__file__).resolve().parents[3]
ON = PROFILE.replace("sources:", "build_assumptions: true\nsources:")
BASE = table_story("in-progress", "| AC-1 | Shows up. | — |", "| AC-2 | Is sorted. | — |")


def story(*lines: str, heading: str = "## Assumptions") -> str:
    return BASE + "\n" + heading + "\n\n" + "\n".join(lines) + "\n"


class Assumptions(ProjectTest):
    def run_check(self, files: dict):
        self.write(files)
        loaded = project.load(self.root, with_tests=False)
        findings = check.run(loaded, with_tests=False)
        return [f for f in findings if f.code in (41, 42)], loaded.warnings

    def cli(self, *argv: str):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = main(["--root", str(self.root), *argv])
        return code, out.getvalue()

    @criterion("US-0089", "AC-1")
    def test_open_and_confirmed_are_read(self):
        found, warnings = self.run_check({".spine/PROFILE.md": ON, STORY_PATH: story(
            "- AC-2 (build, open): Sorted by date, newest first.", "- AC-1 (build): Shown at the top.")})
        self.assertEqual(found, [])
        self.assertEqual([w for w in warnings if w.startswith("assumption-open")],
                         ["assumption-open: docs/01-goals/stories/US-0001.md: US-0001 AC-2: Sorted by date, newest first."])

    @criterion("US-0089", "AC-1")
    def test_german_words(self):
        profile = ON.replace("language: en", "language: de")
        found, warnings = self.run_check({".spine/PROFILE.md": profile, STORY_PATH: story(
            "- AC-2 (Bau, offen): Nach Datum sortiert.", heading="## Annahmen")})
        self.assertEqual(found, [])
        self.assertTrue(any("AC-2: Nach Datum sortiert." in w for w in warnings), warnings)

    @criterion("US-0089", "AC-1")
    def test_standard_describes_the_section(self):
        text = " ".join((ROOT / "hub/standard/en/STANDARD.md").read_text(encoding="utf-8").split())
        self.assertIn("**Assumptions.**", text)
        self.assertIn("`- AC-n (build, open): <sentence>`", text)

    @criterion("US-0089", "AC-2")
    def test_without_mode_is_an_error(self):
        found, _ = self.run_check({STORY_PATH: story("- AC-1 (build): Shown at the top.")})
        self.assertEqual([f.code for f in found], [42])

    @criterion("US-0089", "AC-2")
    def test_malformed_line_and_unknown_criterion(self):
        found, _ = self.run_check({".spine/PROFILE.md": ON, STORY_PATH: story(
            "- AC-1 shown at the top, I think.", "- AC-7 (build, open): Something.")})
        self.assertEqual([f.code for f in found], [41, 41])
        self.assertTrue(any("names AC-7, which the story does not have" in f.message for f in found))

    @criterion("US-0089", "AC-2")
    def test_profile_value_must_be_true_or_false(self):
        self.write({".spine/PROFILE.md": PROFILE.replace("sources:", "build_assumptions: maybe\nsources:")})
        findings = check.run(project.load(self.root, with_tests=False), with_tests=False)
        self.assertTrue(any("build_assumptions" in f.message for f in findings if f.code == 1))

    @criterion("US-0089", "AC-3")
    def test_open_assumption_is_a_hint_not_an_error(self):
        self.write({".spine/PROFILE.md": ON, STORY_PATH: story("- AC-2 (build, open): Newest first.")})
        self.cli("render", "--without-tests")
        code, out = self.cli("check", "--without-tests")
        self.assertEqual(code, 0, out)
        self.assertIn("warning: assumption-open:", out)

    @criterion("US-0089", "AC-4")
    def test_query_gives_assumptions(self):
        self.write({".spine/PROFILE.md": ON, STORY_PATH: story(
            "- AC-2 (build, open): Newest first.", "- AC-1 (build): At the top.")})
        _, out = self.cli("query", "story")
        item = json.loads(out)[0]
        self.assertEqual(item["assumptions"], [
            {"criterion": "AC-2", "text": "Newest first.", "confirmed": False},
            {"criterion": "AC-1", "text": "At the top.", "confirmed": True}])

    @criterion("US-0089", "AC-4")
    def test_decide_confirm(self):
        self.commit({".spine/PROFILE.md": ON, STORY_PATH: story("- AC-2 (build, open): Newest first.")})
        code, out = self.cli("decide", "confirm", "US-0001", "AC-2")
        self.assertIn("- AC-2 (build): Newest first.", (self.root / STORY_PATH).read_text(encoding="utf-8"))
        self.assertIn("commit message: spec: assumptions of US-0001 AC-2 confirmed", out)
        code, _ = self.cli("decide", "confirm", "US-0001", "AC-2")
        self.assertEqual(code, 2)
