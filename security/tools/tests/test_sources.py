"""The sources security delivers are English and tell the agent to write in the project
language (hub ADR-0040, REQ-0009)."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from support import level, req

REPO = Path(__file__).resolve().parents[2]
SKILLS = sorted((REPO / "skills").glob("spine-sec-*/SKILL.md"))
# German prose; the German section headings of a finding may be named as the German variant
GERMAN = re.compile(r"\b(?:der|die|das|und|nicht|ist|wird|eine?|mit|für|Befund\w*)\b")
GERMAN_HEADINGS = re.compile(r"Was|Reproduktion|Auswirkung|Maßnahme")


def prose(text):
    """The text without code blocks, inline code and the German headings named as a variant."""
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"`[^`]*`", "", text)
    text = re.sub(r"„[^“]*“", "", text)  # German examples, named as the variant for a German project
    return GERMAN_HEADINGS.sub("", text)


@req("REQ-0009")
@level("system")  # reads every source of the module
class EnglishSources(unittest.TestCase):
    def test_skills_standard_and_template_are_english(self):
        self.assertEqual(len(SKILLS), 6)
        hits = []
        for path in SKILLS + [REPO / "tool" / "STANDARD.md", REPO / "tool" / "finding-template.md"]:
            for n, line in enumerate(prose(path.read_text(encoding="utf-8")).splitlines(), 1):
                if GERMAN.search(line):
                    hits.append(f"{path.relative_to(REPO)}: {line.strip()}")
        self.assertEqual(hits, [])

    def test_skills_tell_the_agent_to_write_in_the_project_language(self):
        for path in SKILLS:
            text = " ".join(path.read_text(encoding="utf-8").split())
            with self.subTest(skill=path.parent.name):
                self.assertIn("project language", text)
                self.assertIn("`language` in `.spine/PROFILE.md`", text)
