"""The documentation as one Markdown document (hub US-0094)."""

from __future__ import annotations

import contextlib
import io
import re
from pathlib import Path

from support import EPIC, PROFILE, REQUIREMENT, STORY, ProjectTest, criterion, replace

from docspine import export, project, render
from docspine.__main__ import main

ROOT = Path(__file__).resolve().parents[3]
DE = replace(PROFILE, "language: en", "language: de")
STORY_PATH = "docs/01-goals/stories/US-0001.md"
GONE = replace(replace(replace(STORY, "US-0001", "US-0002"), "status: open", "status: superseded"),
               "First story", "Old story")
FILES = {
    ".spine/PROFILE.md": DE,
    "docs/01-goals/vision.md": "# Vision\n\nSee [the story](stories/US-0001.md) and [old](stories/US-0002.md).\n",
    "docs/01-goals/stories/US-0002.md": GONE,
    "docs/02-constraints.md": "# Randbedingungen\n\nNur Python. Mehr unter [Bausteine](05-building-blocks/).\n",
    "docs/05-building-blocks/README.md": "# Bausteine\n\n![Bild](bilder/x.svg) und [Quelle](../../src/a.py), "
                                         "[Netz](https://example.org), `[code](a.md)`.\n",
    "docs/05-building-blocks/b-zwei.md": "# Zwei\n\n## Teil\n\nText.\n",
    "docs/05-building-blocks/a-eins.md": "# Eins\n",
    "docs/12-glossary.md": "# Glossar\n",
}


class Export(ProjectTest):
    def setUp(self):
        super().setUp()
        self.write(FILES)
        render.run(project.load(self.root, with_tests=False))

    def cli(self, *argv: str):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--root", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()

    def export(self, *argv: str) -> str:
        code, out, err = self.cli("export", "--without-tests", *argv)
        self.assertEqual(code, 0, err)
        return out

    @staticmethod
    def pages(text: str) -> list:
        return re.findall(r'<a id="(page-[^"]+)"></a>', text)

    @criterion("US-0094", "AC-1")
    def test_chapters_in_order_with_names_in_the_project_language(self):
        text = self.export()
        chapters = re.findall(r"^# (\d+ .+)$", text, re.M)
        self.assertEqual(chapters, ["1 Einführung und Ziele", "2 Randbedingungen", "5 Bausteinsicht", "12 Glossar"])
        self.assertEqual(self.pages(text)[-5:], ["page-02-constraints", "page-05-building-blocks-readme",
                                                 "page-05-building-blocks-a-eins", "page-05-building-blocks-b-zwei",
                                                 "page-12-glossary"])
        pages = self.pages(text)
        self.assertLess(pages.index("page-01-goals-readme"), pages.index("page-01-goals-vision"))
        self.assertLess(pages.index("page-01-goals-vision"), pages.index("page-01-goals-epics-e-core"))
        self.assertLess(pages.index("page-01-goals-epics-e-core"), pages.index("page-01-goals-stories-us-0001"))
        self.assertNotIn("page-readme", pages)  # the README of spine

    @criterion("US-0094", "AC-1")
    def test_output_to_a_file(self):
        code, out, _ = self.cli("export", "--without-tests", "--output", str(self.root / "doku.md"))
        self.assertEqual(code, 0)
        self.assertIn("written:", out)
        self.assertIn("# 1 Einführung und Ziele", (self.root / "doku.md").read_text(encoding="utf-8"))

    @criterion("US-0094", "AC-2")
    def test_anchors_and_links(self):
        text = self.export()
        self.assertEqual(export.anchor(STORY_PATH), "page-01-goals-stories-us-0001")
        self.assertIn("See [the story](#page-01-goals-stories-us-0001)", text)
        self.assertIn("[Bausteine](#page-05-building-blocks-readme)", text)  # a folder: its README
        self.assertIn("![Bild](docs/05-building-blocks/bilder/x.svg)", text)
        self.assertIn("[Quelle](src/a.py)", text)
        self.assertIn("[Netz](https://example.org)", text)
        self.assertIn("`[code](a.md)`", text)  # code stays as it is

    @criterion("US-0094", "AC-3")
    def test_regions_fields_symbols_and_levels(self):
        text = self.export()
        self.assertNotIn("<!-- generated", text)
        self.assertNotIn("<!-- /generated", text)
        self.assertNotIn("\n---\n", text)  # no front matter
        start = text.index('<a id="page-01-goals-requirements-req-0001"></a>')
        page = text[start:text.index("<a id=", start + 10)]
        self.assertIn("- **statement:** The system shall do something.", page)
        self.assertIn("- **obligation:** MUST", page)
        self.assertIn("- **status:** planned", page)
        self.assertNotIn("⚪", text)
        self.assertIn("offen", text)
        self.assertIn("## US-0001 — First story", text)  # the title of the page under the chapter
        self.assertIn("## Zwei\n\n### Teil", text)

    @criterion("US-0094", "AC-4")
    def test_current_only(self):
        self.assertIn("page-01-goals-stories-us-0002", self.pages(self.export()))
        text = self.export("--current")
        self.assertNotIn("page-01-goals-stories-us-0002", self.pages(text))
        self.assertIn("and old.", text)  # the link became text

    @criterion("US-0094", "AC-5")
    def test_at_a_ref(self):
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "docs")
        self.run_git("tag", "v1")
        (self.root / "docs/12-glossary.md").write_text("# Glossar\n\nNeu.\n", encoding="utf-8")
        self.assertIn("Neu.", self.export())
        self.assertNotIn("Neu.", self.export("--at", "v1"))
        code, _, err = self.cli("export", "--without-tests", "--at", "nix")
        self.assertEqual(code, 2)
        self.assertIn("no commit, branch or tag 'nix'", err)

    @criterion("US-0094", "AC-5")
    def test_at_a_ref_for_a_project_in_a_subfolder(self):
        sub = self.root / "proj"
        for rel, text in {**FILES, "docs/README.md": "<!-- spine 0.1 -->\n", ".spine/STANDARD.md": "x\n",
                          "docs/01-goals/epics/E-CORE.md": EPIC, STORY_PATH: STORY,
                          "docs/01-goals/requirements/REQ-0001.md": REQUIREMENT}.items():
            (sub / rel).parent.mkdir(parents=True, exist_ok=True)
            (sub / rel).write_text(text, encoding="utf-8")
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "sub")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--root", str(sub), "export", "--without-tests", "--at", "HEAD"])
        self.assertEqual(code, 0, err.getvalue())
        self.assertIn("page-12-glossary", self.pages(out.getvalue()))

    @criterion("US-0094", "AC-6")
    def test_standard_and_changelog(self):
        text = " ".join((ROOT / "hub/standard/en/STANDARD.md").read_text(encoding="utf-8").split())
        self.assertIn("- `export [--current] [--at <ref>] [--output <file>]` —", text)
        changelog = (ROOT / "hub/CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("hub US-0094", changelog[:changelog.index("## 0.54")])
