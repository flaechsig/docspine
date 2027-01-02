"""A project in a subfolder of its repository, like the modules of this monorepo, reads other commits
and branches like one in the root folder (hub US-0076, AC-4 and AC-5). Every case runs in both."""

from __future__ import annotations

import json
import unittest

import test_accept_before_merge as accept
import test_parallel as parallel
from support import STORY, criterion, replace

STORY_PATH = parallel.STORY_PATH
STORY_2 = "docs/01-goals/stories/US-0002.md"
SUBFOLDER = "modules/shop"


class OtherStates:
    """query and next-id, with a second branch that is checked out nowhere."""

    def setUp(self):
        super().setUp()
        self.run_git("switch", "-q", "-c", "feat/other")
        self.write({STORY_PATH: replace(STORY, "status: open", "status: planned"),
                    STORY_2: replace(STORY, "US-0001", "US-0002")}, base=False)
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "other")
        self.run_git("switch", "-q", "main")

    def stories(self, *args: str) -> list:
        code, out, err = self.cli("query", "story", *args)
        self.assertEqual(code, 0, err)
        return json.loads(out)

    @criterion("US-0076", "AC-4")
    def test_query_reads_a_committed_state(self):
        found = lambda *args: [(s["id"], s["status"]) for s in self.stories(*args)]
        self.assertEqual(found("--at", "main"), [("US-0001", "open")])
        self.assertEqual(found("--at", "feat/other"), [("US-0001", "planned"), ("US-0002", "open")])

    @criterion("US-0076", "AC-4")
    def test_query_names_the_work_on_another_branch(self):
        self.assertEqual([(w["branch"], w["worktree"]) for w in self.stories()[0]["work"]], [("feat/other", None)])

    @criterion("US-0076", "AC-5")
    def test_next_id_counts_a_branch_checked_out_nowhere(self):
        self.assertEqual(self.cli("next-id", "US")[1].strip(), "US-0003")

    def test_next_id_counts_an_uncommitted_file_of_another_working_tree(self):
        other = self.worktree("feat/third") / self.subfolder
        (other / "docs/01-goals/stories/US-0005.md").write_text(replace(STORY, "US-0001", "US-0005"), encoding="utf-8")
        self.assertEqual(self.cli("next-id", "US")[1].strip(), "US-0006")


class OtherStatesInTheRoot(OtherStates, parallel.ParallelTest):
    pass


class OtherStatesInASubfolder(OtherStates, parallel.ParallelTest):
    subfolder = SUBFOLDER


class ReadyInASubfolder(accept.AcceptBeforeMerge):
    """All cases of accept_before_merge (US-0107) again, for a project in a subfolder."""
    subfolder = SUBFOLDER
    test_standard_method_skill_and_changelog = None  # reads files of this repository, not the project

    @criterion("US-0076", "AC-4")
    def test_verified_on_the_main_branch_before_does_not_count(self):
        super().test_verified_on_the_main_branch_before_does_not_count()

    @criterion("US-0076", "AC-4")
    def test_a_verified_story_of_the_branch_is_named(self):
        super().test_a_verified_story_of_the_branch_is_named()


if __name__ == "__main__":
    unittest.main()
