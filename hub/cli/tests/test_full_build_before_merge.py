"""A story is accepted before the full build, which then runs before the merge, where the profile wants
it (hub US-0108). US-0002 is finished on the main branch; the branch feat/x builds US-0001."""

from __future__ import annotations

import contextlib
import io
import json
import os
import time
from pathlib import Path

from support import PROFILE, ProjectTest, criterion
from test_acceptance_kind import GATE, IMPLEMENTED, REQ_PATH, STORY_PATH, story, verdict

from docspine.__main__ import main

ROOT = Path(__file__).resolve().parents[3]
SWITCHES = "accept_before_merge: true\nfull_build_before_merge: true\n"
RUNS = "acceptance/runs/req-results.json"
OWN, OTHER = "build/own/req-results.json", "build/other/req-results.json"
STORY_2 = STORY_PATH.replace("US-0001", "US-0002")
REQ_2 = REQ_PATH.replace("REQ-0001", "REQ-0002")


def second(text: str) -> str:
    return text.replace("US-0001", "US-0002").replace("REQ-0001", "REQ-0002")


def profile(switches: str) -> str:
    return PROFILE.replace("sources:", switches + "sources:")


class FullBuildCase(ProjectTest):
    switches = SWITCHES

    def setUp(self):
        super().setUp()
        self.commit({".gitignore": "build/\n"}, "start")
        self.write({".gitignore": "build/\n", "src/app.py": "v1\n", ".spine/PROFILE.md": profile(self.switches),
                    REQ_2: second(IMPLEMENTED), STORY_2: second(story("verified")), OTHER: second(GATE)}, base=False)
        self.age(OTHER, -5)
        self.commit_all("US-0002 is finished")
        self.run_git("switch", "-q", "-c", "feat/x")
        (self.root / OTHER).unlink()  # a working tree of its own starts without results
        self.write({"src/app.py": "v2\n", STORY_PATH: story("verified"), REQ_PATH: IMPLEMENTED}, base=False)
        self.age("src/app.py", 0)
        self.partial_run()
        self.commit_all("build: US-0001")

    def age(self, rel: str, seconds: int) -> None:
        then = time.time() - seconds
        os.utime(self.root / rel, (then, then))

    def partial_run(self, results: str = GATE) -> None:
        self.write({OWN: results}, base=False)
        self.age(OWN, -5)

    def full_run(self, other: str = second(GATE)) -> None:
        self.partial_run()
        self.write({OTHER: other}, base=False)
        self.age(OTHER, -5)

    def commit_all(self, message: str) -> None:
        self.cli("render")
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", message)

    def accepted(self) -> None:
        self.write({RUNS: json.dumps({"results": [verdict()]})}, base=False)

    def cli(self, *argv: str):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--root", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()

    def reasons(self, *argv: str) -> list:
        code, out, _ = self.cli("ready", *argv)
        lines = out.splitlines()
        self.assertEqual((code, lines[0]), (1, "not ready"), out)
        return [line[2:] for line in lines[1:]]

    def keys(self, *argv: str) -> list:
        return [line.split(":")[0] for line in self.reasons(*argv)]


class Switch(FullBuildCase):
    @criterion("US-0108", "AC-1")
    def test_off_everything_stays_as_before(self):
        for switches in ("accept_before_merge: true\n", "accept_before_merge: true\nfull_build_before_merge: false\n"):
            self.write({".spine/PROFILE.md": profile(switches)}, base=False)
            self.commit_all("switch off")
            code, out, err = self.cli("ready", "--accept", "US-0001")
            self.assertEqual((code, out), (2, ""))
            self.assertIn("full_build_before_merge", err)
            self.assertEqual(self.keys(), ["check", "not-accepted"])
            self.full_run()
            self.age(OTHER, 500)  # one old file among fresh ones was no reason before
            self.assertEqual(self.keys(), ["not-accepted"])
            (self.root / OTHER).unlink()
            self.accepted()
            code, out, _ = self.cli("decide", "validate", "US-0001")
            self.assertEqual(code, 1)
            self.assertIn("US-0002", out)
            self.run_git("checkout", "-q", "--", ".")
            self.run_git("clean", "-q", "-fd", "acceptance")

    @criterion("US-0108", "AC-1")
    def test_the_value_is_checked(self):
        for switches, found in (("accept_before_merge: true\nfull_build_before_merge: maybe\n", "must be true or false"),
                                ("full_build_before_merge: true\n", "needs 'accept_before_merge: true'")):
            self.write({".spine/PROFILE.md": profile(switches)}, base=False)
            code, out, _ = self.cli("check", "--without-tests")
            self.assertEqual(code, 1)
            self.assertIn("(error 1)", out)
            self.assertIn(f"'full_build_before_merge' {found}", out)

    @criterion("US-0108", "AC-1")
    def test_the_option_belongs_to_ready_and_needs_a_story(self):
        self.assertEqual(self.cli("check", "--accept", "US-0001")[0], 2)
        self.assertEqual(self.cli("ready", "--accept", "US-0099")[0], 2)


class ReadyForAcceptance(FullBuildCase):
    @criterion("US-0108", "AC-2", "AC-4")
    def test_ready_after_the_tests_of_the_story_alone(self):
        self.assertEqual(self.cli("check")[0], 1)  # US-0002 has no results here
        self.assertEqual(self.cli("ready", "--accept", "US-0001")[:2], (0, "ready for acceptance\n"))

    @criterion("US-0108", "AC-4")
    def test_the_main_branch_may_be_ahead(self):
        self.run_git("switch", "-q", "main")
        self.write({"src/other.py": "new\n"}, base=False)
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "main moves on")
        self.run_git("switch", "-q", "feat/x")
        self.partial_run()
        self.assertIn("main-not-merged", self.keys())
        self.assertEqual(self.cli("ready", "--accept", "US-0001")[:2], (0, "ready for acceptance\n"))

    @criterion("US-0108", "AC-3")
    def test_a_criterion_without_proof_is_named(self):
        self.partial_run(json.dumps({"results": []}))
        found = self.reasons("--accept", "US-0001")
        self.assertEqual([r.rsplit(":", 1)[0] for r in found], ["not-proven: US-0001 AC-1", "not-proven: US-0001 AC-2"])

    @criterion("US-0108", "AC-2", "AC-3")
    def test_results_older_than_the_code_are_no_proof(self):
        self.age(OWN, 500)
        self.write({OTHER: second(GATE)}, base=False)
        self.age(OTHER, -5)  # fresh results of another story do not help
        found = self.reasons("--accept", "US-0001")
        self.assertEqual([r.split(": its")[0] for r in found], ["stale-results: US-0001 AC-1", "stale-results: US-0001 AC-2"])

    @criterion("US-0108", "AC-2", "AC-3")
    def test_a_red_test_of_any_story_is_named(self):
        self.full_run(second(GATE).replace("passed", "failed"))
        self.assertEqual(self.reasons("--accept", "US-0001"), ["failed-tests: REQ-0002"])

    @criterion("US-0108", "AC-2", "AC-3")
    def test_uncommitted_status_results_and_check(self):
        self.write({"src/app.py": "v2\n", "src/new.py": "x\n"}, base=False)
        self.partial_run()
        self.assertEqual(self.keys("--accept", "US-0001"), ["uncommitted"])
        self.commit_all("more")
        (self.root / OWN).unlink()
        self.assertEqual(self.keys("--accept", "US-0001"), ["no-results"])
        self.partial_run()
        self.write({STORY_PATH: story("in-progress")}, base=False)
        self.commit_all("open again")
        self.assertEqual(self.keys("--accept", "US-0001"), ["not-verified"])
        self.write({STORY_PATH: story("verified") + "\n[gone](gone.md)\n"}, base=False)
        self.commit_all("a broken link")
        self.assertEqual(self.keys("--accept", "US-0001"), ["check"])

    @criterion("US-0108", "AC-2", "AC-3")
    def test_only_open_assumptions_of_the_story_count(self):
        note = "\n## Assumptions\n\n- AC-1 (build, open): Sorted by date.\n"
        on = {".spine/PROFILE.md": profile(SWITCHES + "build_assumptions: true\n")}
        self.write({**on, STORY_2: second(story("verified")) + note}, base=False)
        self.commit_all("assumption elsewhere")
        self.assertEqual(self.cli("ready", "--accept", "US-0001")[0], 0)
        self.write({STORY_PATH: story("verified") + note}, base=False)
        self.commit_all("assumption here")
        self.assertEqual(self.reasons("--accept", "US-0001"), ["open-assumptions: US-0001 AC-1: Sorted by date."])


class Validate(FullBuildCase):
    @criterion("US-0108", "AC-5")
    def test_validated_while_results_of_other_stories_are_missing(self):
        self.accepted()
        code, out, err = self.cli("decide", "validate", "US-0001")
        self.assertEqual(code, 0, out + err)
        self.assertIn("status: validated", (self.root / STORY_PATH).read_text(encoding="utf-8"))
        self.assertIn("warning: the full build is still to run before the merge", out)
        self.assertNotIn("(error", out)

    @criterion("US-0108", "AC-5")
    def test_another_story_accepted_before_is_not_in_the_way(self):
        accepted = json.loads(second(json.dumps(verdict())))
        self.write({STORY_2: second(story("validated")),
                    RUNS: json.dumps({"results": [verdict(), accepted]})}, base=False)
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "accept: US-0002\n\nSpoke: acceptance")
        self.write({".spine/spokes/acceptance.yaml":
                    "name: acceptance\nwrites:\n  fields: {story: [status]}\n  status: {story: [validated]}\n"}, base=False)
        code, out, err = self.cli("decide", "validate", "US-0001")
        self.assertEqual(code, 0, out + err)

    @criterion("US-0108", "AC-5")
    def test_a_red_test_of_another_story_is_named(self):
        self.accepted()
        self.full_run(second(GATE).replace("passed", "failed"))
        code, out, _ = self.cli("decide", "validate", "US-0001")
        self.assertEqual(code, 1)
        self.assertIn("US-0002.md: criterion-not-proven (error 34)", out)
        self.assertIn("a test failed", out)

    @criterion("US-0108", "AC-5")
    def test_the_story_itself_still_needs_its_proof(self):
        self.accepted()
        self.partial_run(json.dumps({"results": []}))
        code, _, err = self.cli("decide", "validate", "US-0001")
        self.assertEqual(code, 2)
        self.assertIn("nothing written", err)


class BeforeTheMerge(FullBuildCase):
    def accept(self) -> None:
        self.accepted()
        self.assertEqual(self.cli("decide", "validate", "US-0001")[0], 0)
        self.commit_all("accept: US-0001 validated")

    @criterion("US-0108", "AC-6")
    def test_partial_results_never_suffice(self):
        self.accept()
        found = self.reasons()
        self.assertEqual([r.split(":")[0] for r in found], ["check"])
        self.assertTrue(found[0].endswith("; not proven in the gate: US-0002"), found)

    @criterion("US-0108", "AC-7")
    def test_an_old_full_run_and_a_partial_run_do_not_suffice(self):
        self.accept()
        self.full_run()
        self.age(OTHER, 500)
        self.age(OWN, 500)
        self.assertEqual(self.keys(), ["stale-results"])
        self.partial_run()  # only the tests of US-0001 ran on the current state
        found = self.reasons()
        self.assertEqual([r.split(":")[0] for r in found], ["stale-results"])
        self.assertIn(OTHER, found[0])

    @criterion("US-0108", "AC-7")
    def test_old_verdicts_of_an_acceptance_do_not_count(self):
        self.accept()
        self.full_run()
        self.age(RUNS, 5000)
        self.assertEqual(self.cli("ready")[:2], (0, "ready\n"))

    @criterion("US-0108", "AC-8")
    def test_ready_after_the_full_build_on_the_state_of_the_main_branch(self):
        self.accept()
        self.run_git("switch", "-q", "main")
        self.write({"src/other.py": "new\n"}, base=False)
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "main moves on")
        self.run_git("switch", "-q", "feat/x")
        self.run_git("merge", "-q", "--no-edit", "main")
        self.full_run()
        self.cli("render", "--complete")
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "--allow-empty", "-m", "rendered")
        self.assertEqual(self.cli("ready")[:2], (0, "ready\n"))


class Texts(FullBuildCase):
    @staticmethod
    def flat(rel: str) -> str:
        return " ".join((ROOT / rel).read_text(encoding="utf-8").split())

    @criterion("US-0108", "AC-9")
    def test_standard_method_and_changelog(self):
        standard, method = self.flat("hub/standard/en/STANDARD.md"), self.flat("specification/standard/en/METHOD.md")
        self.assertIn("full_build_before_merge: false", standard)
        for words in ("`ready --accept <story>`", "`not-proven`", "`failed-tests`", "`not-verified`"):
            self.assertIn(words, standard)
        order = ["run the tests of its criteria and of the neighbours", "the person accepts",
                 "bring the main branch in", "run the full build", "`render --complete`", "merge when `ready`"]
        part = method[method.index("**One full build per story, where the profile says so.**"):]
        self.assertEqual(sorted(order, key=part.index), order)
        self.assertIn("full_build_before_merge", method[method.index("### 8.2"):])
        changelog = (ROOT / "hub/CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("full_build_before_merge", changelog[:changelog.index("## 0.73")])

    @criterion("US-0108", "AC-10")
    def test_a_fix_after_the_acceptance(self):
        method = self.flat("specification/standard/en/METHOD.md")
        self.assertIn("the story stays `validated`, and the person decides whether to accept it again; that is "
                      "recommended only when the fix changed behaviour the person sees", method)
