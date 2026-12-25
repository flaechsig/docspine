"""Links of the chain that must not break unnoticed (US-0027, layer A of the safety net),
and the manifests of spokes (US-0030). Built in phase 1; until then they were skipped targets.
"""

from __future__ import annotations

import json
import unittest

from support import PROFILE, REQUIREMENT, STORY, ProjectTest, replace, req

from docspine import project

STORY_PATH = "docs/01-goals/stories/US-0001.md"
REQ_PATH = "docs/01-goals/requirements/REQ-0001.md"

SUPERSEDED_REQ = replace(REQUIREMENT, "status: planned", "status: superseded\nsuperseded_by: [REQ-0002]")
SUCCESSOR = replace(replace(REQUIREMENT, "REQ-0001", "REQ-0002"), "Something", "Something better")
IMPLEMENTED = replace(REQUIREMENT, "status: planned", "status: implemented")
PASSED = json.dumps({"results": [{"req": "REQ-0001", "result": "passed", "level": "system"}]})


def with_acceptance(story: str, *items: str) -> str:
    return story + "\n## Acceptance criteria\n\n" + "\n".join(items) + "\n"


def results(*entries: dict) -> str:
    return json.dumps({"results": list(entries)})


@req("REQ-0068")
class SupersededReference(ProjectTest):
    def superseded(self, story: str) -> dict:
        return {STORY_PATH: story, REQ_PATH: SUPERSEDED_REQ,
                "docs/01-goals/requirements/REQ-0002.md": SUCCESSOR}

    def test_open_story_names_superseded_requirement(self):
        findings = self.findings(self.superseded(STORY))
        self.assertEqual([(f.code, f.path) for f in findings], [(21, STORY_PATH)])
        self.assertIn("REQ-0002", findings[0].message)

    def test_criterion_names_superseded_requirement(self):
        story = with_acceptance(replace(STORY, "[REQ-0001]", "[REQ-0002]"), "- AC-1: Shows up (REQ-0001).")
        self.assertEqual(self.codes(self.superseded(story)), [21])

    def test_rejected_requirement(self):
        rejected = replace(REQUIREMENT, "status: planned", "status: rejected")
        self.assertEqual(self.codes({REQ_PATH: rejected}), [21])

    def test_verified_story_is_left_to_error_6(self):
        story = replace(STORY, "status: open", "status: verified")
        self.assertNotIn(21, self.codes(self.superseded(story)))


@req("REQ-0069")
class VerifiedWithOpenQuestion(ProjectTest):
    def test_open_question_in_verified_story(self):
        story = with_acceptance(replace(STORY, "status: open", "status: verified"),
                                "- AC-1: Shows up (REQ-0001).",
                                "- AC-2: UNKNOWN — open question: who sees cancelled orders?")
        files = {STORY_PATH: story, REQ_PATH: IMPLEMENTED, "req-results.json": PASSED}
        self.assertEqual(self.codes(files), [22])

    def test_open_question_in_open_story_is_fine(self):
        story = with_acceptance(STORY, "- AC-1: UNKNOWN — open question: who sees cancelled orders?")
        self.assertEqual(self.codes({STORY_PATH: story}), [])


@req("REQ-0095")
class UnknownField(ProjectTest):
    def test_unknown_field(self):
        findings = self.findings({REQ_PATH: replace(REQUIREMENT, "source:", "source:\nconfidance: verified")})
        self.assertEqual([(f.code, f.path) for f in findings], [(23, REQ_PATH)])
        self.assertIn("confidance", findings[0].message)

    def test_field_of_another_kind(self):
        adr = ("---\nid: ADR-0001\ntitle: A decision\nstatus: accepted\ndate: 2026-10-11\n"
               "confidence: n/a\n---\n\n# ADR-0001 — A decision\n")
        self.assertEqual(self.codes({"docs/09-decisions/ADR-0001.md": adr}), [23])

    def test_standard_fields_only(self):
        self.assertEqual(self.codes(), [])


MANIFEST = """\
name: secspine
model: ">=1.0, <2.0"
prefixes: {risk: [SEC]}
fields: {requirement: [publish], risk: [publish]}
values: {risk.severity: [info]}
"""


@req("REQ-0094")
class DeclaredExtension(ProjectTest):
    def published(self) -> dict:
        return {REQ_PATH: replace(REQUIREMENT, "source:", "source:\npublish: 2026-11-01")}

    def test_declared_field_is_accepted(self):
        files = self.published()
        files[".spine/spokes/secspine.yaml"] = MANIFEST
        self.assertEqual(self.codes(files), [])

    def test_undeclared_field_is_not(self):
        self.assertEqual(self.codes(self.published()), [23])

    def test_declared_value_is_accepted(self):
        risk = ("---\nid: SEC-0001\ntitle: Info\nstatus: open\nseverity: info\n---\n\n# SEC-0001\n")
        self.assertEqual(self.codes({"docs/11-risks/SEC-0001.md": risk}), [23])
        self.assertEqual(self.codes({"docs/11-risks/SEC-0001.md": risk, ".spine/spokes/secspine.yaml": MANIFEST}), [])

    def test_declared_prefix_is_accepted(self):
        manifest = MANIFEST.replace("prefixes: {risk: [SEC]}", "prefixes: {risk: [ARCH]}")
        risk = "---\nid: ARCH-0001\ntitle: Layers\nstatus: open\n---\n\n# ARCH-0001\n"
        self.assertEqual(self.codes({"docs/11-risks/ARCH-0001.md": risk}), [2])
        self.assertEqual(self.codes({"docs/11-risks/ARCH-0001.md": risk, ".spine/spokes/arch.yaml": manifest}), [])


@req("REQ-0096")
class SpokeModelMismatch(ProjectTest):
    def test_spoke_for_another_model(self):
        manifest = MANIFEST.replace('">=1.0, <2.0"', '">=2.0"')
        findings = self.findings({".spine/spokes/secspine.yaml": manifest})
        self.assertEqual([(f.code, f.path) for f in findings], [(27, ".spine/spokes/secspine.yaml")])
        self.assertIn("model 1.0", findings[0].message)

    def test_spoke_for_this_model(self):
        self.assertEqual(self.codes({".spine/spokes/secspine.yaml": MANIFEST}), [])

    def test_broken_manifest(self):
        self.assertEqual(self.codes({".spine/spokes/secspine.yaml": "name: [unclosed\n"}), [1])


@req("REQ-0090")
class ClosedRiskWithoutStory(ProjectTest):
    RISK = ("---\nid: SEC-0002\ntitle: Pfade ungeprüft\nstatus: closed\nseverity: high\n---\n\n"
            "# SEC-0002 — Pfade ungeprüft\n")

    def test_closed_without_story(self):
        findings = self.findings({"docs/11-risks/SEC-0002.md": self.RISK})
        self.assertEqual([(f.code, f.path) for f in findings], [(24, "docs/11-risks/SEC-0002.md")])

    def test_closed_with_verified_story(self):
        story = replace(replace(STORY, "status: open", "status: verified"), "requirements: [REQ-0001]",
                        "requirements: [REQ-0001]\naddresses: [SEC-0002]")
        files = {"docs/11-risks/SEC-0002.md": self.RISK, STORY_PATH: story, REQ_PATH: IMPLEMENTED,
                 "req-results.json": PASSED}
        self.assertEqual(self.codes(files), [])


@req("REQ-0072")
class SkippedIsNotPassed(ProjectTest):
    def test_only_skipped_results(self):
        self.write({"req-results.json": results({"req": "REQ-0001", "result": "skipped"})})
        self.assertEqual(project.load(self.root).passed(), {"REQ-0001": False})

    def test_implemented_with_only_skipped_results(self):
        files = {REQ_PATH: IMPLEMENTED, "req-results.json": results({"req": "REQ-0001", "result": "skipped"})}
        self.assertEqual(self.codes(files), [8])

    def test_skipped_next_to_passed(self):
        files = {REQ_PATH: IMPLEMENTED, "req-results.json": results(
            {"req": "REQ-0001", "result": "skipped"}, {"req": "REQ-0001", "result": "passed"})}
        self.assertEqual(self.codes(files), [])


@req("REQ-0073")
class ResultsFileAnywhere(ProjectTest):
    def test_outside_test_reports(self):
        profile = PROFILE.replace("language: en\n", "language: en\ntest_reports: [cli]\n")
        self.write({".spine/PROFILE.md": profile, "cli/.keep": "",
                    "evals/req-results.json": results({"req": "REQ-0001", "result": "passed"})})
        self.assertEqual([(r.req, r.path) for r in project.load(self.root).results],
                         [("REQ-0001", "evals/req-results.json")])

    def test_not_in_a_nested_repository_or_worktree(self):
        passed = results({"req": "REQ-0001", "result": "passed"})
        report = ('<testsuite><testcase classname="x" name="US-0009 AC-1: y"/></testsuite>')
        self.write({"req-results.json": passed,
                    "acceptance/environment/work/projekt/.git/HEAD": "ref: refs/heads/main\n",
                    "acceptance/environment/work/projekt/build/gate/req-results.json": passed,
                    "acceptance/environment/work/projekt/target/TEST-x.xml": report,
                    ".worktree/story/.git": "gitdir: ../../.git/worktrees/story\n",
                    ".worktree/story/acceptance/runs/req-results.json": passed})
        loaded = project.load(self.root)
        self.assertEqual([r.path for r in loaded.results], ["req-results.json"])

    def test_several_files(self):
        self.write({"cli/req-results.json": results({"req": "REQ-0001", "result": "passed"}),
                    "a/b/req-results.json": results({"req": "REQ-0001", "result": "failed"})})
        self.assertEqual(sorted(r.result for r in project.load(self.root).results), ["failed", "passed"])


@req("REQ-0074")
class CriterionSpellings(ProjectTest):
    def test_separators(self):
        story = with_acceptance(STORY, "- AC-1: Shows up (REQ-0001).", "- AC-2: Is sorted (REQ-0001).")
        cases = "".join(f'<testcase classname="e2e" name="{name}: sorted"/>'
                        for name in ("US-0001 AC-2", "US-0001: AC-2", "US-0001/AC-2"))
        files = {STORY_PATH: story, "e2e/report.xml": f"<testsuite>{cases}</testsuite>"}
        self.assertEqual(self.codes(files), [])
        self.assertEqual([(a.story, a.criterion) for a in project.load(self.root).acceptance],
                         [("US-0001", "AC-2")] * 3)


@req("REQ-0075")
class ResultsOfSupersededStory(ProjectTest):
    OLD = ("---\nid: US-0002\ntitle: Old story\nepic: E-CORE\nrequirements: []\n"
           "status: superseded\nsuperseded_by: [US-0001]\n---\n\nAs a user I wanted something.\n")

    def test_failed_acceptance_result(self):
        files = {"docs/01-goals/stories/US-0002.md": self.OLD,
                 "req-results.json": results({"story": "US-0002", "result": "failed"})}
        self.assertEqual(self.codes(files), [])

    def test_report_names_superseded_story(self):
        files = {"docs/01-goals/stories/US-0002.md": self.OLD,
                 "e2e/report.xml": '<testsuite><testcase classname="e2e" name="US-0002: old flow"/></testsuite>'}
        self.assertEqual(self.codes(files), [])


if __name__ == "__main__":
    unittest.main()
