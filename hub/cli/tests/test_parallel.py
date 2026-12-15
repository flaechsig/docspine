"""Parallel sessions: IDs and artifacts across working trees and branches (US-0069)."""

from __future__ import annotations

import contextlib
import json
import io
import tempfile
from pathlib import Path

from support import STORY, ProjectTest, criterion, req

from docspine import project, render
from docspine.__main__ import main

STORY_PATH = "docs/01-goals/stories/US-0001.md"
REQUIREMENT_4 = "---\nid: REQ-0004\nstatement: x\nobligation: MUST\nstatus: proposed\nrationale: r\n---\n"


class ParallelTest(ProjectTest):
    def setUp(self):
        super().setUp()
        self._other = tempfile.TemporaryDirectory()
        self.other = Path(self._other.name) / "other"
        self.write({})
        render.run(project.load(self.root))
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "state")

    def tearDown(self):
        self._other.cleanup()
        super().tearDown()

    def cli(self, *argv: str, root: Path = None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--root", str(root or self.root), *argv])
        return code, out.getvalue(), err.getvalue()

    def worktree(self, branch: str) -> Path:
        """A second working tree on a new branch, as a parallel session would use it."""
        self.run_git("worktree", "add", "-q", "-b", branch, str(self.other))
        return self.other

    def change(self, where: Path, rel: str = STORY_PATH, text: str = "\nChanged.\n") -> None:
        path = where / rel
        path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")

    def git_in(self, where: Path, *args: str) -> None:
        self.run_git("-C", str(where), *args)


@req("REQ-0173")
@criterion("US-0069", "AC-1")
class NextIdAcrossWorkingTrees(ParallelTest):
    def test_uncommitted_file_in_another_working_tree(self):
        other = self.worktree("spec/other")
        (other / "docs/01-goals/requirements/REQ-0004.md").write_text(REQUIREMENT_4, encoding="utf-8")
        self.assertEqual(self.cli("next-id", "REQ")[1].strip(), "REQ-0005")

    def test_seen_from_the_other_working_tree_too(self):
        self.worktree("spec/other")
        self.write({"docs/01-goals/requirements/REQ-0004.md": REQUIREMENT_4})
        self.assertEqual(self.cli("next-id", "REQ", root=self.other)[1].strip(), "REQ-0005")

    def test_project_in_a_subfolder(self):
        (self.root / "sub").mkdir()
        for path in list(self.root.iterdir()):
            if path.name not in (".git", "sub"):
                path.rename(self.root / "sub" / path.name)
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "move")
        other = self.worktree("spec/other")
        (other / "sub/docs/01-goals/stories/US-0007.md").write_text(
            STORY.replace("US-0001", "US-0007"), encoding="utf-8")
        self.assertEqual(self.cli("next-id", "US", root=self.root / "sub")[1].strip(), "US-0008")

    def test_without_other_working_tree(self):
        self.assertEqual(self.cli("next-id", "REQ")[1].strip(), "REQ-0002")


@criterion("US-0069", "AC-2")
class OverlapHint(ParallelTest):
    def hints(self) -> list:
        out = self.cli("check")[1]
        return [line for line in out.splitlines() if line.startswith("warning:") and "also changed" in line]

    def test_committed_change_on_branch_in_another_working_tree(self):
        other = self.worktree("feat/other")
        self.change(other)
        self.git_in(other, "commit", "-q", "-am", "other")
        self.run_git("switch", "-q", "-c", "spec/here")
        self.change(self.root)
        self.assertEqual(self.hints(), [
            f"warning: {STORY_PATH}: also changed on branch 'feat/other', not yet merged into main, "
            f"checked out in {other}"])

    def test_uncommitted_change_in_another_working_tree(self):
        other = self.worktree("feat/other")
        self.change(other)
        self.run_git("switch", "-q", "-c", "spec/here")
        self.change(self.root)
        self.assertEqual(len(self.hints()), 1)

    def test_branch_not_checked_out(self):
        self.run_git("switch", "-q", "-c", "feat/other")
        self.change(self.root)
        self.run_git("commit", "-q", "-am", "other")
        self.run_git("switch", "-q", "main")
        self.run_git("switch", "-q", "-c", "spec/here")
        self.change(self.root)
        self.assertEqual(self.hints(), [
            f"warning: {STORY_PATH}: also changed on branch 'feat/other', not yet merged into main"])

    def test_no_hint_for_another_artifact(self):
        other = self.worktree("feat/other")
        self.change(other, "docs/01-goals/requirements/REQ-0001.md")
        self.git_in(other, "commit", "-q", "-am", "other")
        self.run_git("switch", "-q", "-c", "spec/here")
        self.change(self.root)
        self.assertEqual(self.hints(), [])

    def test_no_hint_for_a_merged_branch(self):
        self.run_git("switch", "-q", "-c", "feat/other")
        self.change(self.root)
        self.run_git("commit", "-q", "-am", "other")
        self.run_git("switch", "-q", "main")
        self.run_git("merge", "-q", "--no-ff", "-m", "merge", "feat/other")
        self.run_git("switch", "-q", "-c", "spec/here")
        self.change(self.root)
        self.assertEqual(self.hints(), [])

    def test_no_hint_for_the_branch_this_one_is_built_on(self):
        self.run_git("switch", "-q", "-c", "spec/base")
        self.change(self.root)
        self.run_git("commit", "-q", "-am", "spec")
        self.run_git("switch", "-q", "-c", "feat/base")
        self.change(self.root)
        self.assertEqual(self.hints(), [])

    def test_no_hint_without_changes_here(self):
        other = self.worktree("feat/other")
        self.change(other)
        self.git_in(other, "commit", "-q", "-am", "other")
        self.run_git("switch", "-q", "-c", "spec/here")
        self.assertEqual(self.hints(), [])


@criterion("US-0074", "AC-4")
class NoHintForTheDelivery(ParallelTest):
    """dist and public are written by build.py dist, never worked on; public shares its history
    with main and changes every file after it (ADR-0049)."""

    def hints(self) -> list:
        out = self.cli("check")[1]
        return [line for line in out.splitlines() if line.startswith("warning:") and "also changed" in line]

    def branch_with_change(self, branch: str) -> None:
        self.run_git("switch", "-q", "-c", branch)
        self.change(self.root)
        self.run_git("commit", "-q", "-am", branch)
        self.run_git("switch", "-q", "main")

    def test_no_hint_for_dist_and_public(self):
        self.branch_with_change("dist")
        self.branch_with_change("public")
        self.run_git("switch", "-q", "-c", "spec/here")
        self.change(self.root)
        self.assertEqual(self.hints(), [])

    def test_other_work_still_named(self):
        self.branch_with_change("public")
        self.branch_with_change("feat/other")
        self.run_git("switch", "-q", "-c", "spec/here")
        self.change(self.root)
        self.assertEqual(self.hints(), [
            f"warning: {STORY_PATH}: also changed on branch 'feat/other', not yet merged into main"])


@criterion("US-0069", "AC-3")
class HintIsNoError(ParallelTest):
    def test_ok_and_exit_code_zero(self):
        other = self.worktree("feat/other")
        self.change(other)
        self.run_git("switch", "-q", "-c", "spec/here")
        self.change(self.root)
        code, out, _ = self.cli("check")
        self.assertIn("also changed on branch 'feat/other'", out)
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[-1].split(" ")[0], "OK")


STORY_2 = STORY.replace("US-0001", "US-0002").replace("First story", "Second story")
STORY_2_PATH = "docs/01-goals/stories/US-0002.md"


class WorkOnStories(ParallelTest):
    """query story names where a story is worked on, apart from its status (ADR-0050, US-0077)."""

    def setUp(self):
        super().setUp()
        self.commit({STORY_2_PATH: STORY_2})

    def work(self, root: Path = None) -> dict:
        code, out, err = self.cli("query", "story", root=root)
        self.assertEqual(code, 0, err)
        return {i["id"]: i["work"] for i in json.loads(out)}

    def branch_with_change(self, branch: str, rel: str = STORY_PATH) -> None:
        self.run_git("switch", "-q", "-c", branch)
        self.change(self.root, rel)
        self.run_git("commit", "-q", "-am", branch)
        self.run_git("switch", "-q", "main")

    @criterion("US-0077", "AC-1")
    def test_unmerged_branch_with_its_working_tree(self):
        other = self.worktree("feat/one")
        self.change(other)
        self.git_in(other, "commit", "-q", "-am", "build")
        self.assertEqual(self.work(), {"US-0001": [{"branch": "feat/one", "worktree": str(other)}],
                                       "US-0002": []})

    @criterion("US-0077", "AC-1")
    def test_branch_not_checked_out(self):
        self.branch_with_change("feat/one", STORY_2_PATH)
        self.assertEqual(self.work(), {"US-0001": [], "US-0002": [{"branch": "feat/one", "worktree": None}]})

    @criterion("US-0077", "AC-1")
    def test_merged_branch_is_no_work(self):
        self.branch_with_change("feat/one")
        self.run_git("merge", "-q", "--no-ff", "-m", "merge", "feat/one")
        self.assertEqual(self.work(), {"US-0001": [], "US-0002": []})

    @criterion("US-0077", "AC-1")
    def test_seen_from_the_working_tree_of_the_branch(self):
        other = self.worktree("feat/one")
        self.change(other)
        self.git_in(other, "commit", "-q", "-am", "build")
        self.assertEqual(self.work(root=other)["US-0001"], [{"branch": "feat/one", "worktree": str(other)}])

    @criterion("US-0077", "AC-2")
    def test_uncommitted_change_in_a_working_tree(self):
        other = self.worktree("feat/one")
        self.change(other, STORY_2_PATH)
        self.assertEqual(self.work()["US-0002"], [{"branch": "feat/one", "worktree": str(other)}])

    @criterion("US-0077", "AC-3")
    def test_not_the_branches_of_the_delivery(self):
        self.branch_with_change("dist")
        self.branch_with_change("public")
        self.branch_with_change("feat/one")
        self.assertEqual(self.work()["US-0001"], [{"branch": "feat/one", "worktree": None}])

    @criterion("US-0077", "AC-4")
    def test_status_stays(self):
        other = self.worktree("feat/one")
        self.change(other, text="\nBuilding.\n")
        items = json.loads(self.cli("query", "story")[1])
        self.assertEqual([(i["id"], i["status"]) for i in items], [("US-0001", "open"), ("US-0002", "open")])
