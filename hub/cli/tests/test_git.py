"""Git as a prerequisite, the main branch and status transitions; validated (US-0029)."""

from __future__ import annotations

import json

from support import PROFILE, REQUIREMENT, STORY, ProjectTest, criterion, replace, req

from docspine import repo

REQ_PATH = "docs/01-goals/requirements/REQ-0001.md"
STORY_PATH = "docs/01-goals/stories/US-0001.md"
IMPLEMENTED = replace(REQUIREMENT, "status: planned", "status: implemented")
PASSED = json.dumps({"results": [{"req": "REQ-0001", "result": "passed"}]})


def status(text: str, value: str) -> str:
    import re
    return re.sub(r"^status: .*$", f"status: {value}", text, count=1, flags=re.M)


@req("REQ-0104")
class GitIsRequired(ProjectTest):
    git = False

    def test_outside_a_repository(self):
        findings = self.findings()
        self.assertEqual([(f.code, f.path) for f in findings], [(29, ".")])
        self.assertIn("not-a-git-repository (error 29)", str(findings[0]))

    def test_inside_a_repository(self):
        self.run_git("init", "-q", "-b", "main")
        self.assertEqual(self.codes(), [])


@req("REQ-0105")
class MainBranch(ProjectTest):
    def test_profile_names_it(self):
        profile = PROFILE.replace("language: en\n", "language: en\nmain_branch: trunk\n")
        self.commit({".spine/PROFILE.md": profile})
        self.assertEqual(repo.main_branch(self.root, {"main_branch": "trunk"}), "trunk")

    def test_origin_head(self):
        self.commit()
        self.run_git("update-ref", "refs/remotes/origin/develop", "HEAD")
        self.run_git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/develop")
        self.assertEqual(repo.main_branch(self.root, {}), "develop")

    def test_main_then_master(self):
        self.commit()
        self.assertEqual(repo.main_branch(self.root, {}), "main")
        self.run_git("branch", "-m", "main", "master")
        self.assertEqual(repo.main_branch(self.root, {}), "master")

    def test_no_branch_yet(self):
        self.assertIsNone(repo.main_branch(self.root, {}))


@req("REQ-0106")
class StatusTransitions(ProjectTest):
    def on_branch(self, files):
        self.run_git("switch", "-q", "-c", "feat/x")
        return self.findings(files)

    def test_skipping_the_release_is_reported(self):
        self.commit({REQ_PATH: status(REQUIREMENT, "proposed")})
        findings = self.on_branch({REQ_PATH: IMPLEMENTED, "req-results.json": PASSED})
        self.assertEqual([f.code for f in findings], [25])
        self.assertIn("from proposed to implemented in the working tree", findings[0].message)
        self.assertIn("planned, rejected, superseded", findings[0].message)

    def test_permitted_transition(self):
        self.commit({REQ_PATH: status(REQUIREMENT, "proposed")})
        self.assertEqual([f.code for f in self.on_branch({REQ_PATH: REQUIREMENT})], [])

    def test_set_back_after_a_hollow_test(self):
        self.commit({REQ_PATH: IMPLEMENTED, "req-results.json": PASSED})
        self.run_git("rm", "-q", "req-results.json")  # the hollow test no longer names the requirement
        self.assertEqual([f.code for f in self.on_branch({REQ_PATH: REQUIREMENT})], [])

    def test_final_status_stays(self):
        self.commit({REQ_PATH: status(REQUIREMENT, "rejected")})
        findings = self.on_branch({REQ_PATH: REQUIREMENT})
        self.assertEqual([f.code for f in findings], [25])
        self.assertIn("none, it is final", findings[0].message)

    def test_story_open_to_validated(self):
        self.commit({REQ_PATH: IMPLEMENTED, "req-results.json": PASSED})
        validated = replace(status(STORY, "validated"), "status: validated",
                            "status: validated\nevidence: [docs/x.md]\nverification: accepted by hand")
        findings = self.on_branch({STORY_PATH: validated, "docs/x.md": "x\n", REQ_PATH: IMPLEMENTED,
                                   "req-results.json": PASSED})
        self.assertEqual([f.code for f in findings], [25])

    def test_release_and_build_in_separate_commits(self):
        self.commit({REQ_PATH: status(REQUIREMENT, "proposed")})
        self.run_git("switch", "-q", "-c", "feat/x")
        self.commit({REQ_PATH: REQUIREMENT}, "release")
        self.commit({REQ_PATH: IMPLEMENTED, "req-results.json": PASSED}, "build")
        self.assertEqual(self.codes({REQ_PATH: IMPLEMENTED, "req-results.json": PASSED}), [])

    def test_release_and_build_in_one_commit(self):
        self.commit({REQ_PATH: status(REQUIREMENT, "proposed")})
        self.run_git("switch", "-q", "-c", "feat/x")
        self.commit({REQ_PATH: IMPLEMENTED, "req-results.json": PASSED}, "release and build")
        findings = self.findings({REQ_PATH: IMPLEMENTED, "req-results.json": PASSED})
        self.assertEqual([f.code for f in findings], [25])
        self.assertIn("from proposed to implemented in commit", findings[0].message)

    def test_jump_on_the_main_branch_in_the_working_tree(self):
        self.commit({REQ_PATH: status(REQUIREMENT, "proposed")})
        self.assertEqual(self.codes({REQ_PATH: IMPLEMENTED, "req-results.json": PASSED}), [25])

    def test_new_artifact_starts_anywhere(self):
        self.commit()
        new = replace(replace(IMPLEMENTED, "REQ-0001", "REQ-0002"), "Something", "Other")
        files = {"docs/01-goals/requirements/REQ-0002.md": new,
                 "req-results.json": json.dumps({"results": [{"req": "REQ-0002", "result": "passed"}]})}
        self.assertEqual([f.code for f in self.on_branch(files)], [])


@req("REQ-0142")
class ValidatedNeedsAcceptance(ProjectTest):
    STORY = replace(status(STORY, "validated"), "As a user",
                    "As a user") + "\n## Acceptance criteria\n\n- AC-1: Shows up (REQ-0001).\n- AC-2: Is sorted (REQ-0001).\n"

    def files(self, *results):
        entries = [{"req": "REQ-0001", "result": "passed", "level": "system"}] + [
            {"story": "US-0001", "criterion": ac, "result": r, "level": "acceptance"} for ac, r in results]
        return {STORY_PATH: self.STORY, REQ_PATH: IMPLEMENTED, "req-results.json": json.dumps({"results": entries})}

    def test_one_criterion_without_result(self):
        findings = self.findings(self.files(("AC-1", "passed")))
        self.assertEqual([f.code for f in findings], [26])
        # AC-2 is accepted by the gate (ADR-0056); what is missing is the person's verdict on the story
        self.assertIn("no person accepted the story as a whole", findings[0].message)

    def test_failed_result_does_not_count(self):
        self.assertEqual(self.codes(self.files(("AC-1", "passed"), ("AC-2", "failed"))), [26])

    def test_every_criterion_passed(self):
        self.assertEqual(self.codes(self.files(("AC-1", "passed"), ("AC-2", "passed"))), [])

    def test_result_in_the_gate_does_not_count(self):
        files = self.files(("AC-1", "passed"))
        entries = json.loads(files["req-results.json"])["results"]
        entries.append({"story": "US-0001", "criterion": "AC-2", "result": "passed"})
        files["req-results.json"] = json.dumps({"results": entries})
        findings = self.findings(files)
        self.assertEqual([f.code for f in findings], [26])
        self.assertIn("no person accepted the story as a whole", findings[0].message)

    def test_accepted_by_hand(self):
        by_hand = replace(self.STORY, "status: validated",
                          "status: validated\nevidence: [docs/acceptance.md]\nverification: accepted by the owner on 2026-10-11")
        files = self.files()
        files.update({STORY_PATH: by_hand, "docs/acceptance.md": "protocol\n"})
        self.assertEqual(self.codes(files), [])


@criterion("US-0029", "AC-7")
@criterion("US-0040", "AC-8")
@req("REQ-0179")
class ValidatedByKindOfAcceptance(ProjectTest):
    """validated: each criterion accepted by its kind (ADR-0056) and the story as a whole."""
    BASE = ValidatedNeedsAcceptance.STORY

    def files(self, story=None, *accept):
        entries = [{"req": "REQ-0001", "result": "passed", "level": "system"}]
        for ac, r in accept:
            entries.append({"story": "US-0001", "criterion": ac, "result": r, "level": "acceptance",
                            "execution": "automated"})
        return {STORY_PATH: story or self.BASE, REQ_PATH: IMPLEMENTED,
                "req-results.json": json.dumps({"results": entries})}

    @staticmethod
    def verdict(files):
        entries = json.loads(files["req-results.json"])["results"]
        entries.append({"story": "US-0001", "result": "passed", "level": "acceptance", "execution": "manual"})
        files["req-results.json"] = json.dumps({"results": entries})
        return files

    def kind(self, field):
        return replace(self.BASE, "status: validated", f"status: validated\n{field}: [AC-2]")

    def test_gate_and_verdict_on_the_story_suffice(self):
        self.assertEqual(self.codes(self.verdict(self.files())), [])

    def test_gate_without_verdict_on_the_story(self):
        findings = self.findings(self.files())
        self.assertEqual([f.code for f in findings], [26])
        self.assertIn("no person accepted the story as a whole", findings[0].message)

    def test_criterion_of_kind_test_needs_an_acceptance_test(self):
        files = self.verdict(self.files(self.kind("accepted_by_test")))
        findings = self.findings(files)
        self.assertEqual([f.code for f in findings], [26])
        self.assertIn("AC-2", findings[0].message)
        done = self.verdict(self.files(self.kind("accepted_by_test"), ("AC-2", "passed")))
        self.assertEqual(self.codes(done), [])

    def test_criterion_of_kind_person_needs_a_verdict(self):
        files = self.verdict(self.files(self.kind("accepted_by_person"), ("AC-2", "passed")))
        self.assertEqual([f.code for f in self.findings(files)], [26])

    def test_failed_result_in_acceptance_stands_against_the_gate(self):
        files = self.verdict(self.files(None, ("AC-2", "failed")))
        self.assertEqual([f.code for f in self.findings(files)], [26])

    def test_every_criterion_proven_in_acceptance_replaces_the_verdict(self):
        self.assertEqual(self.codes(self.files(None, ("AC-1", "passed"), ("AC-2", "passed"))), [])

    def test_proof_by_hand(self):
        by_hand = replace(self.BASE, "status: validated",
                          "status: validated\nevidence: [docs/acceptance.md]\nverification: accepted by the owner")
        files = self.files(by_hand)
        files["docs/acceptance.md"] = "protocol\n"
        self.assertEqual(self.codes(files), [])
