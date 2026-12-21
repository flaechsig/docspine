"""query gives the status of an epic and the overlaps with other branches as data (hub US-0093)."""

from __future__ import annotations

import json
from pathlib import Path

from support import EPIC, STORY, criterion
from test_parallel import STORY_PATH, ParallelTest

from docspine import project, render

ROOT = Path(__file__).resolve().parents[3]


def story(n: int, status: str, epic: str = "E-CORE") -> str:
    return (STORY.replace("US-0001", f"US-000{n}").replace("requirements: [REQ-0001]", "requirements: []")
            .replace("status: open", f"status: {status}").replace("epic: E-CORE", f"epic: {epic}"))


class EpicStatus(ParallelTest):
    def epics(self, *argv: str) -> dict:
        code, out, err = self.cli("query", "epic", *argv)
        self.assertEqual(code, 0, err)
        return {item["id"]: item["status"] for item in json.loads(out)}

    @criterion("US-0093", "AC-1")
    def test_status_as_render_shows_it(self):
        self.write({"docs/01-goals/epics/E-DONE.md": EPIC.replace("E-CORE", "E-DONE"),
                    "docs/01-goals/epics/E-NEW.md": EPIC.replace("E-CORE", "E-NEW"),
                    "docs/01-goals/stories/US-0002.md": story(2, "verified", "E-DONE"),
                    "docs/01-goals/stories/US-0003.md": story(3, "superseded", "E-DONE"),
                    "docs/01-goals/stories/US-0004.md": story(4, "planned")})
        self.assertEqual(self.epics(), {"E-CORE": "in-progress", "E-DONE": "verified", "E-NEW": "open"})
        render.run(project.load(self.root))
        overview = (self.root / "docs/01-goals/README.md").read_text(encoding="utf-8")
        self.assertIn("## [E-DONE](epics/E-DONE.md) — Core\n\nStatus: ✅ verified", overview)

    @criterion("US-0093", "AC-1")
    def test_at_a_ref_from_the_stories_there(self):
        self.write({"docs/01-goals/stories/US-0004.md": story(4, "planned")})
        self.assertEqual(self.epics("--at", "main"), {"E-CORE": "open"})
        self.assertEqual(self.epics(), {"E-CORE": "in-progress"})


class OverlapsInQuery(ParallelTest):
    def overlaps(self, kind: str = "story", *argv: str) -> dict:
        code, out, err = self.cli("query", kind, *argv)
        self.assertEqual(code, 0, err)
        return {item["path"]: item["overlaps"] for item in json.loads(out)}

    @criterion("US-0093", "AC-2")
    def test_same_as_the_hint_of_check(self):
        other = self.worktree("feat/other")
        self.change(other)
        self.git_in(other, "commit", "-q", "-am", "other")
        self.run_git("switch", "-q", "-c", "spec/here")
        self.change(self.root)
        self.assertEqual(self.overlaps()[STORY_PATH], [{"branch": "feat/other", "worktree": str(other)}])
        hints = [l for l in self.cli("check")[1].splitlines() if "also changed" in l]
        self.assertEqual(len(hints), 1)
        self.assertIn("'feat/other'", hints[0])

    @criterion("US-0093", "AC-2")
    def test_branch_not_checked_out_and_other_kinds(self):
        self.run_git("switch", "-q", "-c", "feat/other")
        self.change(self.root, "docs/01-goals/requirements/REQ-0001.md")
        self.run_git("commit", "-q", "-am", "other")
        self.run_git("switch", "-q", "main")
        self.run_git("switch", "-q", "-c", "spec/here")
        self.change(self.root, "docs/01-goals/requirements/REQ-0001.md")
        self.assertEqual(self.overlaps("requirement")["docs/01-goals/requirements/REQ-0001.md"],
                         [{"branch": "feat/other", "worktree": None}])

    @criterion("US-0093", "AC-2")
    def test_empty_without_overlap_and_at_a_ref(self):
        other = self.worktree("feat/other")
        self.change(other)
        self.run_git("switch", "-q", "-c", "spec/here")
        self.assertEqual(self.overlaps()[STORY_PATH], [])  # not changed here
        self.change(self.root)
        self.assertEqual(self.overlaps("story", "--at", "main")[STORY_PATH], [])

    @criterion("US-0093", "AC-3")
    def test_standard_and_changelog(self):
        text = " ".join((ROOT / "hub/standard/en/STANDARD.md").read_text(encoding="utf-8").split())
        self.assertIn("For epics `status`, derived from their stories", text)
        self.assertIn("Every artifact carries `overlaps`", text)
        changelog = (ROOT / "hub/CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("hub US-0093", changelog[:changelog.index("## 0.53")])
