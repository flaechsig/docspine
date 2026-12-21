"""Overlaps for every file under docs/, counting only the text render does not write (hub US-0098)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from support import criterion
from test_parallel import STORY_PATH, ParallelTest

ROOT = Path(__file__).resolve().parents[3]
CONCEPT = "docs/08-concepts/persistenz.md"
REGION = "# Persistenz\n\nWir speichern JSON.\n\n<!-- generated:index -->\nA\n<!-- /generated -->\n"


class OverlapsInDocs(ParallelTest):
    def setUp(self):
        super().setUp()
        self.write({CONCEPT: REGION}, base=False)
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "concept")

    def hints(self) -> list:
        out = self.cli("check")[1]
        return [line for line in out.splitlines() if "also changed" in line]

    def overlaps(self) -> list:
        code, out, err = self.cli("query", "overlaps")
        self.assertEqual(code, 0, err)
        return json.loads(out)

    def both(self, rel: str, theirs, ours) -> Path:
        """feat/other changes `rel` with `theirs` and commits; this branch changes it with `ours`."""
        other = self.worktree("feat/other")
        path = other / rel
        path.write_text(theirs(path.read_text(encoding="utf-8")), encoding="utf-8")
        self.git_in(other, "commit", "-q", "-am", "other")
        self.run_git("switch", "-q", "-c", "spec/here")
        path = self.root / rel
        path.write_text(ours(path.read_text(encoding="utf-8")), encoding="utf-8")
        return other

    @criterion("US-0098", "AC-1")
    def test_a_concept_that_is_no_artifact(self):
        other = self.both(CONCEPT, lambda t: t.replace("JSON", "YAML"), lambda t: t + "\nUnd XML.\n")
        self.assertEqual(self.hints(), [f"warning: {CONCEPT}: also changed on branch 'feat/other', not yet "
                                        f"merged into main, checked out in {other}"])

    @criterion("US-0098", "AC-2")
    def test_only_generated_regions_on_both_sides(self):
        self.both(CONCEPT, lambda t: t.replace("\nA\n", "\nB\n"), lambda t: t.replace("\nA\n", "\nC\n"))
        self.assertEqual(self.hints(), [])
        self.assertEqual(self.overlaps(), [])

    @criterion("US-0098", "AC-2")
    def test_own_text_on_one_side_only(self):
        self.both(CONCEPT, lambda t: t.replace("\nA\n", "\nB\n"), lambda t: t.replace("JSON", "YAML"))
        self.assertEqual(self.hints(), [])

    @criterion("US-0098", "AC-2")
    def test_overlaps_of_a_story_without_generated_parts(self):
        inside = lambda t: re.sub(r"(<!-- generated:[^>]*-->\n)", r"\1Neu.\n", t, count=1)
        self.assertIn("<!-- generated:", (self.root / STORY_PATH).read_text(encoding="utf-8"))
        self.both(STORY_PATH, inside, lambda t: t + "\nChanged.\n")
        code, out, _ = self.cli("query", "story")
        self.assertEqual({i["path"]: i["overlaps"] for i in json.loads(out)}[STORY_PATH], [])

    @criterion("US-0098", "AC-3")
    def test_query_overlaps(self):
        other = self.both(CONCEPT, lambda t: t.replace("JSON", "YAML"), lambda t: t + "\nUnd XML.\n")
        self.change(other)
        self.change(self.root)
        self.assertEqual(self.overlaps(), [
            {"path": STORY_PATH, "id": "US-0001", "kind": "story", "branch": "feat/other", "worktree": str(other)},
            {"path": CONCEPT, "id": None, "kind": None, "branch": "feat/other", "worktree": str(other)}])
        code, _, err = self.cli("query", "overlaps", "--at", "main")
        self.assertEqual(code, 2)
        self.assertIn("--at does not apply", err)

    @criterion("US-0098", "AC-4")
    def test_standard_and_changelog(self):
        text = " ".join((ROOT / "hub/standard/en/STANDARD.md").read_text(encoding="utf-8").split())
        self.assertIn("`query overlaps` lists every file under `docs/`", text)
        self.assertIn("only when its own text changed on both branches", text)
        changelog = (ROOT / "hub/CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("hub US-0098", changelog[:changelog.index("## 0.58")])
