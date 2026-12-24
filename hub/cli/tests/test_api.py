"""The checker as access for spokes: query and next-id (ADR-0034, US-0031)."""

from __future__ import annotations

import contextlib
import io
import json

from support import STORY, ProjectTest, criterion, replace, req

from docspine.__main__ import main
from docspine.criteria import fingerprint

STORY_PATH = "docs/01-goals/stories/US-0001.md"


class CliTest(ProjectTest):
    def cli(self, *argv: str):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--root", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()


@req("REQ-0097")
class Query(CliTest):
    def test_requirements_as_json(self):
        self.write({})
        code, out, _ = self.cli("query", "requirement")
        self.assertEqual(code, 0)
        items = json.loads(out)
        self.assertEqual([(i["id"], i["status"], i["path"]) for i in items],
                         [("REQ-0001", "planned", "docs/01-goals/requirements/REQ-0001.md")])
        self.assertEqual(items[0]["front_matter"]["obligation"], "MUST")

    def test_story_with_its_criteria(self):
        story = STORY + "\n## Acceptance criteria\n\n- AC-1: Shows up (REQ-0001).\n- AC-2: UNKNOWN — open question: sorted?\n"
        self.write({STORY_PATH: story})
        criteria = json.loads(self.cli("query", "story")[1])[0]["criteria"]
        keys = ("gate", "acceptance", "accepted")   # the state of the acceptance, US-0106 AC-8
        criteria = [{k: v for k, v in c.items() if k not in keys} for c in criteria]
        self.assertEqual(criteria, [
            {"id": "AC-1", "text": "Shows up (REQ-0001).", "requirements": ["REQ-0001"], "open": False,
             "criterion_hash": fingerprint("Shows up."), "superseded_by": None, "acceptance_kind": "gate"},
            {"id": "AC-2", "text": "UNKNOWN — open question: sorted?", "requirements": [], "open": True,
             "criterion_hash": fingerprint("UNKNOWN — open question: sorted?"), "superseded_by": None, "acceptance_kind": "gate"}])

    def test_unknown_kind(self):
        self.write({})
        code, _, err = self.cli("query", "storys")
        self.assertEqual(code, 2)
        self.assertIn("requirement", err)


@req("REQ-0098")
class NextId(CliTest):
    def test_after_the_highest_in_the_working_tree(self):
        self.write({"docs/01-goals/requirements/REQ-0007.md": None})
        self.assertEqual(self.cli("next-id", "REQ")[1].strip(), "REQ-0002")

    def test_ids_reserved_on_another_branch(self):
        self.commit()
        self.run_git("switch", "-q", "-c", "feat/other")
        self.commit({"docs/01-goals/requirements/REQ-0004.md":
                     "---\nid: REQ-0004\nstatement: x\nobligation: MUST\nstatus: proposed\nrationale: r\n---\n"})
        self.run_git("switch", "-q", "main")
        self.assertEqual(self.cli("next-id", "REQ")[1].strip(), "REQ-0005")

    def test_risk_prefix(self):
        risk = "---\nid: SEC-0003\ntitle: t\nstatus: open\n---\n"
        self.write({"docs/11-risks/SEC-0003.md": risk})
        self.assertEqual(self.cli("next-id", "SEC")[1].strip(), "SEC-0004")
        self.assertEqual(self.cli("next-id", "TD")[1].strip(), "TD-0001")

    def test_prefix_of_a_spoke(self):
        self.write({".spine/spokes/arch.yaml": "name: arch\nprefixes: {risk: [ARCH]}\n"})
        self.assertEqual(self.cli("next-id", "ARCH")[1].strip(), "ARCH-0001")

    def test_unknown_prefix(self):
        self.write({})
        code, _, err = self.cli("next-id", "XYZ")
        self.assertEqual(code, 2)
        self.assertIn("XYZ", err)


class QueryAt(CliTest):
    """query on a committed state, not on the working tree (hub ADR-0051)."""

    def setUp(self):
        super().setUp()
        self.commit()
        # a build in progress: the working tree says verified, the commit still planned
        self.write({STORY_PATH: replace(STORY, "status: open", "status: verified")})

    def statuses(self, *argv):
        code, out, err = self.cli("query", "story", *argv)
        self.assertEqual(code, 0, err)
        return [(i["id"], i["status"]) for i in json.loads(out)]

    @criterion("US-0076", "AC-1")
    def test_committed_state_of_a_branch(self):
        self.assertEqual(self.statuses("--at", "main"), [("US-0001", "open")])

    @criterion("US-0076", "AC-1")
    def test_commit_and_tag(self):
        self.run_git("tag", "v1")
        sha = self.run_git("rev-parse", "HEAD").strip()
        self.assertEqual(self.statuses("--at", "v1"), [("US-0001", "open")])
        self.assertEqual(self.statuses("--at", sha), [("US-0001", "open")])

    @criterion("US-0076", "AC-1")
    def test_criteria_as_committed(self):
        self.write({STORY_PATH: STORY + "\n## Acceptance criteria\n\n- AC-1: Shows up.\n"})
        items = json.loads(self.cli("query", "story", "--at", "main")[1])
        self.assertEqual(items[0]["criteria"], [])

    @criterion("US-0076", "AC-2")
    def test_without_a_state_the_working_tree(self):
        self.assertEqual(self.statuses(), [("US-0001", "verified")])


@criterion("US-0076", "AC-3")
class QueryAtUnknownState(CliTest):
    def test_unknown_state(self):
        self.commit()
        code, out, err = self.cli("query", "story", "--at", "no-such-branch")
        self.assertNotEqual(code, 0)
        self.assertEqual(out, "")
        self.assertIn("no-such-branch", err)

    def test_only_for_query(self):
        self.commit()
        code, _, err = self.cli("check", "--at", "main")
        self.assertEqual(code, 2)
        self.assertIn("--at", err)
