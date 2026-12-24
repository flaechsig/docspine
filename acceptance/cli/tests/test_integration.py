"""The integration of the project (US-0015), patterns of other tools (US-0016), the report folder (US-0018)."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from support import ProjectTest, criterion

from accspine import coverage, integration

CLI = Path(__file__).resolve().parents[1]
DELIVERED = ".spine/acceptance/skills/spine-accept-derive/integrations"

JUNIT = """---
name: junit-testfx
title: JUnit 5 with TestFX
detect: acceptance/tests/**/*Test.java
test_name: '@DisplayName\\("US-\\d{4} AC-\\d+'
technique: ['lookup\\("#', 'By\\.id\\(']
reports: target/acceptance-reports
---

# Integration: JUnit 5 with TestFX
"""

JAVA_TEST = """class US0017Test {
    // US-0017 AC-2 is covered by the next story
    @Test
    @DisplayName("US-0017 AC-1: Eingereicht sichtbar")
    void eingereicht() { ich.reicheEin(); }
}
"""

README = "# Abnahmetests\n\nAngewendete Technik (acceptance, integration {name}).\n"


def project_files(**extra):
    files = {"acceptance/README.md": README.format(name="junit-testfx"),
             "acceptance/integrations/junit-testfx.md": JUNIT,
             "acceptance/tests/US-0017.robot": None,
             "acceptance/tests/de/US0017Test.java": JAVA_TEST}
    files.update(extra)
    return files


class IntegrationTest(ProjectTest):
    def acceptance(self, *argv):
        done = subprocess.run([sys.executable, "-m", "accspine", "--root", str(self.root), *argv],
                              capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(CLI)})
        return done.returncode, done.stdout, done.stderr


@criterion("US-0015", "AC-1")
class ProjectIntegrationFirst(IntegrationTest):
    def test_the_project_file_applies(self):
        self.write(project_files(**{f"{DELIVERED}/junit-testfx.md": JUNIT.replace("target/acceptance-reports", "x")}))
        code, out, err = self.acceptance("integration")
        self.assertEqual((code, out.strip()), (0, "acceptance/integrations/junit-testfx.md"), err)
        self.assertEqual(integration.active(self.root).reports, "target/acceptance-reports")

    def test_delivered_one_without_a_project_file(self):
        self.write({"acceptance/README.md": README.format(name="robot-browser"),
                    f"{DELIVERED}/robot-browser.md": "---\nname: robot-browser\n---\n"})
        code, out, _ = self.acceptance("integration")
        self.assertEqual((code, out.strip()), (0, f"{DELIVERED}/robot-browser.md"))


@criterion("US-0015", "AC-2")
class IntegrationMissing(IntegrationTest):
    def test_both_places_are_named(self):
        self.write({"acceptance/README.md": README.format(name="junit-testfx"),
                    f"{DELIVERED}/robot-browser.md": "---\nname: robot-browser\n---\n"})
        code, out, err = self.acceptance("integration")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("acceptance/integrations/junit-testfx.md", err)
        self.assertIn(f"{DELIVERED}/junit-testfx.md", err)


@criterion("US-0016", "AC-1")
class TestNamePattern(IntegrationTest):
    def test_only_lines_of_the_pattern_count(self):
        self.write(project_files())
        missing = {f.where for f in coverage.run(self.root) if f.kind == "missing"}
        self.assertNotIn("US-0017 AC-1", missing)
        self.assertIn("US-0017 AC-2", missing)   # named only in a comment


@criterion("US-0016", "AC-2")
class TechniquePatterns(IntegrationTest):
    def test_selector_in_a_keyword_is_a_layer_violation(self):
        self.write(project_files(**{"acceptance/keywords/de/Ich.java":
                                    'class Ich { void reicheEin() { robot.lookup("#senden").query(); } }\n'}))
        layers = [f for f in coverage.run(self.root) if f.kind == "layer"]
        self.assertEqual([f.where for f in layers], ["acceptance/keywords/de/Ich.java:1"])
        self.assertTrue(layers[0].is_error)


@criterion("US-0016", "AC-3")
class WithoutPatterns(IntegrationTest):
    def test_said_once_that_layers_are_not_checked(self):
        plain = "\n".join(l for l in JUNIT.splitlines() if not l.startswith("technique:")) + "\n"
        self.assertNotIn("technique", plain.split("---")[1])
        self.write(project_files(**{"acceptance/integrations/junit-testfx.md": plain,
                                    "acceptance/keywords/de/Ich.java": 'class Ich { void a() { lookup("#x"); } }\n',
                                    "acceptance/keywords/de/Du.java": 'class Du { void b() { lookup("#y"); } }\n'}))
        found = coverage.run(self.root)
        notes = [f for f in found if f.kind == "note"]
        self.assertEqual(len(notes), 1)
        self.assertFalse(notes[0].is_error)
        self.assertEqual([f for f in found if f.kind == "layer"], [])

    def test_robot_as_before(self):
        self.write()
        self.assertEqual([f for f in coverage.run(self.root) if f.kind in ("note", "layer")], [])


@criterion("US-0018", "AC-1")
class ReportFolderNamed(IntegrationTest):
    def test_delivered_integration_names_its_folder(self):
        text = (CLI.parent / "integrations/robot-browser.md").read_text(encoding="utf-8")
        self.assertEqual(integration.front_matter(text).get("reports"), "out/acceptance")


@criterion("US-0018", "AC-2")
class ReportFolderOfTheGate(IntegrationTest):
    def reports_findings(self, profile):
        self.write(project_files(**{".spine/PROFILE.md": profile}))
        return [f for f in coverage.run(self.root) if f.kind == "reports"]

    def test_under_test_reports_is_an_error(self):
        found = self.reports_findings("---\nlanguage: de\ntest_reports: [target]\n---\n")
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0].is_error)
        self.assertIn("target/acceptance-reports", str(found[0]))
        self.assertIn("(target)", str(found[0]))

    def test_without_test_reports_the_whole_repository_is_read(self):
        found = self.reports_findings("---\nlanguage: de\n---\n")
        self.assertEqual(len(found), 1)
        self.assertIn("test_reports", str(found[0]))

    def test_own_folder_beside_the_gate_is_fine(self):
        self.assertEqual(self.reports_findings("---\nlanguage: de\ntest_reports: [target/surefire-reports]\n---\n"), [])
