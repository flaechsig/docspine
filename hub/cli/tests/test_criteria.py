"""The acceptance criterion as the unit: release of a story, test levels, proof of a criterion in
the gate and in acceptance, and the overview in the story (ADR-0041, US-0040)."""

from __future__ import annotations

import json

from support import REQUIREMENT, STORY, ProjectTest, replace, req

from docspine import check, project, render

REQ_PATH = "docs/01-goals/requirements/REQ-0001.md"
STORY_PATH = "docs/01-goals/stories/US-0001.md"
IMPLEMENTED = replace(REQUIREMENT, "status: planned", "status: implemented")


def story(status: str, *criteria: str) -> str:
    return (replace(STORY, "status: open", f"status: {status}")
            + "\n## Acceptance criteria\n\n" + "\n".join(criteria) + "\n")


def results(*entries: dict, req_passed: bool = True) -> str:
    base = [{"req": "REQ-0001", "result": "passed", "level": "system"}] if req_passed else []
    return json.dumps({"results": base + list(entries)})


def ac(criterion: str, result: str = "passed", **extra) -> dict:
    return {"story": "US-0001", "criterion": criterion, "result": result, "level": "system", **extra}


@req("REQ-0135")
class StoryPlanned(ProjectTest):
    def test_planned_is_a_status(self):
        self.assertEqual(self.codes({STORY_PATH: replace(STORY, "status: open", "status: planned")}), [])

    def test_from_open_to_planned_to_in_progress(self):
        self.commit({STORY_PATH: STORY})
        self.run_git("switch", "-q", "-c", "feat/x")
        self.commit({STORY_PATH: replace(STORY, "status: open", "status: planned")}, "release")
        self.assertEqual(self.codes({STORY_PATH: replace(STORY, "status: open", "status: in-progress")}), [])

    def test_planned_to_verified_in_one_change(self):
        # a released story can be built in one change, as an open one can (open -> verified)
        self.commit({STORY_PATH: replace(STORY, "status: open", "status: planned")})
        self.run_git("switch", "-q", "-c", "feat/x")
        files = {STORY_PATH: replace(STORY, "status: open", "status: verified"), REQ_PATH: IMPLEMENTED,
                 "req-results.json": results()}
        self.assertEqual(self.codes(files), [])

    def test_planned_to_validated_is_not_permitted(self):
        self.commit({STORY_PATH: replace(STORY, "status: open", "status: planned")})
        self.run_git("switch", "-q", "-c", "feat/x")
        files = {STORY_PATH: replace(STORY, "status: open", "status: validated"), REQ_PATH: IMPLEMENTED,
                 "req-results.json": results()}
        self.assertIn(25, self.codes(files))


@req("REQ-0137")
class Level(ProjectTest):
    def test_permitted_levels(self):
        entries = [ac("AC-1", level=level) for level in ("component", "integration", "system", "acceptance")]
        files = {STORY_PATH: story("open", "- AC-1: Shows up."), "req-results.json": results(*entries, req_passed=False)}
        self.assertEqual(self.codes(files), [])

    def test_unknown_level(self):
        files = {STORY_PATH: story("open", "- AC-1: Shows up."),
                 "req-results.json": results(ac("AC-1", level="e2e"), req_passed=False)}
        findings = self.findings(files)
        self.assertEqual([f.code for f in findings], [10])
        self.assertIn("e2e", findings[0].message)


@req("REQ-0138")
class WithoutLevel(ProjectTest):
    def load(self, rel: str):
        entry = {"story": "US-0001", "criterion": "AC-1", "result": "passed"}
        self.write({STORY_PATH: story("open", "- AC-1: Shows up."), rel: results(entry)})
        return project.load(self.root)

    def test_counts_in_the_gate(self):
        loaded = self.load("tests/req-results.json")
        self.assertEqual([r.in_gate for r in loaded.acceptance], [True])
        self.assertEqual([r.in_gate for r in loaded.results], [True])

    def test_below_acceptance_runs_counts_as_acceptance(self):
        loaded = self.load("acceptance/runs/req-results.json")
        self.assertEqual([r.level for r in loaded.acceptance], ["acceptance"])

    def test_junit_report_counts_in_the_gate(self):
        report = ('<testsuite name="s"><testcase classname="OrderWindowTest" '
                  'name="US-0001 AC-1: shows up"/></testsuite>')
        self.write({STORY_PATH: story("open", "- AC-1: Shows up."), "target/reports/TEST-s.xml": report})
        loaded = project.load(self.root)
        self.assertEqual([(r.criterion, r.in_gate) for r in loaded.acceptance], [("AC-1", True)])

    def test_acceptance_result_proves_no_requirement(self):
        entries = [{"req": "REQ-0001", "result": "passed", "level": "acceptance"}]
        self.write({REQ_PATH: IMPLEMENTED, "req-results.json": json.dumps({"results": entries})})
        self.assertEqual(project.load(self.root).passed(), {})


@req("REQ-0139", "REQ-0140")
class ProvenInTheGate(ProjectTest):
    def status(self, criterion: str, *entries: dict, req_status: str = "implemented", req_passed: bool = True):
        files = {STORY_PATH: story("in-progress", criterion),
                 REQ_PATH: replace(REQUIREMENT, "status: planned", f"status: {req_status}"),
                 "req-results.json": results(*entries, req_passed=req_passed)}
        self.write(files)
        loaded = project.load(self.root)
        return check.criteria_status(loaded, loaded.by_id("story")["US-0001"])["AC-1"]

    def test_own_test_in_the_gate(self):
        self.assertEqual(self.status("- AC-1: Shows up.", ac("AC-1")), {"gate": "proven", "acceptance": "none"})

    def test_own_test_failed(self):
        self.assertEqual(self.status("- AC-1: Shows up.", ac("AC-1"), ac("AC-1", "failed"))["gate"], "failed")

    def test_without_test(self):
        self.assertEqual(self.status("- AC-1: Shows up.")["gate"], "none")

    def test_only_skipped(self):
        self.assertEqual(self.status("- AC-1: Shows up.", ac("AC-1", "skipped"))["gate"], "none")

    def test_by_the_requirement_that_refines_it(self):
        self.assertEqual(self.status("- AC-1: Shows up (REQ-0001).")["gate"], "proven")

    def test_requirement_not_implemented(self):
        self.assertEqual(self.status("- AC-1: Shows up (REQ-0001).", req_status="planned")["gate"], "none")

    def test_requirement_failed(self):
        failed = {"req": "REQ-0001", "result": "failed"}
        self.assertEqual(self.status("- AC-1: Shows up (REQ-0001).", failed)["gate"], "failed")

    def test_own_test_and_requirement_both_count(self):
        self.assertEqual(self.status("- AC-1: Shows up (REQ-0001).", ac("AC-1", "failed"))["gate"], "failed")

    @req("REQ-0155")
    def test_requirement_proven_by_hand(self):
        # a project without test results knows no levels: the proof by hand counts as before
        by_hand = replace(IMPLEMENTED, "source:", "evidence: [src/x.py]\nverification: read by the owner\nsource:")
        self.write({STORY_PATH: story("in-progress", "- AC-1: Shows up (REQ-0001)."), REQ_PATH: by_hand,
                    "src/x.py": "x = 1\n"})
        loaded = project.load(self.root)
        self.assertEqual(check.criteria_status(loaded, loaded.by_id("story")["US-0001"])["AC-1"]["gate"], "proven")

    def test_acceptance_result_does_not_count_in_the_gate(self):
        state = self.status("- AC-1: Shows up.", ac("AC-1", level="acceptance"))
        self.assertEqual(state, {"gate": "none", "acceptance": "proven"})


@req("REQ-0141")
class VerifiedNeedsProvenCriteria(ProjectTest):
    def files(self, *entries: dict, status: str = "verified"):
        return {STORY_PATH: story(status, "- AC-1: Shows up (REQ-0001).", "- AC-2: Is sorted."),
                REQ_PATH: IMPLEMENTED, "req-results.json": results(*entries)}

    def test_every_criterion_proven(self):
        self.assertEqual(self.codes(self.files(ac("AC-2"))), [])

    def test_criterion_without_test(self):
        findings = self.findings(self.files())
        self.assertEqual([f.code for f in findings], [34])
        self.assertIn("AC-2", findings[0].message)

    def test_failed_criterion(self):
        findings = self.findings(self.files(ac("AC-2", "failed")))
        self.assertEqual([f.code for f in findings], [34])
        self.assertIn("failed", findings[0].message)

    def test_story_in_progress_is_not_reported(self):
        self.assertEqual(self.codes(self.files(status="in-progress")), [])

    def test_without_test_results_not_checked(self):
        self.write(self.files())
        render.run(project.load(self.root))
        self.assertEqual(check.run(project.load(self.root, with_tests=False), with_tests=False), [])


def table(*rows: str, heading: str = "## Acceptance criteria") -> str:
    return (STORY + "\n" + heading + "\n\n| Criterion | Text | Refined by |\n|---|---|---|\n"
            + "\n".join(rows) + "\n")


def table_story(status: str, *rows: str) -> str:
    return replace(table(*rows), "status: open", f"status: {status}")


@req("REQ-0146")
class CriteriaTable(ProjectTest):
    def criteria(self, text: str):
        self.write({STORY_PATH: text})
        loaded = project.load(self.root)
        return check.acceptance_criteria(loaded, loaded.by_id("story")["US-0001"])

    def test_rows_are_criteria(self):
        found = self.criteria(table("| AC-1 | Shows up. | — |", "| AC-2 | Is sorted. | REQ-0001 |"))
        self.assertEqual(found, [("AC-1", "Shows up."), ("AC-2", "Is sorted. (REQ-0001)")])

    def test_cells_written_by_render_do_not_count(self):
        found = self.criteria(table("| AC-1 | Shows up. | — | ✅ proven | — no test |"))
        self.assertEqual(found, [("AC-1", "Shows up.")])

    def test_escaped_pipe_stays_in_the_text(self):
        self.assertEqual(self.criteria(table("| AC-1 | a \\| b | — |"))[0][1], "a | b")

    def test_row_without_id(self):
        self.assertEqual(self.codes({STORY_PATH: table("| | Shows up. | — |")}), [20])

    def test_unknown_requirement_in_the_column(self):
        self.assertEqual(self.codes({STORY_PATH: table("| AC-1 | Shows up. | REQ-0099 |")}), [3])

    def test_list_is_still_read(self):
        found = self.criteria(story("open", "- AC-1: Shows up (REQ-0001)."))
        self.assertEqual(found, [("AC-1", "Shows up (REQ-0001).")])

    def test_heading_in_the_project_language(self):
        found = self.criteria(table("| AC-1 | Erscheint. | — |", heading="## Akzeptanzkriterien"))
        self.assertEqual(found, [("AC-1", "Erscheint.")])


@req("REQ-0147")
class ProofInTheTable(ProjectTest):
    def rendered(self, files):
        self.write(files)
        render.run(project.load(self.root))
        return (self.root / STORY_PATH).read_text(encoding="utf-8")

    def test_gate_written_per_row(self):
        text = self.rendered({STORY_PATH: table_story("in-progress", "| AC-1 | Shows up. | REQ-0001 |",
                                                      "| AC-2 | Is sorted. | — |", "| AC-3 | UNKNOWN — open question: who? | — |"),
                              REQ_PATH: IMPLEMENTED, "req-results.json": results(ac("AC-2", "failed"))})
        self.assertIn("| Criterion | Text | Refined by | Gate |\n| --- | --- | --- | --- |", text)
        self.assertIn("| AC-1 | Shows up. | REQ-0001 | ✅ proven |", text)
        self.assertIn("| AC-2 | Is sorted. | — | ❌ failed |", text)
        self.assertIn("| AC-3 | UNKNOWN — open question: who? | — | open question |", text)

    def test_acceptance_column_with_acceptance_results(self):
        text = self.rendered({STORY_PATH: table_story("in-progress", "| AC-1 | Shows up. | — |"),
                              "req-results.json": results(ac("AC-1"), ac("AC-1", level="acceptance"), req_passed=False)})
        self.assertIn("| Criterion | Text | Refined by | Gate | Acceptance |", text)
        # the acceptance cell names the execution since US-0051
        self.assertIn("| AC-1 | Shows up. | — | ✅ proven | ✅ proven · automated |", text)

    def test_acceptance_column_with_the_spoke_installed(self):
        text = self.rendered({STORY_PATH: table_story("in-progress", "| AC-1 | Shows up. | — |"),
                              ".spine/acceptance/MANIFEST": "", "req-results.json": results(ac("AC-1"), req_passed=False)})
        self.assertIn("| AC-1 | Shows up. | — | ✅ proven | — gate suffices |", text)

    def test_other_text_unchanged(self):
        files = {STORY_PATH: table_story("in-progress", "| AC-1 | Shows up. | — |") + "\n## Notes\n\nkept\n",
                 "req-results.json": results(ac("AC-1"), req_passed=False)}
        text = self.rendered(files)
        self.assertIn("As a user I want something", text)
        self.assertIn("## Notes\n\nkept", text)

    def test_without_test_results_the_cells_stay(self):
        files = {STORY_PATH: table_story("in-progress", "| AC-1 | Shows up. | — |"),
                 "req-results.json": results(ac("AC-1"), req_passed=False)}
        before = self.rendered(files)
        (self.root / "req-results.json").unlink()
        render.run(project.load(self.root))
        self.assertEqual((self.root / STORY_PATH).read_text(encoding="utf-8"), before)
        self.assertEqual(check.run(project.load(self.root, with_tests=False), with_tests=False), [])

    def test_not_compared_by_check(self):
        # render runs before the build, the check in the build sees the new results (ADR-0041)
        files = {STORY_PATH: table_story("in-progress", "| AC-1 | Shows up. | — |"),
                 "req-results.json": results(req_passed=False)}
        self.rendered(files)
        (self.root / "req-results.json").write_text(results(ac("AC-1"), req_passed=False), encoding="utf-8")
        self.assertEqual(check.run(project.load(self.root)), [])

    def test_separate_overview_removed(self):
        old = (table_story("in-progress", "| AC-1 | Shows up. | — |")
               + "\n## Proof of the acceptance criteria\n\n<!-- generated:criteria -->\n| x |\n<!-- /generated -->\n")
        text = self.rendered({STORY_PATH: old, "req-results.json": results(ac("AC-1"), req_passed=False)})
        self.assertNotIn("generated:criteria", text)

    def test_in_the_project_language(self):
        profile = '---\nlanguage: de\nmodel: "1.0"\n---\n'
        text = self.rendered({".spine/PROFILE.md": profile,
                              STORY_PATH: table_story("in-progress", "| AC-1 | Erscheint. | — |").replace(
                                  "## Acceptance criteria", "## Akzeptanzkriterien"),
                              "req-results.json": results(ac("AC-1"), req_passed=False)})
        self.assertIn("| Kriterium | Text | Verfeinert durch | Gate |", text)
        self.assertIn("| AC-1 | Erscheint. | — | ✅ belegt |", text)


@req("REQ-0149")
class FolderIndex(ProjectTest):
    def test_decisions(self):
        adr = "---\nid: ADR-0001\ntitle: A decision\nstatus: accepted\ndate: 2026-10-11\n---\n\n## Kontext\n"
        self.write({"docs/09-decisions/ADR-0001.md": adr})
        render.run(project.load(self.root))
        text = (self.root / "docs/09-decisions/README.md").read_text(encoding="utf-8")
        self.assertIn("# Architecture decisions", text)
        self.assertIn("| [ADR-0001](ADR-0001.md) | A decision | accepted |", text)

    def test_requirements_with_story(self):
        self.write({})
        render.run(project.load(self.root))
        text = (self.root / "docs/01-goals/requirements/README.md").read_text(encoding="utf-8")
        self.assertIn("| [REQ-0001](REQ-0001.md) | Something | [US-0001](../stories/US-0001.md) | planned |", text)

    def test_concepts_by_their_heading(self):
        self.write({"docs/08-concepts/money.md": "# Money\n\nCents.\n"})
        render.run(project.load(self.root))
        text = (self.root / "docs/08-concepts/README.md").read_text(encoding="utf-8")
        self.assertIn("# Cross-cutting concepts", text)
        self.assertIn("- [Money](money.md)", text)

    def test_own_text_stays_above(self):
        self.write({"docs/08-concepts/money.md": "# Money\n", "docs/08-concepts/README.md": "# Konzepte\n\nEigener Text.\n"})
        render.run(project.load(self.root))
        text = (self.root / "docs/08-concepts/README.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Konzepte\n\nEigener Text.\n"))
        self.assertIn("- [Money](money.md)", text)

    def test_no_index_for_an_empty_folder(self):
        self.write({})
        render.run(project.load(self.root))
        self.assertFalse((self.root / "docs/06-runtime/README.md").exists())
        self.assertEqual(self.codes(), [])


@req("REQ-0151")
class StoryHead(ProjectTest):
    def rendered(self, files=None):
        self.write(files or {})
        render.run(project.load(self.root))
        return (self.root / STORY_PATH).read_text(encoding="utf-8")

    def test_heading_epic_and_status_right_after_the_front_matter(self):
        text = self.rendered()
        self.assertIn("---\n\n<!-- generated:head -->\n# US-0001 — First story\n\n"
                      "Epic [E-CORE](../epics/E-CORE.md) — Core · Status: ⚪ open\n<!-- /generated -->\n\n"
                      "As a user I want something", text)

    def test_follows_the_front_matter(self):
        text = self.rendered()
        text = text.replace("status: open", "status: planned")
        (self.root / STORY_PATH).write_text(text, encoding="utf-8")
        render.run(project.load(self.root))
        new = (self.root / STORY_PATH).read_text(encoding="utf-8")
        self.assertIn("Status: 🔵 planned", new)
        self.assertEqual(new.count("generated:head"), 1)

    def test_in_the_project_language(self):
        profile = '---\nlanguage: de\nmodel: "1.0"\n---\n'
        self.assertIn("Status: ⚪ offen", self.rendered({".spine/PROFILE.md": profile}))

    def test_reported_when_missing(self):
        self.write({})
        render.run(project.load(self.root))
        (self.root / STORY_PATH).write_text(STORY, encoding="utf-8")
        self.assertEqual(self.codes(rendered=False, base=False), [11])


@req("REQ-0152")
class IndexIntroduction(ProjectTest):
    def test_arc42_sentence_first(self):
        self.write({"docs/08-concepts/money.md": "# Money\n"})
        render.run(project.load(self.root))
        text = (self.root / "docs/08-concepts/README.md").read_text(encoding="utf-8")
        self.assertIn("<!-- generated:index -->\nCross-cutting concepts (arc42 chapter 8):", text)

    def test_in_the_project_language(self):
        profile = '---\nlanguage: de\nmodel: "1.0"\n---\n'
        self.write({".spine/PROFILE.md": profile})
        render.run(project.load(self.root))
        text = (self.root / "docs/01-goals/requirements/README.md").read_text(encoding="utf-8")
        self.assertIn("<!-- generated:index -->\nDie Requirements: prüfbare Regeln in EARS", text)


@req("REQ-0153")
class BlockStatusIcon(ProjectTest):
    def test_icon_per_status(self):
        block = "---\ntitle: Orders\npath: [src/orders]\n---\n\n# Orders\n"
        def r(rid, status):
            return replace(replace(REQUIREMENT, "status: planned", f"status: {status}"), "source:\n",
                           "source:\nevidence: [src/orders/x.py]\n").replace("REQ-0001", rid)
        self.write({"docs/05-building-blocks/orders.md": block, REQ_PATH: r("REQ-0001", "implemented"),
                    "docs/01-goals/requirements/REQ-0002.md": r("REQ-0002", "planned"),
                    "docs/01-goals/requirements/REQ-0003.md": r("REQ-0003", "proposed")})
        render.run(project.load(self.root))
        text = (self.root / "docs/05-building-blocks/orders.md").read_text(encoding="utf-8")
        self.assertIn("- ✅ [REQ-0001]", text)
        self.assertIn("- 🔵 [REQ-0002]", text)
        self.assertIn("- ⚪ [REQ-0003]", text)
