"""An acceptance criterion is proven at system level, its own test or one at a requirement that
refines it; the levels come from the profile, for JUnit reports and req-results.json alike
(ADR-0043, US-0043, US-0054)."""

from __future__ import annotations

import json

from support import PROFILE, REQUIREMENT, STORY, ProjectTest, criterion, replace, req

from docspine import check, project, render

REQ_PATH = "docs/01-goals/requirements/REQ-0001.md"
STORY_PATH = "docs/01-goals/stories/US-0001.md"
IMPLEMENTED = replace(REQUIREMENT, "status: planned", "status: implemented")
LEVELS = 'test_levels:\n  component: ["*.domain.*"]\n  system: ["*.ui.*WindowTest", "*.domain.*"]\n'
# the field test of a result in req-results.json names the test method too
RESULT_LEVELS = 'test_levels:\n  component: ["*.domain.*"]\n  system: ["*.ui.*WindowTest.*", "*.domain.*"]\n'


def profile(extra: str) -> str:
    return PROFILE.replace("sources:", extra + "sources:", 1)


def story(status: str, *criteria: str) -> str:
    return (replace(STORY, "status: open", f"status: {status}")
            + "\n## Acceptance criteria\n\n| Criterion | Text | Refined by |\n| --- | --- | --- |\n"
            + "\n".join(criteria) + "\n")


def report(*cases: tuple) -> str:
    """A JUnit report with (classname, name) test cases, all passed."""
    return ("<testsuite name=\"s\">"
            + "".join(f'<testcase classname="{c}" name="{n}"/>' for c, n in cases) + "</testsuite>")


@req("REQ-0160")
class LevelFromProfile(ProjectTest):
    def levels(self, *cases: tuple, extra: str = LEVELS) -> list:
        self.write({".spine/PROFILE.md": profile(extra), "target/reports/TEST-s.xml": report(*cases)})
        loaded = project.load(self.root)
        return [r.level for r in loaded.results] + [r.level for r in loaded.acceptance]

    def test_first_matching_pattern(self):
        self.assertEqual(self.levels(("app.ui.OrderWindowTest", "REQ-0001: shows"),
                                     ("app.domain.OrderTest", "REQ-0001: sums")), ["system", "component"])

    def test_criterion_result_gets_the_level(self):
        self.assertEqual(self.levels(("app.ui.OrderWindowTest", "US-0001 AC-1: shows")), ["system"])

    def test_no_pattern_matches(self):
        self.assertEqual(self.levels(("app.store.OrderStoreTest", "REQ-0001: keeps")), [None])

    def test_without_test_levels(self):
        self.assertEqual(self.levels(("app.ui.OrderWindowTest", "REQ-0001: shows"), extra=""), [None])



class LevelInResultFile(ProjectTest):
    """Results in a req-results.json, with test_levels from RESULT_LEVELS in the profile."""

    def levels(self, *entries: dict, path: str = "req-results.json", extra: str = RESULT_LEVELS) -> list:
        self.write({".spine/PROFILE.md": profile(extra), path: json.dumps({"results": list(entries)})})
        loaded = project.load(self.root)
        return [r.level for r in loaded.results] + [r.level for r in loaded.acceptance]

    @staticmethod
    def result(test: str, level: str = None, **fields) -> dict:
        entry = dict(fields or {"req": "REQ-0001"}, result="passed", test=test)
        return dict(entry, level=level) if level else entry


@req("REQ-0160")
@criterion("US-0054", "AC-1")
class LevelFromProfileForResultFile(LevelInResultFile):
    def test_first_matching_pattern(self):
        self.assertEqual(self.levels(self.result("app.ui.OrderWindowTest.test_shows"),
                                     self.result("app.domain.OrderTest.test_sums")), ["system", "component"])

    def test_criterion_result_gets_the_level(self):
        self.assertEqual(self.levels(self.result("app.ui.OrderWindowTest.test_shows",
                                                 story="US-0001", criterion="AC-1")), ["system"])

    def test_in_a_module(self):
        self.assertEqual(self.levels(self.result("app.ui.OrderWindowTest.test_shows"),
                                     path="cli/req-results.json"), ["system"])

    def test_no_pattern_matches(self):
        self.assertEqual(self.levels(self.result("app.store.OrderStoreTest.test_keeps")), [None])

    def test_without_test_levels(self):
        self.assertEqual(self.levels(self.result("app.ui.OrderWindowTest.test_shows"), extra=""), [None])

    def test_without_field_test(self):
        self.assertEqual(self.levels({"req": "REQ-0001", "result": "passed"}), [None])

    def test_criterion_proven_at_system_level(self):
        own = self.result("app.ui.OrderWindowTest.test_shows", story="US-0001", criterion="AC-1")
        self.write({".spine/PROFILE.md": profile(RESULT_LEVELS),
                    STORY_PATH: story("in-progress", "| AC-1 | Shows up. | — |"),
                    "req-results.json": json.dumps({"results": [own]})})
        loaded = project.load(self.root)
        self.assertEqual(check.criteria_status(loaded, loaded.by_id("story")["US-0001"])["AC-1"]["gate"], "proven")


@req("REQ-0160")
@criterion("US-0054", "AC-2")
class OwnLevelWins(LevelInResultFile):
    def test_own_level_although_a_pattern_matches(self):
        self.assertEqual(self.levels(self.result("app.ui.OrderWindowTest.test_shows", "integration")),
                         ["integration"])

    def test_own_level_of_a_criterion_result(self):
        self.assertEqual(self.levels(self.result("app.ui.OrderWindowTest.test_shows", "component",
                                                 story="US-0001", criterion="AC-1")), ["component"])

    def test_own_level_where_no_pattern_matches(self):
        self.assertEqual(self.levels(self.result("app.store.OrderStoreTest.test_keeps", "system")), ["system"])


@req("REQ-0160")
@criterion("US-0054", "AC-3")
class NotBelowAcceptanceRuns(LevelInResultFile):
    RUNS = "acceptance/runs/req-results.json"

    def test_without_level_stays_acceptance(self):
        self.assertEqual(self.levels(self.result("app.ui.OrderWindowTest.test_shows", story="US-0001",
                                                 criterion="AC-1"), path=self.RUNS), ["acceptance"])

    def test_pattern_on_everything_does_not_apply(self):
        self.assertEqual(self.levels(self.result("e2e/shows-up", story="US-0001", criterion="AC-1"),
                                     path=self.RUNS, extra='test_levels:\n  system: ["*"]\n'), ["acceptance"])

    def test_own_level_still_wins(self):
        self.assertEqual(self.levels(self.result("e2e/shows-up", "system", story="US-0001", criterion="AC-1"),
                                     path=self.RUNS), ["system"])


@req("REQ-0155")
class CriterionAtSystemLevel(ProjectTest):
    def gate(self, row: str, *entries: dict, extra: str = "") -> str:
        self.write({".spine/PROFILE.md": profile(extra), STORY_PATH: story("in-progress", row),
                    REQ_PATH: IMPLEMENTED, "req-results.json": json.dumps({"results": list(entries)})})
        loaded = project.load(self.root)
        return check.criteria_status(loaded, loaded.by_id("story")["US-0001"])["AC-1"]["gate"]

    @staticmethod
    def own(level=None) -> dict:
        entry = {"story": "US-0001", "criterion": "AC-1", "result": "passed"}
        return dict(entry, level=level) if level else entry

    @staticmethod
    def refining(level=None) -> dict:
        entry = {"req": "REQ-0001", "result": "passed"}
        return dict(entry, level=level) if level else entry

    def test_own_system_test(self):
        self.assertEqual(self.gate("| AC-1 | Shows up. | — |", self.own("system")), "proven")

    def test_own_component_test_only(self):
        self.assertEqual(self.gate("| AC-1 | Shows up. | — |", self.own("component")), "low")

    def test_system_test_at_the_refining_requirement(self):
        self.assertEqual(self.gate("| AC-1 | Shows up. | REQ-0001 |", self.refining("system")), "proven")

    def test_refining_requirement_below_system(self):
        self.assertEqual(self.gate("| AC-1 | Shows up. | REQ-0001 |", self.refining("integration")), "low")

    def test_result_without_level(self):
        self.assertEqual(self.gate("| AC-1 | Shows up. | REQ-0001 |", self.refining(), self.own()), "low")

    def test_lower_criterion_level(self):
        self.assertEqual(self.gate("| AC-1 | Shows up. | REQ-0001 |", self.refining("integration"),
                                   extra="criterion_level: integration\n"), "proven")

    def test_higher_level_counts_too(self):
        self.assertEqual(self.gate("| AC-1 | Shows up. | — |", self.own("system"),
                                   extra="criterion_level: integration\n"), "proven")

    def test_proof_by_hand_with_test_results(self):
        by_hand = replace(IMPLEMENTED, "source:", "evidence: [src/x.py]\nverification: read by the owner\nsource:")
        other = {"req": "REQ-0002", "result": "passed", "level": "system"}
        self.write({STORY_PATH: story("in-progress", "| AC-1 | Shows up. | REQ-0001 |"), REQ_PATH: by_hand,
                    "src/x.py": "x = 1\n", "req-results.json": json.dumps({"results": [other]})})
        loaded = project.load(self.root)
        self.assertEqual(check.criteria_status(loaded, loaded.by_id("story")["US-0001"])["AC-1"]["gate"], "low")

    def test_proof_by_hand_without_any_test_results(self):
        by_hand = replace(IMPLEMENTED, "source:", "evidence: [src/x.py]\nverification: read by the owner\nsource:")
        self.write({STORY_PATH: story("in-progress", "| AC-1 | Shows up. | REQ-0001 |"), REQ_PATH: by_hand,
                    "src/x.py": "x = 1\n"})
        loaded = project.load(self.root)
        self.assertEqual(check.criteria_status(loaded, loaded.by_id("story")["US-0001"])["AC-1"]["gate"], "proven")

    def test_acceptance_does_not_count(self):
        self.assertEqual(self.gate("| AC-1 | Shows up. | — |", self.own("component"), self.own("acceptance")),
                         "low")


@req("REQ-0156")
class MissingLevelShown(ProjectTest):
    FILES = {STORY_PATH: story("verified", "| AC-1 | Shows up. | REQ-0001 |"), REQ_PATH: IMPLEMENTED,
             "req-results.json": json.dumps({"results": [{"req": "REQ-0001", "result": "passed",
                                                          "level": "component"}]})}

    def rendered(self, extra: str = "", language: str = "en") -> str:
        text = profile(extra).replace("language: en", f"language: {language}")
        self.write(dict(self.FILES, **{".spine/PROFILE.md": text}))
        render.run(project.load(self.root))
        return (self.root / STORY_PATH).read_text(encoding="utf-8")

    def test_cell_names_the_missing_level(self):
        self.assertIn("| AC-1 | Shows up. | REQ-0001 | ⚠️ no system test |", self.rendered())

    def test_in_the_project_language(self):
        self.assertIn("⚠️ ohne Systemtest", self.rendered(language="de"))

    def test_lower_criterion_level(self):
        self.assertIn("| AC-1 | Shows up. | REQ-0001 | ✅ proven |", self.rendered("criterion_level: component\n"))

    def test_reason_in_the_finding(self):
        findings = [f for f in self.findings(dict(self.FILES)) if f.code == 34]
        self.assertEqual(len(findings), 1)
        self.assertIn("no passing test at level system", findings[0].message)


class LowFinding(ProjectTest):
    def message(self, results: list, criterion_row: str = "| AC-1 | Shows up. | REQ-0001 |") -> str:
        files = {STORY_PATH: story("verified", criterion_row), REQ_PATH: IMPLEMENTED,
                 "req-results.json": json.dumps({"results": results})}
        findings = [f for f in self.findings(files) if f.code == 34]
        self.assertEqual(len(findings), 1)
        return findings[0].message


@criterion("US-0060", "AC-1")
class LevelsInTheFinding(LowFinding):
    """The finding names the required level and the highest one at which a test passed."""
    def test_highest_passing_level(self):
        message = self.message([{"req": "REQ-0001", "result": "passed", "level": "component"},
                                {"req": "REQ-0001", "result": "passed", "level": "integration"}])
        self.assertIn("no passing test at level system", message)
        self.assertIn("its highest passing test is at level integration", message)

    def test_own_test_of_the_criterion(self):
        message = self.message([{"story": "US-0001", "criterion": "AC-1", "result": "passed", "level": "component"},
                                {"req": "REQ-0002", "result": "passed", "level": "system"}],
                               "| AC-1 | Shows up. | — |")
        self.assertIn("its highest passing test is at level component", message)

    def test_tests_without_level(self):
        message = self.message([{"req": "REQ-0001", "result": "passed"}, {"req": "REQ-0002", "result": "passed",
                                                                          "level": "system"}])
        self.assertIn("its passing tests have no level", message)


@criterion("US-0060", "AC-2")
class FieldsInTheFinding(LowFinding):
    def test_profile_fields_named(self):
        message = self.message([{"req": "REQ-0001", "result": "passed", "level": "component"}])
        self.assertIn("'test_levels' in the profile", message)
        self.assertIn("'criterion_level'", message)


@criterion("US-0060", "AC-4")
class NoteUnderTheTable(ProjectTest):
    """A criterion proven too low gets a sentence under the table; it is a view, not compared."""
    FILES = MissingLevelShown.FILES

    def rendered(self, results=None, language: str = "de") -> str:
        files = dict(self.FILES, **{".spine/PROFILE.md": profile("").replace("language: en", f"language: {language}")})
        if results is not None:
            files["req-results.json"] = json.dumps({"results": results})
        self.write(files)
        render.run(project.load(self.root))
        return (self.root / STORY_PATH).read_text(encoding="utf-8")

    def test_sentence_under_the_table(self):
        text = self.rendered()
        self.assertIn("| AC-1 | Shows up. | REQ-0001 | ⚠️ ohne Systemtest |\n\n_⚠️ ohne Systemtest: Ein bestandener "
                      "Test belegt das Kriterium, aber nicht auf der verlangten Stufe.", text)
        self.assertIn("`test_levels`", text)
        self.assertIn("`criterion_level`", text)

    def test_in_english(self):
        self.assertIn("_⚠️ no system test: a passing test proves the criterion", self.rendered(language="en"))

    def test_gone_once_proven_and_written_once(self):
        self.rendered()
        render.run(project.load(self.root))
        self.assertEqual((self.root / STORY_PATH).read_text(encoding="utf-8").count("_⚠️ ohne Systemtest:"), 1)
        text = self.rendered([{"req": "REQ-0001", "result": "passed", "level": "system"}])
        self.assertNotIn("_⚠️", text)

    def test_not_compared_by_the_check(self):
        self.rendered()
        self.assertEqual([f for f in check.run(project.load(self.root)) if "generated" in f.message or f.code == 5], [])
        # the sentence left over from an earlier run is not reported either
        self.write({"req-results.json": json.dumps({"results": [{"req": "REQ-0001", "result": "passed",
                                                                 "level": "system"}]})}, base=False)
        self.assertNotIn(self.root / STORY_PATH, render.stale(project.load(self.root)))


@req("REQ-0157")
class LevelsInProfileChecked(ProjectTest):
    def test_unknown_level_in_test_levels(self):
        self.assertEqual(self.codes({".spine/PROFILE.md": profile('test_levels:\n  e2e: ["*Test"]\n')}), [1])

    def test_acceptance_is_no_criterion_level(self):
        self.assertEqual(self.codes({".spine/PROFILE.md": profile("criterion_level: acceptance\n")}), [1])

    def test_test_levels_must_be_a_map(self):
        self.assertEqual(self.codes({".spine/PROFILE.md": profile('test_levels: ["*Test"]\n')}), [1])

    def test_valid_levels(self):
        self.assertEqual(self.codes({".spine/PROFILE.md": profile(LEVELS + "criterion_level: integration\n")}), [])
