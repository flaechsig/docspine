"""query story names the branches of a remote under work, with author and date (hub US-0087)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from support import ProjectTest, criterion

from docspine import api, project

ROOT = Path(__file__).resolve().parents[3]


class WorkOnRemote(ProjectTest):
    def setUp(self):
        super().setUp()
        self.commit()
        self.run_git("remote", "add", "origin", str(self.root / "nowhere.git"))  # never fetched
        self.run_git("switch", "-q", "-c", "feat/us-0001-search")
        (self.root / "docs/notes.md").write_text("notes\n", encoding="utf-8")
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "work on US-0001")
        tip = self.run_git("rev-parse", "HEAD").strip()
        main = self.run_git("rev-parse", "main").strip()
        self.run_git("switch", "-q", "main")
        self.run_git("branch", "-q", "-D", "feat/us-0001-search")
        # what a fetch would have left: the branch of a teammate, the remote's main and HEAD
        self.run_git("update-ref", "refs/remotes/origin/feat/us-0001-search", tip)
        self.run_git("update-ref", "refs/remotes/origin/main", main)
        self.run_git("update-ref", "refs/remotes/origin/dist", tip)
        self.run_git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")

    def work(self) -> list:
        return json.loads(api.query(project.load(self.root), "story"))[0]["work"]

    @criterion("US-0087", "AC-1")
    def test_remote_branch_belongs_to_the_story(self):
        work = self.work()
        self.assertEqual([(w["branch"], w["remote"], w["worktree"], w["by"]) for w in work],
                         [("origin/feat/us-0001-search", "origin", None, ["name"])])

    @criterion("US-0087", "AC-1")
    def test_local_branch_has_no_remote(self):
        self.run_git("switch", "-q", "-c", "feat/us-0001-local")
        entries = {w["branch"]: w["remote"] for w in self.work()}
        self.assertEqual(entries["feat/us-0001-local"], None)

    @criterion("US-0087", "AC-1")
    def test_merged_remote_branch_is_no_work(self):
        self.run_git("merge", "-q", "--no-ff", "--no-edit", "origin/feat/us-0001-search")
        self.assertEqual(self.work(), [])

    @criterion("US-0087", "AC-2")
    def test_author_and_date(self):
        entry = self.work()[0]
        self.assertEqual(entry["author"], "t")
        self.assertRegex(entry["date"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$")

    @criterion("US-0087", "AC-3")
    def test_head_main_and_delivery_are_left_out(self):
        branches = [w["branch"] for w in self.work()]
        self.assertNotIn("origin/main", branches)
        self.assertNotIn("origin/HEAD", branches)
        self.assertNotIn("origin/dist", branches)

    @criterion("US-0087", "AC-3")
    def test_nothing_is_fetched(self):
        before = self.run_git("for-each-ref")
        self.work()
        self.assertEqual(self.run_git("for-each-ref"), before)

    @criterion("US-0087", "AC-3")
    def test_standard_describes_the_fields(self):
        text = " ".join((ROOT / "hub/standard/en/STANDARD.md").read_text(encoding="utf-8").split())
        self.assertIn("remote-tracking branches", text)
        self.assertIn("`author` and `date` of its last commit", text)
