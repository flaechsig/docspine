"""The skills of spine and the journal in the project's AGENTS.md (US-0059, US-0057)."""

from __future__ import annotations

import unittest
from pathlib import Path

from docspine import agents, modules, project, render

from support import PROFILE, ProjectTest, criterion

AGENTS = ("# AGENTS.md\n\nOwn rules of the project.\n\n## Documentation (spine)\n\nRun the check.\n\n"
          "<!-- generated:skills -->\n<!-- /generated -->\n\n## Build\n\nmvn verify\n")
REPO = Path(__file__).resolve().parents[3]


def installation(root: Path) -> None:
    """Skills of the hub and of two spokes, as an installation lays them out in .spine/."""
    for module, names in {"specification": ["spine-spec-require"], "implementation": ["spine-build-code"]}.items():
        for name in names:
            folder = root / ".spine" / module / "skills" / name
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text(f"---\nname: {name}\n---\n", encoding="utf-8")
    hub = root / ".agents" / "skills" / "spine-init"
    hub.mkdir(parents=True)
    (hub / "SKILL.md").write_text("---\nname: spine-init\n---\n", encoding="utf-8")


class Skills(ProjectTest):
    language = "de"

    def setUp(self):
        super().setUp()
        self.write({".spine/PROFILE.md": PROFILE.replace("language: en", f"language: {self.language}"),
                    "AGENTS.md": AGENTS})
        installation(self.root)

    def agents_md(self) -> str:
        return (self.root / "AGENTS.md").read_text(encoding="utf-8")


@criterion("US-0059", "AC-1")
class TaskList(Skills):
    def test_skills_of_the_spokes_in_use(self):
        modules.setup(self.root, use=["specification"])
        text = self.agents_md()
        self.assertIn("| Aufgabe | Skill |", text)
        self.assertIn("`spine-init`", text)
        self.assertIn("| Story, Akzeptanzkriterien oder Requirements anlegen, ändern oder zum Bau freigeben "
                      "| `spine-spec-require` |", text)
        self.assertNotIn("spine-build-code", text)
        self.assertIn("Lade ihn, bevor du dafür Doku, Tests oder Code änderst", text)


@criterion("US-0059", "AC-2")
class Follows(Skills):
    def test_selection_changes(self):
        modules.setup(self.root, use=["specification"])
        modules.setup(self.root, use=["specification", "implementation"])
        self.assertIn("`spine-build-code`", self.agents_md())
        modules.setup(self.root, use=["implementation"])
        self.assertNotIn("spine-spec-require", self.agents_md())

    def test_render_fills_and_check_sees_it_stale(self):
        modules.setup(self.root, use=["specification"])
        (self.root / "AGENTS.md").write_text(AGENTS, encoding="utf-8")
        self.assertIn(self.root / "AGENTS.md", render.stale(project.load(self.root)))
        render.run(project.load(self.root))
        self.assertIn("`spine-spec-require`", self.agents_md())
        self.assertNotIn(self.root / "AGENTS.md", render.stale(project.load(self.root)))

    def test_rest_unchanged(self):
        modules.setup(self.root, use=["specification"])
        before, region, after = AGENTS.partition("<!-- generated:skills -->\n<!-- /generated -->")
        text = self.agents_md()
        self.assertTrue(text.startswith(before))
        self.assertTrue(text.endswith(after))

    def test_without_region_nothing_changes(self):
        (self.root / "AGENTS.md").write_text("# AGENTS.md\n\nOwn rules.\n", encoding="utf-8")
        modules.setup(self.root, use=["specification"])
        render.run(project.load(self.root))
        self.assertEqual(self.agents_md(), "# AGENTS.md\n\nOwn rules.\n")

    def test_without_agents_md_none_is_created(self):
        (self.root / "AGENTS.md").unlink()
        modules.setup(self.root, use=["specification"])
        render.run(project.load(self.root))
        self.assertFalse((self.root / "AGENTS.md").exists())


@criterion("US-0057", "AC-3")
class JournalInAgents(Skills):
    """The trigger of the journal stands where an agent reads without any skill loaded."""
    def test_journal_commands_named(self):
        modules.setup(self.root, use=["specification"])
        text = self.agents_md()
        self.assertIn('journal read "<Auslöser>"', text)
        self.assertIn('journal instruction "<Anweisung>"', text)
        self.assertIn("ohne Namen, IDs, Pfade oder Zitate aus dem Projekt", text)


class English(Skills):
    language = "en"

    def test_in_english(self):
        modules.setup(self.root, use=["specification"])
        self.assertIn("| Add, change or release a story, acceptance criteria or requirements | `spine-spec-require` |",
                      self.agents_md())


class EveryDeliveredSkill(unittest.TestCase):
    def test_has_a_task(self):
        delivered = {p.parent.name for p in REPO.glob("*/skills/*/SKILL.md")}
        self.assertTrue(delivered)
        self.assertEqual(sorted(delivered - set(agents.TASKS)), [])
        for name, task in agents.TASKS.items():
            self.assertEqual(set(task), {"de", "en"}, name)



@criterion("US-0064", "AC-1")
class BranchRule(Skills):
    def test_in_the_region(self):
        modules.setup(self.root, use=["specification"])
        region = self.agents_md().split("<!-- generated:skills -->")[1].split("<!-- /generated -->")[0]
        self.assertIn("Ändere auf dem Hauptzweig nichts. Lege vor der ersten Änderung an Doku, Tests oder Code "
                      "einen eigenen Branch an, auch ohne Skill.", region)

    def test_in_english(self):
        self.assertIn("Change nothing on the main branch. Before the first change to documentation, tests or "
                      "code, create a branch of its own", agents.content(self.root, "en"))

    def test_also_without_skills(self):
        self.assertIn("eigenen Branch", agents.content(Path(self._tmp.name) / "none", "de"))



@criterion("US-0066", "AC-1")
class RegionMissing(Skills):
    def warnings(self):
        return project.load(self.root).warnings

    def test_without_region(self):
        (self.root / "AGENTS.md").write_text("# AGENTS.md\n\nOwn rules.\n", encoding="utf-8")
        [warning] = self.warnings()
        self.assertIn("AGENTS.md has no region 'skills'", warning)
        self.assertIn("run the skill spine-update", warning)

    def test_without_file(self):
        (self.root / "AGENTS.md").unlink()
        [warning] = self.warnings()
        self.assertIn("AGENTS.md does not exist", warning)

    def test_shown_by_check_without_error(self):
        from test_cli import run_main
        (self.root / "AGENTS.md").unlink()
        render.run(project.load(self.root))
        code, out, _ = run_main("--root", str(self.root), "check")
        self.assertIn("warning: AGENTS.md does not exist", out)
        self.assertEqual((code, out.strip().splitlines()[-1]), (0, "OK"))

    def test_with_region_or_without_skills_no_warning(self):
        self.assertEqual(self.warnings(), [])
        (self.root / ".agents/skills/spine-init/SKILL.md").unlink()
        (self.root / "AGENTS.md").unlink()
        self.assertEqual(self.warnings(), [])


if __name__ == "__main__":
    unittest.main()
