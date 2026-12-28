"""check compares the status in a commit with its parents, not with the commit before it in the log,
so that merging the main branch into a branch does not make an older commit a status change (US-0085)."""

from __future__ import annotations

from support import REQUIREMENT, STORY, ProjectTest, criterion, replace
from test_decision_correction import ACCEPTED, ADR_PATH, adr
from test_git import IMPLEMENTED, PASSED, REQ_PATH, status

from docspine import check, project

EDITED = replace(REQUIREMENT, "Because.", "Because, as render wrote it.")  # same status, other content
OTHER = "docs/01-goals/requirements/REQ-0002.md"
OTHER_REQ = replace(replace(REQUIREMENT, "REQ-0001", "REQ-0002"), "Something", "Other")


class StatusAgainstParents(ProjectTest):
    def change(self, files: dict, message: str) -> None:
        """Commit only these files, leaving the others as they are."""
        self.write(files, base=False)
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", message)

    def merge_main(self) -> None:
        self.run_git("merge", "-q", "--no-ff", "--no-edit", "main")

    def codes_here(self, files: dict = None) -> list:
        return [(f.code, f.message) for f in self.findings(files or {}, base=False, rendered=False) if f.code in (25, 37, 38)]

    def branch_then_main(self, branch_files: dict, main_files: dict) -> None:
        """Branch feat/x touches the files; meanwhile main changes; then main is merged into feat/x."""
        self.run_git("switch", "-q", "-c", "feat/x")
        self.change(branch_files, "on the branch")
        self.run_git("switch", "-q", "main")
        self.change(main_files, "on main")
        self.run_git("switch", "-q", "feat/x")
        self.merge_main()

    @criterion("US-0085", "AC-1")
    def test_older_commit_after_merging_main(self):
        self.commit({REQ_PATH: REQUIREMENT})
        self.branch_then_main({REQ_PATH: EDITED}, {REQ_PATH: status(REQUIREMENT, "rejected")})
        # the merge took main's file: the branch's commit kept planned, main rejected it, which is final;
        # read in a row, main's rejected would be followed by the branch's planned
        self.assertEqual(self.codes_here(), [])

    @criterion("US-0085", "AC-2")
    def test_jump_on_the_branch_still_reported_after_merge(self):
        self.commit({REQ_PATH: status(REQUIREMENT, "proposed")})
        self.branch_then_main({REQ_PATH: IMPLEMENTED, "req-results.json": PASSED}, {OTHER: OTHER_REQ})
        found = self.codes_here()
        self.assertEqual([c for c, _ in found], [25])
        self.assertIn("from proposed to implemented in commit", found[0][1])

    @criterion("US-0085", "AC-3")
    def test_merge_keeping_a_parents_status(self):
        self.commit({REQ_PATH: REQUIREMENT})
        self.branch_then_main({OTHER: OTHER_REQ}, {REQ_PATH: IMPLEMENTED, "req-results.json": PASSED})
        self.assertEqual(self.codes_here(), [])

    @criterion("US-0085", "AC-3")
    def test_merge_differing_from_every_parent(self):
        self.commit({REQ_PATH: status(REQUIREMENT, "proposed")})
        self.run_git("switch", "-q", "-c", "feat/x")
        self.change({OTHER: OTHER_REQ}, "on the branch")
        self.run_git("switch", "-q", "main")
        self.change({"docs/x.md": "x\n"}, "on main")
        self.run_git("switch", "-q", "feat/x")
        self.run_git("merge", "-q", "--no-ff", "--no-commit", "main")
        self.write({REQ_PATH: IMPLEMENTED, "req-results.json": PASSED}, base=False)
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "merge, and the status jumps")
        found = self.codes_here()
        self.assertEqual([c for c, _ in found], [25])
        self.assertIn("from proposed to implemented in commit", found[0][1])

    @criterion("US-0085", "AC-4")
    def test_working_tree_against_head(self):
        self.commit({REQ_PATH: status(REQUIREMENT, "proposed")})
        self.branch_then_main({REQ_PATH: REQUIREMENT}, {OTHER: OTHER_REQ})
        self.assertEqual(self.codes_here({REQ_PATH: IMPLEMENTED, "req-results.json": PASSED}), [])
        found = self.codes_here({REQ_PATH: status(REQUIREMENT, "superseded").replace(
            "status: superseded", "status: superseded\nsuperseded_by: REQ-0002")})
        self.assertEqual(found, [])  # planned -> superseded is permitted
        self.change({REQ_PATH: status(REQUIREMENT, "rejected")}, "rejected on the branch")
        found = self.codes_here({REQ_PATH: REQUIREMENT})
        self.assertEqual([c for c, _ in found], [25])
        self.assertIn("from rejected to planned in the working tree", found[0][1])

    @criterion("US-0085", "AC-4")
    def test_adr_reset_found_against_parents_after_merge(self):
        self.commit({ADR_PATH: ACCEPTED})
        self.branch_then_main({ADR_PATH: adr("proposed", "We store as JSON Lines.")}, {OTHER: OTHER_REQ})
        found = self.codes_here()
        self.assertEqual([c for c, _ in found], [38])
        self.assertIn("in commit", found[0][1])


class StatusDuringMerge(ProjectTest):
    """While a merge is not committed yet, the working tree has two parents (US-0097)."""

    change = StatusAgainstParents.change
    codes_here = StatusAgainstParents.codes_here

    def merge_pending(self, main_steps: list) -> None:
        """Branch feat/x leaves REQ-0001 proposed; main moves it on step by step; then main is
        merged into feat/x without committing."""
        self.commit({REQ_PATH: status(REQUIREMENT, "proposed")})
        self.run_git("switch", "-q", "-c", "feat/x")
        self.change({OTHER: OTHER_REQ}, "on the branch")
        self.run_git("switch", "-q", "main")
        for files in main_steps:
            self.change(files, "on main")
        self.run_git("switch", "-q", "feat/x")
        self.run_git("merge", "-q", "--no-ff", "--no-commit", "main")

    @criterion("US-0097", "AC-1")
    def test_status_from_the_merged_side_is_no_jump(self):
        self.merge_pending([{REQ_PATH: REQUIREMENT}, {REQ_PATH: IMPLEMENTED, "req-results.json": PASSED}])
        self.assertEqual(self.codes_here(), [])
        self.run_git("commit", "-q", "--no-edit")
        self.assertEqual(self.codes_here(), [])  # the same verdict as after the commit

    @criterion("US-0097", "AC-2")
    def test_status_neither_side_has_is_still_reported(self):
        self.merge_pending([{REQ_PATH: status(REQUIREMENT, "rejected")}])
        found = self.codes_here({REQ_PATH: IMPLEMENTED, "req-results.json": PASSED})
        self.assertEqual([c for c, _ in found], [25])
        self.assertIn("from proposed to implemented in the working tree", found[0][1])


STORY_PATH = "docs/01-goals/stories/US-0001.md"
VERIFIED = replace(STORY, "status: open", "status: verified")
VALIDATED = replace(STORY, "status: open", "status: validated")


@criterion("US-0085", "AC-5")
class ReservedStatusAgainstParents(ProjectTest):
    """reserved-status (31) asks who set the status, not which commit precedes in the log. Checked
    without test results, as they would excuse a story whose criteria are proven in acceptance."""

    change = StatusAgainstParents.change
    merge_main = StatusAgainstParents.merge_main
    branch_then_main = StatusAgainstParents.branch_then_main

    def setUp(self):
        super().setUp()
        self.commit({STORY_PATH: VERIFIED, REQ_PATH: IMPLEMENTED})

    def reserved(self) -> list:
        found = check.run(project.load(self.root, with_tests=False), with_tests=False)
        return [f.message for f in found if f.code == 31]

    def diverge(self, branch_files: dict, main_files: dict) -> None:
        self.run_git("switch", "-q", "-c", "feat/x")
        self.change(branch_files, "on the branch")
        self.run_git("switch", "-q", "main")
        self.change(main_files, "on main")
        self.run_git("switch", "-q", "feat/x")

    def merge_pending(self) -> None:
        self.run_git("merge", "-q", "--no-ff", "--no-commit", "main")

    def test_accepted_on_main_while_the_merge_is_pending(self):
        self.diverge({OTHER: OTHER_REQ}, {STORY_PATH: VALIDATED})
        self.merge_pending()
        self.assertEqual(self.reserved(), [])
        self.run_git("commit", "-q", "--no-edit")
        self.assertEqual(self.reserved(), [])

    def test_accepted_on_main_after_an_older_commit_touched_the_story(self):
        touched = replace(VERIFIED, "title: ", "title: Newly worded ")
        self.diverge({STORY_PATH: touched}, {STORY_PATH: VALIDATED})
        self.run_git("merge", "-q", "--no-ff", "--no-commit", "-X", "theirs", "main")
        self.assertEqual(self.reserved(), [])
        self.run_git("commit", "-q", "--no-edit")
        self.assertIn("status: validated", (self.root / STORY_PATH).read_text(encoding="utf-8"))
        self.assertEqual(self.reserved(), [])

    def test_set_on_the_branch_is_still_reported_after_merging_main(self):
        self.branch_then_main({STORY_PATH: VALIDATED}, {OTHER: OTHER_REQ})
        found = self.reserved()
        self.assertEqual(len(found), 1, found)
        self.assertIn("US-0001 set to validated in commit", found[0])

    def test_set_while_the_merge_is_pending_is_reported(self):
        self.diverge({OTHER: OTHER_REQ}, {"docs/x.md": "x\n"})
        self.merge_pending()
        self.write({STORY_PATH: VALIDATED}, base=False)
        found = self.reserved()
        self.assertEqual(len(found), 1, found)
        self.assertIn("US-0001 set to validated in the working tree", found[0])

    def test_set_by_the_merge_commit_itself_is_reported(self):
        self.diverge({OTHER: OTHER_REQ}, {"docs/x.md": "x\n"})
        self.merge_pending()
        self.change({STORY_PATH: VALIDATED}, "merge, and the story is accepted")
        found = self.reserved()
        self.assertEqual(len(found), 1, found)
        self.assertIn("US-0001 set to validated in commit", found[0])
