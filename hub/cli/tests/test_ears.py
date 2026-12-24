"""EARS in the language of the project (hub US-0105): the forms per language in the standard, a
hint of `check` for a statement that follows none, and `statement_language` defaulting to
`language`, with a migration that keeps English statements of a project in another language."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from support import PROFILE, STORY as STORY_TEXT, ProjectTest, criterion, replace
from test_requirement_epic import requirement

CLI = Path(__file__).resolve().parents[1]
HUB = CLI.parent
SPEC = HUB.parent / "specification"
REQ1 = "docs/01-goals/requirements/REQ-0001.md"
REQ2 = "docs/01-goals/requirements/REQ-0002.md"
STORY = "docs/01-goals/stories/US-0001.md"


def statement(ident: str, text: str) -> str:
    return replace(requirement(ident), "statement: The system shall do something.", f"statement: \"{text}\"")


class Forms(ProjectTest):
    git = False

    @criterion("US-0105", "AC-1")
    def test_standard_names_the_german_form_of_each_pattern(self):
        text = (HUB / "standard/en/STANDARD.md").read_text(encoding="utf-8")
        for form in ("`<System> soll <Reaktion>.`", "`Sobald <Auslöser>, soll <System> <Reaktion>.`",
                     "`Solange <Zustand>, soll <System> <Reaktion>.`",
                     "`Falls <Bedingung>, dann soll <System> <Reaktion>.`",
                     "`Sofern <Merkmal>, soll <System> <Reaktion>.`"):
            self.assertIn(form, text)

    @criterion("US-0105", "AC-3")
    def test_skill_writes_in_the_statement_language(self):
        text = (SPEC / "skills/spine-spec-require/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("in the statement language\n   (`statement_language`, else `language` of the profile)", text)
        self.assertIn("Use the forms of the table in STANDARD 3.4 for\n   that language", text)
        init = (HUB / "skills/spine-init/SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("`statement_language: en`, `sources: []`", init)


class Hints(ProjectTest):
    def spine(self, *argv: str):
        env = dict(os.environ, PYTHONPATH=str(CLI))
        done = subprocess.run([sys.executable, "-m", "docspine", "--root", str(self.root), *argv],
                              capture_output=True, text=True, env=env)
        return done.returncode, done.stdout + done.stderr

    def checked(self, profile: str, good: str, bad: str):
        self.write({".spine/PROFILE.md": profile, REQ1: statement("REQ-0001", good),
                    REQ2: statement("REQ-0002", bad),
                    STORY: replace(STORY_TEXT, "requirements: [REQ-0001]", "requirements: [REQ-0001, REQ-0002]")})
        self.spine("render")
        return self.spine("check", "--without-tests")

    @criterion("US-0105", "AC-2")
    def test_german_statement_without_pattern_is_a_hint(self):
        profile = PROFILE.replace("language: en", "language: de\nstatement_language: de")
        for good in ("Sobald die Person speichert, soll deskspine den Stand schreiben.",
                     "Falls die Datei fehlt, dann soll deskspine den Grund nennen.",
                     "deskspine soll jede Story zeigen."):
            with self.subTest(good=good):
                code, out = self.checked(profile, good, "Wenn die Person speichert, schreibt deskspine.")
                self.assertEqual(code, 0, out)
                self.assertIn("statement-pattern: docs/01-goals/requirements/REQ-0002.md: REQ-0002 follows no "
                              "EARS pattern in 'de'", out)
                self.assertNotIn("REQ-0001 follows no", out)

    @criterion("US-0105", "AC-2")
    def test_english_statement_without_pattern_is_a_hint(self):
        code, out = self.checked(PROFILE, "WHEN the person saves, the system shall write the state.",
                                 "IF the file is missing, the system shall name the reason.")
        self.assertEqual(code, 0, out)
        self.assertIn("REQ-0002 follows no EARS pattern in 'en'", out)
        self.assertNotIn("REQ-0001 follows no", out)

    @criterion("US-0105", "AC-4")
    def test_without_statement_language_the_project_language_applies(self):
        profile = PROFILE.replace("language: en", "language: de")
        code, out = self.checked(profile, "Solange der Lauf geht, soll deskspine warten.",
                                 "WHEN the person saves, the system shall write the state.")
        self.assertIn("REQ-0002 follows no EARS pattern in 'de'", out)
        self.assertNotIn("REQ-0001 follows no", out)

    @criterion("US-0105", "AC-2")
    def test_language_without_patterns_is_not_checked(self):
        profile = PROFILE.replace("language: en", "language: fr")
        code, out = self.checked(profile, "Le système doit écrire.", "Quelque chose.")
        self.assertNotIn("statement-pattern", out)


class Migration(ProjectTest):
    def spine(self, *argv: str):
        env = dict(os.environ, PYTHONPATH=str(CLI))
        done = subprocess.run([sys.executable, "-m", "docspine", "--root", str(self.root), *argv],
                              capture_output=True, text=True, env=env)
        return done.returncode, done.stdout + done.stderr

    @criterion("US-0105", "AC-4")
    def test_update_records_english_statements(self):
        self.commit({".spine/PROFILE.md": PROFILE.replace("language: en", "language: de")})
        code, out = self.spine("migrate", "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("record statement_language: en in the profile", out)
        code, out = self.spine("migrate")
        self.assertEqual(code, 0, out)
        self.assertIn("language: de\nstatement_language: en\n", (self.root / ".spine/PROFILE.md").read_text(encoding="utf-8"))
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "migrated")
        code, out = self.spine("migrate", "--dry-run")
        self.assertNotIn("statement_language", out)   # once recorded, nothing left to do

    @criterion("US-0105", "AC-4")
    def test_english_or_explicit_projects_are_left_alone(self):
        for profile in (PROFILE, PROFILE.replace("language: en", "language: de\nstatement_language: de")):
            with self.subTest(profile=profile):
                self.write({".spine/PROFILE.md": profile})
                code, out = self.spine("migrate", "--dry-run")
                self.assertNotIn("statement_language", out)
