"""The kind of acceptance per criterion: gate, test or person (ADR-0056, US-0106)."""

from __future__ import annotations

import contextlib
import io
import json

from support import REQUIREMENT, STORY, ProjectTest, criterion, replace
from test_spoke_scope import IMPLEMENTATION, SpokeTest

from docspine import api, project, render
from docspine.__main__ import main

STORY_PATH = "docs/01-goals/stories/US-0001.md"
REQ_PATH = "docs/01-goals/requirements/REQ-0001.md"
RUNS = "acceptance/runs/req-results.json"
IMPLEMENTED = replace(REQUIREMENT, "status: planned", "status: implemented")
GATE = json.dumps({"results": [{"req": "REQ-0001", "result": "passed", "level": "system"}]})


def story(status: str = "verified", kinds: str = "") -> str:
    head = replace(STORY, "status: open", f"status: {status}{kinds}")
    return (head + "\n## Acceptance criteria\n\n| Criterion | Text | Refined by |\n| --- | --- | --- |\n"
            "| AC-1 | Shows up. | REQ-0001 |\n| AC-2 | Is sorted. | REQ-0001 |\n")


def verdict(ac=None, execution="manual", result="passed") -> dict:
    entry = {"story": "US-0001", "result": result, "level": "acceptance", "execution": execution,
             "test": "lokal: walkthrough"}
    if ac:
        entry["criterion"] = ac
    return entry


class KindTest(ProjectTest):
    def files(self, status="validated", kinds="", *verdicts) -> dict:
        out = {STORY_PATH: story(status, kinds), REQ_PATH: IMPLEMENTED, "req-results.json": GATE,
               ".spine/acceptance/spoke.yaml": "name: acceptance\n"}
        if verdicts:
            out[RUNS] = json.dumps({"results": list(verdicts)})
        return out

    def found(self, *args, code=26):
        return [f for f in self.findings(self.files(*args)) if f.code == code]


@criterion("US-0106", "AC-1")
class KindFields(KindTest):
    def test_kinds_of_the_criteria(self):
        self.write(self.files("verified", "\naccepted_by_test: [AC-1]\naccepted_by_person: [AC-2]"))
        from docspine import check
        proj = project.load(self.root)
        self.assertEqual(check.acceptance_kinds(proj, proj.by_id("story")["US-0001"]), {"AC-1": "test", "AC-2": "person"})

    def test_unknown_criterion(self):
        found = self.found("verified", "\naccepted_by_person: [AC-9]", code=46)
        self.assertEqual(len(found), 1)
        self.assertIn("accepted_by_person names AC-9, which is no criterion of US-0001", found[0].message)

    def test_criterion_in_both_fields(self):
        found = self.found("verified", "\naccepted_by_test: [AC-1]\naccepted_by_person: [AC-1]", code=46)
        self.assertEqual(len(found), 1)
        self.assertIn("AC-1 stands in accepted_by_test and in accepted_by_person", found[0].message)

    def test_without_the_fields_every_criterion_is_gate(self):
        self.assertEqual(self.found("verified", code=46), [])


@criterion("US-0106", "AC-2")
class GateSufficesCell(KindTest):
    def rendered(self, language="en"):
        files = self.files("verified", "\naccepted_by_person: [AC-2]")
        if language == "de":
            files[".spine/PROFILE.md"] = "---\nlanguage: de\n---\n"
            files[STORY_PATH] = files[STORY_PATH].replace("## Acceptance criteria", "## Akzeptanzkriterien")
        self.write(files)
        render.run(project.load(self.root))
        return (self.root / STORY_PATH).read_text(encoding="utf-8")

    def test_gate_suffices_and_person_waits(self):
        text = self.rendered()
        self.assertIn("| AC-1 | Shows up. | REQ-0001 | ✅ proven | — gate suffices |", text)
        self.assertIn("| AC-2 | Is sorted. | REQ-0001 | ✅ proven | — no test |", text)

    def test_in_german(self):
        self.assertIn("| — Gate genügt |", self.rendered("de"))


@criterion("US-0106", "AC-3")
class ValidatedByKind(KindTest):
    def test_gate_and_the_verdict_on_the_story(self):
        self.assertEqual(self.found("validated", "", verdict()), [])

    def test_without_the_verdict_on_the_story(self):
        found = self.found("validated", "")
        self.assertEqual(len(found), 1)
        self.assertIn("no person accepted the story as a whole", found[0].message)

    def test_person_needs_a_verdict_by_hand(self):
        found = self.found("validated", "\naccepted_by_person: [AC-2]", verdict(), verdict("AC-2", "automated"))
        self.assertEqual(len(found), 1)
        self.assertIn("AC-2 has no passing acceptance result", found[0].message)
        self.assertEqual(self.found("validated", "\naccepted_by_person: [AC-2]", verdict(), verdict("AC-2")), [])

    def test_test_needs_an_automated_result(self):
        found = self.found("validated", "\naccepted_by_test: [AC-1]", verdict(), verdict("AC-1"))
        self.assertIn("AC-1 has no passing acceptance result", found[0].message)
        self.assertEqual(self.found("validated", "\naccepted_by_test: [AC-1]", verdict(),
                                    verdict("AC-1", "automated")), [])

    def test_decide_validate_checks_the_same(self):
        self.write(self.files("verified", "\naccepted_by_person: [AC-2]", verdict()))
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--root", str(self.root), "decide", "validate", "US-0001"])
        self.assertEqual(code, 2)
        self.assertIn("AC-2 not proven in acceptance", err.getvalue())
        self.write(self.files("verified", "\naccepted_by_person: [AC-2]", verdict(), verdict("AC-2")))
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--root", str(self.root), "decide", "validate", "US-0001"])
        self.assertNotEqual(code, 2, err.getvalue())
        self.assertIn("status: validated", (self.root / STORY_PATH).read_text(encoding="utf-8"))


@criterion("US-0106", "AC-4")
class BuildMayOnlyRaise(SpokeTest):
    def setUp(self):
        super().setUp()
        manifest = IMPLEMENTATION.replace("story: [status]", "story: [status, accepted_by_test, accepted_by_person]")
        self.base = {**self.base, ".spine/spokes/implementation.yaml": manifest,
                     STORY_PATH: story("planned", "\naccepted_by_test: [AC-1]")}
        self.commit(self.base, "the specification")

    def build(self, kinds: str) -> list:
        files = self.spoke_commit({STORY_PATH: story("planned", kinds)}, spoke="implementation")
        return [f for f in self.findings(files) if f.code == 30]

    def test_raising_is_fine(self):
        self.assertEqual(self.build("\naccepted_by_person: [AC-1, AC-2]"), [])

    def test_lowering_is_out_of_scope(self):
        found = self.build("")
        self.assertEqual(len(found), 1)
        self.assertIn("lowers the kind of acceptance of US-0001: AC-1 from test to gate", found[0].message)


@criterion("US-0106", "AC-5")
class ValidatedBefore(KindTest):
    def test_a_verdict_per_criterion_stands_for_the_story(self):
        self.assertEqual(self.found("validated", "", verdict("AC-1"), verdict("AC-2")), [])


@criterion("US-0106", "AC-6")
class QueryKind(KindTest):
    def test_query_story_names_the_kind(self):
        self.write(self.files("verified", "\naccepted_by_person: [AC-2]"))
        stories = json.loads(api.query(project.load(self.root), "story"))
        kinds = {c["id"]: c["acceptance_kind"] for c in stories[0]["criteria"]}
        self.assertEqual(kinds, {"AC-1": "gate", "AC-2": "person"})
