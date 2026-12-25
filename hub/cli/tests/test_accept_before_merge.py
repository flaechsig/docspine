"""A story is accepted on its branch before the merge, where the profile wants it (hub US-0107)."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from support import PROFILE, criterion
from test_acceptance_kind import GATE, IMPLEMENTED, REQ_PATH, STORY_PATH, story, verdict
from test_ready import ReadyCase

from docspine import check, project

ROOT = Path(__file__).resolve().parents[3]
ON = PROFILE.replace("sources:", "accept_before_merge: true\nsources:")
RUNS = "acceptance/runs/req-results.json"


class AcceptBeforeMerge(ReadyCase):
    def setUp(self):
        super().setUp()
        self.run_git("switch", "-q", "main")
        self.change(".spine/PROFILE.md", ON)
        self.run_git("switch", "-q", "feat/x")
        self.run_git("merge", "-q", "main")
        self.tests_ran()

    def tests_ran(self) -> None:
        self.write({"req-results.json": GATE}, base=False)
        later = time.time() + 5
        os.utime(self.root / "req-results.json", (later, later))

    def commit_all(self) -> None:
        self.cli("render", "--complete")
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "state")

    def build(self, status: str = "verified") -> None:
        self.write({STORY_PATH: story(status), REQ_PATH: IMPLEMENTED}, base=False)
        self.commit_all()

    def reasons(self) -> list:
        return [line[2:] for line in self.cli("ready")[1].splitlines() if line.startswith("- ")]

    @criterion("US-0107", "AC-1")
    def test_a_verified_story_of_the_branch_is_named(self):
        self.build()
        found = self.reasons()
        self.assertEqual(len(found), 1, found)
        self.assertTrue(found[0].startswith("not-accepted: US-0001: no person accepted the story"), found)

    @criterion("US-0107", "AC-2")
    def test_only_validated_is_accepted(self):
        self.build()
        self.write({RUNS: json.dumps({"results": [verdict()]})}, base=False)
        self.commit_all()
        self.assertEqual(self.reasons(), ["not-accepted: US-0001: set it to validated: decide validate US-0001"])
        self.cli("decide", "validate", "US-0001")
        self.commit_all()
        self.assertEqual(self.cli("ready"), (0, "ready\n"))

    @criterion("US-0107", "AC-3")
    def test_verified_on_the_main_branch_before_does_not_count(self):
        self.build()
        self.run_git("branch", "-f", "main", "feat/x")
        self.change("src/app.py", "print('v3')\n")
        self.tests_ran()
        self.assertEqual(self.reasons(), [])

    @criterion("US-0107", "AC-3")
    def test_validated_on_the_main_branch_and_built_again_counts(self):
        self.build()
        self.write({RUNS: json.dumps({"results": [verdict()]})}, base=False)
        self.cli("decide", "validate", "US-0001")
        self.commit_all()
        self.run_git("branch", "-f", "main", "feat/x")
        self.build("in-progress")  # a criterion was newly worded
        self.build("verified")
        self.assertEqual([r.split(":")[0] for r in self.reasons()], ["not-accepted"])

    @criterion("US-0107", "AC-3")
    def test_a_story_in_progress_can_be_merged_early(self):
        self.build("in-progress")
        self.assertNotIn("not-accepted", self.keys(self.cli("ready")[1]))

    @criterion("US-0107", "AC-4")
    def test_off_by_default_and_the_value_is_checked(self):
        self.build()
        for value, keys in (("", []), ("accept_before_merge: false\n", [])):
            self.write({".spine/PROFILE.md": PROFILE.replace("sources:", value + "sources:")}, base=False)
            self.commit_all()
            self.assertEqual(self.reasons(), keys)
        self.write({".spine/PROFILE.md": PROFILE.replace("sources:", "accept_before_merge: maybe\nsources:")}, base=False)
        findings = check.run(project.load(self.root))
        self.assertTrue(any("accept_before_merge" in f.message for f in findings if f.code == 1))

    @criterion("US-0107", "AC-5")
    def test_standard_method_skill_and_changelog(self):
        flat = lambda rel: " ".join((ROOT / rel).read_text(encoding="utf-8").split())
        standard = flat("hub/standard/en/STANDARD.md")
        self.assertIn("accept_before_merge: false", standard)
        self.assertIn("`not-accepted`", standard)
        self.assertIn("**Accept before merging, where the profile says so.**", flat("specification/standard/en/METHOD.md"))
        self.assertIn("accept_before_merge: true", flat("acceptance/skills/spine-accept-guide/SKILL.md"))
        changelog = (ROOT / "hub/CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("accept_before_merge", changelog[:changelog.index("## 0.71")])
