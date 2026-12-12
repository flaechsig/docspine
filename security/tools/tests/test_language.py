"""security speaks English and writes into a project in its language (hub ADR-0040; REQ-0008, REQ-0010)."""

from __future__ import annotations

import io
import re
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from support import level, req

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tool"))
import security  # noqa: E402

CODE = [REPO / "tool" / "security.py", REPO / "tools" / "build.py"]
# German words that do not occur in English code; umlauts and ß as well
GERMAN = re.compile(r"[äöüÄÖÜß]|\b(?:der|die|das|nicht|und|oder|ist|wird|eine?|Befund\w*|Datei\w*|Fehler\w*)\b")
SECTIONS = {
    "de": ["Was", "Reproduktion", "Auswirkung", "Maßnahme"],
    "en": ["What", "Reproduction", "Impact", "Remedy"],
}


@req("REQ-0008")
@level("system")  # reads every source of the module
class EnglishCode(unittest.TestCase):
    def test_no_german_outside_the_table_of_project_texts(self):
        hits = []
        for path in CODE:
            text = path.read_text(encoding="utf-8")
            # the table of fixed texts for German projects is the only German allowed (REQ-0010)
            if path.name == "security.py":
                start, end = text.index("TEXTS = {"), text.index("\ndef project_language")
                text = text[:start] + "\n" * text[start:end].count("\n") + text[end:]
            hits += [f"{path.name}:{n}: {line.strip()}" for n, line in enumerate(text.splitlines(), 1)
                     if GERMAN.search(line)]
        self.assertEqual(hits, [])


@level("system")  # runs the commands of the tool in a project
class Project(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self._root = security.ROOT, security.FINDINGS_DIR, security.REPORT
        security.ROOT = str(self.root)
        security.FINDINGS_DIR = str(self.root / "security-review")
        security.REPORT = str(self.root / "security-review" / "report.md")

    def tearDown(self):
        security.ROOT, security.FINDINGS_DIR, security.REPORT = self._root
        self._tmp.cleanup()

    def profile(self, language):
        (self.root / ".spine").mkdir(exist_ok=True)
        (self.root / ".spine" / "PROFILE.md").write_text(f"---\nlanguage: {language}\n---\n", encoding="utf-8")

    def run_cmd(self, fn, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = fn(*args)
        return code, out.getvalue()

    def new(self, fid="F-01"):
        self.run_cmd(security.cmd_new, fid, "Import reads any size")
        return self.root / "security-review" / f"{fid}.md"

    def confirm(self, path, sections):
        text = path.read_text(encoding="utf-8").replace("status: candidate", "status: confirmed")
        for name in sections[1:]:
            text = text.replace(f"## {name}\n\n", f"## {name}\n\nfilled in. ")
        path.write_text(text, encoding="utf-8")


@req("REQ-0010")
class ProjectLanguage(Project):
    def test_new_writes_the_sections_of_the_project_language(self):
        for language, sections in SECTIONS.items():
            with self.subTest(language=language):
                self.profile(language)
                shutil.rmtree(self.root / "security-review", ignore_errors=True)
                text = self.new().read_text(encoding="utf-8")
                self.assertEqual(re.findall(r"(?m)^## (.+)$", text), sections)
                self.assertIn("title: Import reads any size", text)
                if language == "en":
                    self.assertNotRegex(text, r"[äöüß]")

    def test_check_requires_the_sections_of_the_project_language(self):
        self.profile("de")
        path = self.new()
        self.confirm(path, SECTIONS["de"])
        self.assertEqual(self.run_cmd(security.cmd_check)[0], 0)
        # English headings in a German project are not the required sections
        english = path.read_text(encoding="utf-8")
        for de, en in zip(SECTIONS["de"], SECTIONS["en"]):
            english = english.replace(f"## {de}\n", f"## {en}\n")
        path.write_text(english, encoding="utf-8")
        code, out = self.run_cmd(security.cmd_check)
        self.assertEqual(code, 1)
        self.assertIn("## Reproduktion", out)

    def test_report_in_the_project_language(self):
        for language, heading in (("de", "# Phase 6 — Bericht"), ("en", "# Phase 6 — Report")):
            with self.subTest(language=language):
                self.profile(language)
                shutil.rmtree(self.root / "security-review", ignore_errors=True)
                self.confirm(self.new(), SECTIONS[language])
                self.run_cmd(security.cmd_render)
                report = (self.root / "security-review" / "report.md").read_text(encoding="utf-8")
                self.assertIn(heading, report)
                for name in SECTIONS[language][1:]:
                    self.assertIn(f"### {name}", report)

    def test_other_or_missing_language_is_english(self):
        for language in ("fr", None):
            with self.subTest(language=language):
                if language:
                    self.profile(language)
                else:
                    (self.root / ".spine" / "PROFILE.md").unlink(missing_ok=True)
                self.assertEqual(security.project_language(str(self.root)), "en")

    def test_existing_german_finding_stays_valid(self):
        self.profile("de")
        (self.root / "security-review").mkdir()
        (self.root / "security-review" / "F-02.md").write_text(
            "---\nid: F-02\ntitle: Pfad ungeprüft\nstatus: confirmed\nseverity: medium\ntarget: cli\n"
            "source: manual\ndiscovered: 2026-09-20\nevidence: []\n---\n\n## Was\n\nx\n\n## Reproduktion\n\nx\n\n"
            "## Auswirkung\n\nx\n\n## Maßnahme\n\nx\n", encoding="utf-8")
        self.assertEqual(self.run_cmd(security.cmd_check)[0], 0)
