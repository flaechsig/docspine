"""The checker as access for spokes: query and next-id (ADR-0034, US-0031)."""

from __future__ import annotations

import contextlib
import io
import json

from support import STORY, ProjectTest, req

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
        self.assertEqual(criteria, [
            {"id": "AC-1", "text": "Shows up (REQ-0001).", "requirements": ["REQ-0001"], "open": False,
             "criterion_hash": fingerprint("Shows up.")},
            {"id": "AC-2", "text": "UNKNOWN — open question: sorted?", "requirements": [], "open": True,
             "criterion_hash": fingerprint("UNKNOWN — open question: sorted?")}])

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
