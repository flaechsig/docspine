"""Merging without conflicts in generated regions; `resolve` for those that remain (hub US-0091)."""

from __future__ import annotations

import contextlib
import io
import subprocess
from pathlib import Path

from support import EPIC, STORY, ProjectTest, criterion

from docspine import project, render, resolve
from docspine.__main__ import main

ROOT = Path(__file__).resolve().parents[3]
GOALS = "docs/01-goals/README.md"
S1, S2, S3, S4 = (f"docs/01-goals/stories/US-000{n}.md" for n in (1, 2, 3, 4))


def story(n: int, epic: str = "E-CORE", status: str = "open", body: str = "As a user I want something so that it helps.") -> str:
    return (STORY.replace("US-0001", f"US-000{n}").replace("First story", f"Story {n}")
            .replace("epic: E-CORE", f"epic: {epic}").replace("requirements: [REQ-0001]", "requirements: []")
            .replace("status: open", f"status: {status}")
            .replace("As a user I want something so that it helps.", body))


class Merge(ProjectTest):
    def setUp(self):
        super().setUp()
        other = EPIC.replace("E-CORE", "E-OTHER").replace("title: Core", "title: Other")
        self.write({"docs/01-goals/epics/E-OTHER.md": other, S2: story(2, "E-OTHER"), S3: story(3),
                    S4: story(4, "E-OTHER")})
        self.render_and_commit("base")

    def render_and_commit(self, message: str) -> None:
        render.run(project.load(self.root, with_tests=False))
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", message)

    def branch(self, name: str, files: dict, start: str = "main") -> None:
        self.run_git("checkout", "-q", "-b", name, start)
        for rel, text in files.items():
            (self.root / rel).write_text(text, encoding="utf-8")
        self.render_and_commit(name)

    def merge(self, branch: str) -> bool:
        """Merge the branch into the current one; whether it merged without a conflict."""
        run = subprocess.run(["git", "merge", "-q", "--no-edit", branch], cwd=self.root, capture_output=True,
                             text=True, env={**__import__("os").environ, "GIT_AUTHOR_NAME": "t",
                                             "GIT_AUTHOR_EMAIL": "t@example.org", "GIT_COMMITTER_NAME": "t",
                                             "GIT_COMMITTER_EMAIL": "t@example.org"})
        return run.returncode == 0

    def cli(self, *argv: str):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--root", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()

    def unmerged(self) -> list:
        return resolve.unmerged(self.root)

    def two_stories_in_one_epic(self) -> None:
        """Two branches change the status of two stories of E-CORE; their rows and the epic's status
        are generated, and Git sees a conflict in them."""
        self.branch("a", {S1: story(1, status="planned")})
        self.branch("b", {S3: story(3, status="planned")})
        self.assertFalse(self.merge("a"))

    @criterion("US-0091", "AC-1")
    def test_stories_in_different_epics_merge_without_conflict(self):
        self.branch("a", {S1: story(1, status="planned")})
        # b releases two stories, so that counts per status would differ from those of a
        self.branch("b", {S2: story(2, "E-OTHER", status="planned"), S4: story(4, "E-OTHER", status="planned")})
        self.assertTrue(self.merge("a"), self.run_git("status", "--short"))
        text = (self.root / GOALS).read_text(encoding="utf-8")
        self.assertNotIn("| Stories |", text)
        self.assertIn("| [US-0001](stories/US-0001.md) | Story 1 | 🔵 planned |", text)
        self.assertIn("| [US-0002](stories/US-0002.md) | Story 2 | 🔵 planned |", text)

    @criterion("US-0091", "AC-2")
    def test_conflicts_in_generated_regions_are_resolved_and_staged(self):
        self.two_stories_in_one_epic()
        head = self.run_git("rev-parse", "HEAD")
        self.assertIn(GOALS, self.unmerged())
        code, out, _ = self.cli("resolve", "--without-tests")
        self.assertEqual(code, 0, out)
        self.assertIn(f"resolved: {GOALS}", out)
        self.assertEqual(self.unmerged(), [])
        text = (self.root / GOALS).read_text(encoding="utf-8")
        self.assertNotIn("<<<<<<<", text)
        self.assertIn("| [US-0001](stories/US-0001.md) | Story 1 | 🔵 planned |", text)
        self.assertIn("| [US-0003](stories/US-0003.md) | Story 3 | 🔵 planned |", text)
        self.assertEqual(render.run(project.load(self.root, with_tests=False)), [])  # rendered
        self.assertEqual(self.run_git("rev-parse", "HEAD"), head)  # not committed
        self.assertTrue((self.root / ".git/MERGE_HEAD").exists())

    @criterion("US-0091", "AC-3")
    def test_conflict_in_text_stays_and_nothing_is_staged(self):
        self.branch("a", {S1: story(1, status="planned", body="As a user I want A.")})
        self.branch("b", {S1: story(1, status="planned", body="As a user I want B."),
                          S3: story(3, status="planned")}, start="main")
        self.assertFalse(self.merge("a"))
        code, out, err = self.cli("resolve", "--without-tests")
        self.assertEqual(code, 1, out)
        self.assertRegex(out, rf"conflict: {S1}:\d+: outside a generated region")
        self.assertIn("nothing marked as resolved", err)
        self.assertIn("<<<<<<<", (self.root / S1).read_text(encoding="utf-8"))
        self.assertIn(S1, self.unmerged())
        self.assertIn(GOALS, self.unmerged())  # resolved in the file, not yet marked

        (self.root / S1).write_text(story(1, status="planned", body="As a user I want A and B."), encoding="utf-8")
        code, out, _ = self.cli("resolve", "--without-tests")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.unmerged(), [])

    @criterion("US-0091", "AC-3")
    def test_conflict_across_the_edge_of_a_region_stays(self):
        content = ("# T\n<<<<<<< ours\nhand A\n<!-- generated:x -->\nA\n=======\nhand B\n<!-- generated:x -->\nB\n"
                   ">>>>>>> theirs\n<!-- /generated -->\n")
        new, left = resolve.text(content)
        self.assertEqual((new, left), (content, [2]))
        inside = "<!-- generated:x -->\n<<<<<<< ours\nA\n||||||| base\nO\n=======\nB\n>>>>>>> theirs\n<!-- /generated -->\n"
        self.assertEqual(resolve.text(inside), ("<!-- generated:x -->\nA\n<!-- /generated -->\n", []))

    @criterion("US-0091", "AC-4")
    def test_nothing_to_resolve(self):
        code, out, _ = self.cli("resolve", "--without-tests")
        self.assertEqual(code, 0)
        self.assertIn("nothing to resolve", out)
        self.assertEqual(self.run_git("status", "--porcelain").strip(), "")

    @criterion("US-0091", "AC-5")
    def test_standard_method_and_changelog(self):
        standard = " ".join((ROOT / "hub/standard/en/STANDARD.md").read_text(encoding="utf-8").split())
        self.assertIn("- `resolve` —", standard)
        row = next(l for l in (ROOT / "hub/standard/en/STANDARD.md").read_text(encoding="utf-8").splitlines()
                   if l.startswith("| `status` |"))
        self.assertNotIn("counts", row)
        method = " ".join((ROOT / "specification/standard/en/METHOD.md").read_text(encoding="utf-8").split())
        self.assertIn("python3 .spine/spine.pyz resolve", method)
        changelog = (ROOT / "hub/CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("hub US-0091", changelog[:changelog.index("## 0.51")])
