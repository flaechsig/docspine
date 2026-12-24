"""How a result came about, manual or automated, and the protocol behind the acceptance cell
(US-0051, US-0044, acceptance ADR-0022)."""

from __future__ import annotations

import json

from support import PROFILE, STORY, ProjectTest, criterion, replace

from docspine import project

STORY_PATH = "docs/01-goals/stories/US-0001.md"
PROTOCOL = "acceptance/protocols/2026-10-12-retest-3.docx"
OLDER = "acceptance/protocols/2026-10-11-acceptance.docx"
RUNS = "acceptance/runs/req-results.json"


def story(language: str = "en") -> str:
    heading, columns = (("## Akzeptanzkriterien", "| Kriterium | Text | Verfeinert durch |") if language == "de"
                        else ("## Acceptance criteria", "| Criterion | Text | Refined by |"))
    return (replace(STORY, "requirements: [REQ-0001]", "requirements: []")
            + f"\n{heading}\n\n{columns}\n| --- | --- | --- |\n| AC-1 | Shows up. | — |\n")


def entry(result: str = "passed", execution: str = None, level: str = "acceptance", test: str = "e2e/shows-up",
          criterion_: str = "AC-1") -> dict:
    out = {"story": "US-0001", "criterion": criterion_, "result": result, "test": test}
    if level:
        out["level"] = level
    if execution:
        out["execution"] = execution
    return out


def results(*entries: dict) -> str:
    return json.dumps({"results": list(entries)})


def report(execution: str = None, at: str = "case") -> str:
    """A JUnit report with one passing test of US-0001 AC-1, with an execution property."""
    prop = f'<properties><property name="execution" value="{execution}"/></properties>' if execution else ""
    case = f'<testcase classname="app.ui.OrderWindowTest" name="US-0001 AC-1: shows">{prop if at == "case" else ""}</testcase>'
    return f'<testsuite name="s">{prop if at == "suite" else ""}{case}</testsuite>'


class ExecutionTest(ProjectTest):
    def write_project(self, *entries: dict, language: str = "en", files: dict = None) -> None:
        profile = PROFILE if language == "en" else PROFILE.replace("language: en", "language: de")
        content = {".spine/PROFILE.md": profile, STORY_PATH: story(language), RUNS: results(*entries)}
        content.update(files or {})
        self.files = content
        self.write(content)

    def checked(self) -> list:
        """The findings of render and check on the project last written."""
        return self.findings(self.files)

    def cell(self, *entries: dict, language: str = "en", files: dict = None) -> str:
        """The acceptance cell of AC-1 after render; the check must stay free of errors."""
        self.write_project(*entries, language=language, files=files)
        self.assertEqual(self.checked(), [])
        row = next(line for line in (self.root / STORY_PATH).read_text(encoding="utf-8").splitlines()
                   if line.startswith("| AC-1 "))
        return row.rstrip(" |").rsplit(" | ", 1)[1]

    def executions(self, *entries: dict, files: dict = None) -> list:
        self.write_project(*entries, files=files)
        return [r.execution for r in project.load(self.root).acceptance]


@criterion("US-0051", "AC-1")
class ExecutionField(ExecutionTest):
    def test_manual_in_result_file(self):
        self.assertEqual(self.executions(entry(execution="manual")), ["manual"])

    def test_automated_without_field(self):
        self.assertEqual(self.executions(entry(), entry(execution="automated")), ["automated", "automated"])

    def test_requirement_result_carries_it(self):
        self.write({"req-results.json": results({"req": "REQ-0001", "result": "passed", "execution": "manual",
                                                 "level": "acceptance"})})
        self.assertEqual([r.execution for r in project.load(self.root).results], ["manual"])

    def test_junit_property_of_test_case(self):
        self.assertEqual(self.executions(files={RUNS: None, "target/TEST-s.xml": report("manual")}),
                         ["manual"])

    def test_junit_property_of_test_suite(self):
        self.assertEqual(self.executions(files={RUNS: None, "target/TEST-s.xml": report("manual", at="suite")}),
                         ["manual"])

    def test_junit_without_property(self):
        self.assertEqual(self.executions(files={RUNS: None, "target/TEST-s.xml": report()}), ["automated"])

    def test_unknown_value_is_reported(self):
        self.write_project(entry(execution="by-hand"))
        findings = self.checked()
        self.assertEqual([f.code for f in findings], [10])
        self.assertIn("execution 'by-hand'", findings[0].message)


@criterion("US-0051", "AC-2")
class ManualOnlyInAcceptance(ExecutionTest):
    def codes_for(self, *entries: dict, files: dict = None) -> list:
        self.write_project(*entries, files=files)
        return [f.code for f in self.checked()]

    def test_manual_at_system_level(self):
        self.write_project(entry(execution="manual", level="system"))
        findings = self.checked()
        self.assertEqual([f.code for f in findings], [36])
        self.assertIn("manual-below-acceptance (error 36)", str(findings[0]))
        self.assertIn("level system", findings[0].message)

    def test_manual_without_level_in_the_gate(self):
        self.assertEqual(self.codes_for(files={RUNS: None, "req-results.json": results(
            entry(execution="manual", level=None))}), [36])

    def test_manual_requirement_result_in_the_gate(self):
        self.assertEqual(self.codes_for(files={"req-results.json": results(
            {"req": "REQ-0001", "result": "passed", "execution": "manual", "level": "component"})}), [9, 36])

    def test_manual_junit_result(self):
        self.assertEqual(self.codes_for(files={RUNS: None, "target/TEST-s.xml": report("manual")}), [36])

    def test_manual_at_acceptance_is_fine(self):
        self.assertEqual(self.codes_for(entry(execution="manual")), [])

    def test_manual_below_acceptance_runs_is_acceptance(self):
        # without a level, a result below acceptance/runs/ is at level acceptance (REQ-0138)
        self.assertEqual(self.codes_for(entry(execution="manual", level=None)), [])

    def test_automated_at_system_is_fine(self):
        self.assertEqual(self.codes_for(entry(level="system")), [])


@criterion("US-0051", "AC-3", "AC-4")
class ExecutionInTheCell(ExecutionTest):
    def test_manual(self):
        self.assertEqual(self.cell(entry(execution="manual")), "✅ proven · manual")

    def test_automated(self):
        self.assertEqual(self.cell(entry()), "✅ proven · automated")

    def test_both(self):
        self.assertEqual(self.cell(entry(execution="manual"), entry(test="run: e2e/shows-up")),
                         "✅ proven · manual + automated")

    def test_red_names_the_red_kind(self):
        self.assertEqual(self.cell(entry(execution="manual"), entry("failed")), "❌ failed · automated")
        self.assertEqual(self.cell(entry("failed", execution="manual"), entry()), "❌ failed · manual")
        self.assertEqual(self.cell(entry("failed", execution="manual"), entry("failed")),
                         "❌ failed · manual + automated")

    def test_without_test(self):
        self.assertEqual(self.cell(entry(criterion_="AC-1", result="skipped")), "— gate suffices")   # a criterion of kind gate asks no verdict (ADR-0056)

    def test_in_german(self):
        self.assertEqual(self.cell(entry(execution="manual"), language="de"), "✅ belegt · manuell")
        self.assertEqual(self.cell(entry(), language="de"), "✅ belegt · automatisiert")
        self.assertEqual(self.cell(entry(execution="manual"), entry(), language="de"),
                         "✅ belegt · manuell + automatisiert")
        self.assertEqual(self.cell(entry(execution="manual"), entry("failed"), language="de"),
                         "❌ rot · automatisiert")

    def test_gate_cell_unchanged(self):
        self.write_project(entry(execution="manual"), files={"req-results.json": results(entry(level="system"))})
        self.checked()
        self.assertIn("| AC-1 | Shows up. | — | ✅ proven | ✅ proven · manual |",
                      (self.root / STORY_PATH).read_text(encoding="utf-8"))


LINK = f"[{PROTOCOL}](../../../{PROTOCOL})"


@criterion("US-0044", "AC-1", "AC-2")
class ProtocolLink(ExecutionTest):
    def test_links_the_protocol(self):
        self.assertEqual(self.cell(entry(execution="manual", test=PROTOCOL), files={PROTOCOL: "protocol"}),
                         f"✅ proven · manual · {LINK}")

    def test_link_is_relative_to_the_story(self):
        cell = self.cell(entry(execution="manual", test=PROTOCOL), files={PROTOCOL: "protocol"})
        target = cell.rsplit("](", 1)[1].rstrip(")")
        self.assertEqual(target, f"../../../{PROTOCOL}")
        self.assertTrue((self.root / STORY_PATH).parent.joinpath(target).resolve().is_file())

    def test_space_in_the_path(self):
        path = "acceptance/protocols/2026-10-12 retest.docx"
        cell = self.cell(entry(execution="manual", test=path), files={path: "protocol"})
        self.assertTrue(cell.endswith(f"[{path}](../../../acceptance/protocols/2026-10-12%20retest.docx)"), cell)


@criterion("US-0044", "AC-6")
class EnvironmentBeforePath(ExecutionTest):
    def test_only_the_path_is_linked(self):
        self.assertEqual(self.cell(entry(execution="manual", test=f"Laptop Hans: {PROTOCOL}"),
                                   files={PROTOCOL: "protocol"}),
                         f"✅ proven · manual · Laptop Hans: {LINK}")


@criterion("US-0044", "AC-3")
class DecidingProtocol(ExecutionTest):
    FILES = {PROTOCOL: "new", OLDER: "old", "acceptance/runs/2026-10-12-run.md": "run",
             "acceptance/runs/2026-10-13-run.md": "later run"}

    def linked(self, *entries: dict) -> str:
        return self.cell(*entries, files=self.FILES).rsplit("](", 1)[0].rsplit("[", 1)[1]

    def test_red_one_wins(self):
        self.assertEqual(self.linked(entry(execution="manual", test=f"pc: {PROTOCOL}"),
                                     entry("failed", test="ci: acceptance/runs/2026-10-12-run.md")),
                         "acceptance/runs/2026-10-12-run.md")

    def test_newest_manual_verdict_before_automated_run(self):
        self.assertEqual(self.linked(entry(test="ci: acceptance/runs/2026-10-13-run.md"),
                                     entry(execution="manual", test=f"pc: {PROTOCOL}"),
                                     entry(execution="manual", test=f"laptop: {OLDER}")),
                         PROTOCOL)

    def test_newest_by_date_in_the_file_name(self):
        self.assertEqual(self.linked(entry(test="a: acceptance/runs/2026-10-13-run.md"),
                                     entry(test="b: acceptance/runs/2026-10-12-run.md")),
                         "acceptance/runs/2026-10-13-run.md")

    def test_same_date_later_in_the_file(self):
        same = "acceptance/protocols/2026-10-12-retest-2.docx"
        self.write({same: "earlier"})
        self.assertEqual(self.linked(entry(execution="manual", test=f"a: {PROTOCOL}"),
                                     entry(execution="manual", test=f"b: {same}")),
                         same)

    def test_deciding_result_without_file_has_no_link(self):
        cell = self.cell(entry(execution="manual", test=f"pc: {PROTOCOL}"),
                         entry("failed", test="ci: e2e/shows-up"), files=self.FILES)
        self.assertEqual(cell, "❌ failed · automated")


@criterion("US-0044", "AC-4")
class NoFileNoLink(ExecutionTest):
    def test_missing_file(self):
        self.assertEqual(self.cell(entry(execution="manual", test=f"pc: {PROTOCOL}")), "✅ proven · manual")

    def test_test_name_instead_of_a_path(self):
        self.assertEqual(self.cell(entry(test="ci: tests.e2e.OrderTest.shows_up")), "✅ proven · automated")

    def test_path_outside_the_project(self):
        self.assertEqual(self.cell(entry(execution="manual", test="pc: /etc/hostname")), "✅ proven · manual")

    def test_folder_is_no_protocol(self):
        self.assertEqual(self.cell(entry(execution="manual", test="pc: acceptance/protocols"),
                                   files={PROTOCOL: "protocol"}), "✅ proven · manual")
