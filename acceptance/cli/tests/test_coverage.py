from __future__ import annotations

from support import STORY, TESTS, ProjectTest, criterion, req

from accspine import coverage


def kinds(findings):
    return sorted((f.kind, f.where) for f in findings)


@req("REQ-0001")
class MissingCoverage(ProjectTest):
    def test_criterion_without_test_case(self):
        self.write({"acceptance/tests/US-0017.robot": TESTS.replace("US-0017 AC-2: Render kennt sie nicht\n", "")})
        self.assertIn(("missing", "US-0017 AC-2"), kinds(coverage.run(self.root)))

    def test_every_criterion_covered(self):
        self.write()
        self.assertNotIn("missing", [f.kind for f in coverage.run(self.root)])

    def test_needs_no_results(self):
        # no out/ folder, no JUnit XML: coverage comes from the test code alone
        self.write()
        self.assertFalse((self.root / "out").exists())
        self.assertEqual([f for f in coverage.run(self.root) if f.is_error], [])

    def test_criteria_in_english_section(self):
        story = STORY.replace("## Akzeptanzkriterien", "## Acceptance criteria")
        self.write({"docs/01-goals/stories/US-0017.md": story, "acceptance/tests/US-0017.robot": "\n"})
        self.assertIn(("missing", "US-0017 AC-1"), kinds(coverage.run(self.root)))


@req("REQ-0002")
class UnknownReference(ProjectTest):
    def test_unknown_criterion(self):
        tests = TESTS + "\nUS-0017 AC-9: Gibt es nicht\n    No Operation\n"
        self.write({"acceptance/tests/US-0017.robot": tests})
        found = [f for f in coverage.run(self.root) if f.kind == "unknown"]
        self.assertEqual(len(found), 1)
        self.assertIn("US-0017 AC-9", found[0].message)
        self.assertIn("acceptance criterion does not exist", found[0].message)

    def test_unknown_story(self):
        tests = TESTS + "\nUS-0099 AC-1: Gibt es nicht\n    No Operation\n"
        self.write({"acceptance/tests/US-0017.robot": tests})
        found = [f for f in coverage.run(self.root) if f.kind == "unknown"]
        self.assertIn("story does not exist", found[0].message)


@req("REQ-0003")
class OpenQuestion(ProjectTest):
    def test_unclear_not_missing(self):
        self.write()
        findings = kinds(coverage.run(self.root))
        self.assertIn(("unclear", "US-0017 AC-3"), findings)
        self.assertNotIn(("missing", "US-0017 AC-3"), findings)

    def test_unclear_is_no_error(self):
        self.write()
        self.assertFalse([f for f in coverage.run(self.root) if f.kind == "unclear"][0].is_error)


@req("REQ-0018")
class LayerViolation(ProjectTest):
    def check(self, line: str):
        tests = TESTS.replace("    Render kennt die Vorlage nicht\n", "    Render kennt die Vorlage nicht\n" + line + "\n")
        self.write({"acceptance/tests/US-0017.robot": tests})
        return [f for f in coverage.run(self.root) if f.kind == "layer"]

    def test_url(self):
        found = self.check("    GET    http://127.0.0.1:18081/api/render/x")
        self.assertEqual(len(found), 1)
        self.assertIn("a URL", found[0].message)

    def test_selector(self):
        self.assertIn("a selector", self.check("    Click    css=button.save")[0].message)

    def test_driver_library(self):
        tests = TESTS.replace("Resource          ../keywords/freigabe.resource",
                              "Library           Browser")
        self.write({"acceptance/tests/US-0017.robot": tests})
        found = [f for f in coverage.run(self.root) if f.kind == "layer"]
        self.assertIn("the test driver Browser", found[0].message)

    def test_business_keywords_are_fine(self):
        self.assertEqual(self.check("    Der Reviewer gibt die Vorlage frei"), [])

    def test_adapter_may_contain_technique(self):
        self.write({"acceptance/adapter/ui.resource": "*** Keywords ***\nX\n    Click    css=button\n"})
        self.assertEqual([f for f in coverage.run(self.root) if f.kind == "layer"], [])


KEYWORDS = """\
*** Settings ***
Resource          ../adapter/workbench.resource

*** Keywords ***
Der Reviewer gibt die Vorlage frei
    [Arguments]    ${vorlage}
    Freigabe wird erteilt    ${vorlage}
"""


@req("REQ-0036")
class LayerViolationInKeywords(ProjectTest):
    def check(self, line: str):
        self.write({"acceptance/keywords/freigabe.resource": KEYWORDS + line + "\n"})
        return [f for f in coverage.run(self.root) if f.kind == "layer"]

    def test_url(self):
        found = self.check("    Öffne    http://127.0.0.1:18080/workbench")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].where, "acceptance/keywords/freigabe.resource:8")
        self.assertIn("keyword contains a URL", found[0].message)

    def test_path_of_test_data(self):
        self.assertIn("a path", self.check("    Lade hoch    ${CURDIR}/../testdaten/vorlage.docx")[0].message)

    def test_path_of_interface(self):
        self.assertIn("a path", self.check("    Rufe auf    /api/templates/${id}")[0].message)

    def test_file_in_variable(self):
        self.write({"acceptance/keywords/freigabe.resource":
                    KEYWORDS + "\n*** Variables ***\n${VORLAGE}    testdaten/vorlage.docx\n"})
        found = [f for f in coverage.run(self.root) if f.kind == "layer"]
        self.assertIn("a path", found[0].message)

    def test_selector(self):
        self.assertIn("a selector", self.check("    Freigabe wird erteilt    css=button.save")[0].message)

    def test_driver_call(self):
        self.assertIn("a call of the test driver (Click)", self.check("    Click    ${knopf}")[0].message)

    def test_driver_call_with_assignment(self):
        found = self.check("    ${antwort}=    GET On Session    studio    ${pfad}")
        self.assertIn("a call of the test driver (GET On Session)", found[0].message)

    def test_driver_library(self):
        self.write({"acceptance/keywords/freigabe.resource": KEYWORDS.replace(
            "Resource          ../adapter/workbench.resource", "Library           RequestsLibrary")})
        found = [f for f in coverage.run(self.root) if f.kind == "layer"]
        self.assertIn("the test driver RequestsLibrary", found[0].message)

    def test_status_code(self):
        self.assertIn("a status code", self.check("    Freigabe wird abgelehnt    expected_status=503")[0].message)

    def test_status_code_compared(self):
        self.assertIn("a status code",
                      self.check("    Should Be Equal As Integers    ${antwort.status_code}    409")[0].message)

    def test_field_of_response(self):
        self.assertIn("a field of a response",
                      self.check("    Should Be Equal    ${antwort.json()}[status]    SUBMITTED")[0].message)

    def test_field_from_dictionary(self):
        self.assertIn("a field of a response",
                      self.check("    ${s}=    Get From Dictionary    ${vorlage}    status")[0].message)

    def test_business_keywords_are_fine(self):
        self.assertEqual(self.check("    Die Workbench zeigt die Vorlage im Status    SUBMITTED"), [])

    def test_numbers_and_settings_are_fine(self):
        self.assertEqual(self.check("    Der Betrag ist    200\n    [Documentation]    Siehe /api/templates"), [])

    def test_adapter_may_contain_all_of_it(self):
        self.write({"acceptance/adapter/ui.resource":
                    "*** Keywords ***\nX\n    ${r}=    GET On Session    s    /api/x    expected_status=200\n"
                    "    Should Be Equal    ${r.json()}[status]    OK\n"})
        self.assertEqual([f for f in coverage.run(self.root) if f.kind == "layer"], [])


@criterion("US-0019", "AC-1")
class OnlyKindTestNeedsATestCase(ProjectTest):
    def test_gate_and_person_need_none(self):
        story = STORY.replace("accepted_by_test: [AC-1, AC-2]", "accepted_by_test: [AC-1]\naccepted_by_person: [AC-2]")
        self.write({"docs/01-goals/stories/US-0017.md": story, "acceptance/tests/US-0017.robot": "\n"})
        missing = sorted(f.where for f in coverage.run(self.root) if f.kind == "missing")
        self.assertEqual(missing, ["US-0017 AC-1"])

    def test_without_kinds_none_is_missing(self):
        story = STORY.replace("accepted_by_test: [AC-1, AC-2]\n", "")
        self.write({"docs/01-goals/stories/US-0017.md": story, "acceptance/tests/US-0017.robot": "\n"})
        self.assertEqual([f for f in coverage.run(self.root) if f.kind == "missing"], [])

