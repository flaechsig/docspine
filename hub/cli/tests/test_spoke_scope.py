"""Spokes write only in their registered scope; reserved statuses (ADR-0036, US-0030)."""

from __future__ import annotations

import json

from support import REQUIREMENT, STORY, ProjectTest, criterion, replace, req

STORY_PATH = "docs/01-goals/stories/US-0001.md"
REQ_PATH = "docs/01-goals/requirements/REQ-0001.md"
IMPLEMENTED = replace(REQUIREMENT, "status: planned", "status: implemented")
PASSED = json.dumps({"results": [{"req": "REQ-0001", "result": "passed"}]})
SECSPINE = """\
name: secspine
prefixes: {risk: [SEC]}
writes:
  create: {risk: [SEC]}
  fields: {risk: [status, superseded_by]}
  status: {risk: [open, superseded]}
"""
ACCSPINE = "name: accspine\nwrites:\n  fields: {story: [status]}\n  status: {story: [validated]}\n"


def risk(rid: str, severity: str = "high", status: str = "open") -> str:
    return f"---\nid: {rid}\ntitle: t\nstatus: {status}\nseverity: {severity}\n---\n\n# {rid}\n"


class SpokeTest(ProjectTest):
    def setUp(self):
        super().setUp()
        self.base = {".spine/spokes/secspine.yaml": SECSPINE, ".spine/spokes/accspine.yaml": ACCSPINE}
        self.commit(self.base, "start")
        self.run_git("switch", "-q", "-c", "security/test")

    def spoke_commit(self, files, spoke="secspine"):
        files = {**self.base, **files}
        self.commit(files, f"work\n\nSpoke: {spoke}")
        return files


@req("REQ-0107")
class SpokeScope(SpokeTest):
    def test_creating_what_it_may(self):
        files = self.spoke_commit({"docs/11-risks/SEC-0001.md": risk("SEC-0001")})
        self.assertEqual(self.codes(files), [])

    def test_creating_another_prefix(self):
        files = self.spoke_commit({"docs/11-risks/R-0001.md": risk("R-0001")})
        findings = self.findings(files)
        self.assertEqual([(f.code, f.path) for f in findings], [(30, "docs/11-risks/R-0001.md")])
        self.assertIn("may not create a risk with the prefix R", findings[0].message)

    def test_changing_a_field_outside_its_scope(self):
        files = self.spoke_commit({"docs/11-risks/SEC-0001.md": risk("SEC-0001")})
        files = self.spoke_commit({**files, "docs/11-risks/SEC-0001.md": risk("SEC-0001", severity="low")})
        findings = self.findings(files)
        self.assertEqual([f.code for f in findings], [30])
        self.assertIn("changes severity of SEC-0001", findings[0].message)

    def test_same_change_by_a_person_is_free(self):
        self.spoke_commit({"docs/11-risks/SEC-0001.md": risk("SEC-0001")})
        files = {**self.base, "docs/11-risks/SEC-0001.md": risk("SEC-0001", severity="low")}
        self.commit(files, "a person re-rates the risk")
        self.assertEqual(self.codes(files), [])

    def test_spoke_without_manifest(self):
        files = self.spoke_commit({"docs/11-risks/SEC-0001.md": risk("SEC-0001")}, spoke="archspine")
        findings = self.findings(files)
        self.assertIn((30, "."), [(f.code, f.path) for f in findings])
        self.assertTrue(any("archspine" in f.message for f in findings))


@req("REQ-0108")
class ReservedStatus(SpokeTest):
    def validated(self) -> dict:
        story = replace(STORY, "status: open", "status: validated")
        return {STORY_PATH: story, REQ_PATH: IMPLEMENTED, "req-results.json": PASSED}

    def test_set_by_the_responsible_spoke(self):
        files = self.spoke_commit(self.validated(), spoke="accspine")
        self.assertNotIn(31, self.codes(files))

    def test_set_in_a_commit_without_trailer(self):
        files = {**self.base, **self.validated()}
        self.commit(files, "build")
        findings = self.findings(files)
        self.assertIn(31, [f.code for f in findings])
        self.assertIn("only acceptance, accspine may set it", next(f for f in findings if f.code == 31).message)

    @criterion("US-0079", "AC-1")
    def test_message_says_what_a_proof_by_hand_needs(self):
        files = {**self.base, **self.validated()}
        self.commit(files, "a tool writes the click of a person")
        message = next(f for f in self.findings(files) if f.code == 31).message
        self.assertIn("evidence names the proof of the acceptance (such as a protocol)", message)
        self.assertIn("verification how and by whom it was accepted", message)

    def test_set_by_another_spoke(self):
        files = self.spoke_commit(self.validated(), spoke="secspine")
        self.assertIn(31, self.codes(files))

    def test_set_in_the_working_tree(self):
        self.assertIn(31, self.codes({**self.base, **self.validated()}))

    def test_accepted_by_hand(self):
        files = self.validated()
        files[STORY_PATH] = replace(files[STORY_PATH], "status: validated",
                                    "status: validated\nevidence: [docs/acceptance.md]\nverification: accepted by hand")
        files["docs/acceptance.md"] = "protocol\n"
        self.assertNotIn(31, self.codes({**self.base, **files}))


IMPLEMENTATION = """\
name: implementation
writes:
  create: {adr: [ADR]}
  fields: {requirement: [status, evidence, verification, confidence], story: [status], adr: [status, integration]}
  status: {requirement: [implemented], story: [in-progress, verified], adr: [proposed]}
"""
ADR_PATH = "docs/09-decisions/ADR-0001.md"


def criteria_story(text: str = "The order shows up.", status: str = "planned", gate: str = "") -> str:
    head = replace(STORY, "status: open", f"status: {status}")
    gate_cell = f" {gate} |" if gate else ""
    gate_head = " Gate |" if gate else ""
    return (f"{head}\n## Acceptance criteria\n\n| Criterion | Text | Refined by |{gate_head}\n"
            f"| --- | --- | --- |{' --- |' if gate else ''}\n| AC-1 | {text} | REQ-0001 |{gate_cell}\n")


def adr(context: str = "We need a store.", status: str = "proposed", region: str = "") -> str:
    return (f"---\nid: ADR-0001\ntitle: Store\nstatus: {status}\ndate: 2026-10-12\n---\n\n## Context\n\n{context}\n\n"
            f"## Decision\n\nA file.\n{region}")


class SpecificationText(SpokeTest):
    """A commit of a spoke changes neither the text of a requirement, nor a row of the acceptance
    criteria, nor the text of an ADR, unless its manifest allows it (implementation US-0042)."""

    def setUp(self):
        super().setUp()
        self.base = {**self.base, ".spine/spokes/implementation.yaml": IMPLEMENTATION,
                     STORY_PATH: criteria_story(), ADR_PATH: adr()}
        self.commit(self.base, "the specification")

    def build(self, files) -> list:
        files = self.spoke_commit(files, spoke="implementation")
        return [f for f in self.findings(files) if f.code == 30]

    def test_status_progress_is_fine(self):
        self.assertEqual(self.build({REQ_PATH: IMPLEMENTED, "req-results.json": PASSED,
                                     STORY_PATH: criteria_story(status="in-progress")}), [])

    def test_criterion_text(self):
        found = self.build({STORY_PATH: criteria_story("The order appears.")})
        self.assertEqual([(f.path, f.code) for f in found], [(STORY_PATH, 30)])
        self.assertIn("changes the text of AC-1 of US-0001", found[0].message)

    def test_new_or_removed_criterion(self):
        added = criteria_story() + "| AC-2 | Cancelled ones too. | — |\n"
        self.assertIn("AC-2", self.build({STORY_PATH: added})[0].message)

    def test_generated_cells_do_not_count(self):
        self.assertEqual(self.build({STORY_PATH: criteria_story(gate="✅ proven")}), [])

    def test_refined_by_does_not_count(self):
        story = criteria_story().replace("| REQ-0001 |", "| — |")
        self.assertEqual(self.build({STORY_PATH: story}), [])

    def test_requirement_statement(self):
        changed = replace(IMPLEMENTED, "The system shall do something.", "The system shall do less.")
        found = self.build({REQ_PATH: changed, "req-results.json": PASSED})
        self.assertEqual(len(found), 1)
        self.assertIn("changes statement of REQ-0001", found[0].message)

    def test_adr_text(self):
        found = self.build({ADR_PATH: adr("We need a database.")})
        self.assertEqual([f.path for f in found], [ADR_PATH])
        self.assertIn("changes the text of ADR-0001", found[0].message)

    def test_adr_generated_region_does_not_count(self):
        region = "\n## Requirements\n\n<!-- generated:requirements -->\n| REQ |\n<!-- /generated -->\n"
        self.assertEqual(self.build({ADR_PATH: adr(region=region)}), [])

    def test_whitespace_does_not_count(self):
        self.assertEqual(self.build({ADR_PATH: adr("We need  a store.\n")}), [])

    def test_same_change_by_a_person_is_free(self):
        files = {**self.base, ADR_PATH: adr("We need a database."), STORY_PATH: criteria_story("The order appears.")}
        self.commit(files, "the person rewords")
        self.assertEqual([f for f in self.findings(files) if f.code == 30], [])

    def test_manifest_may_allow_it(self):
        self.base[".spine/spokes/implementation.yaml"] = IMPLEMENTATION + "  text: {story: [criteria], adr: [body]}\n"
        self.commit(self.base, "a wider manifest")
        self.assertEqual(self.build({ADR_PATH: adr("We need a database."),
                                     STORY_PATH: criteria_story("The order appears.")}), [])
