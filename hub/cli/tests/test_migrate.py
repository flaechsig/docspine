"""Model version and migration by the checker (ADR-0037, US-0032)."""

from __future__ import annotations

import io
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from support import PROFILE, REQUIREMENT, STANDARD, STORY, ProjectTest, req

from docspine import __main__ as cli
from docspine import frontmatter, migrate

OLD_PROFILE = PROFILE.replace('model: "1.0"\n', 'docspine: "0.17"\n')
ADR = """\
---
id: ADR-0001
title: Store in one file
status: accepted
date: 2026-09-01
requires: [REQ-0001]
---

## Context

Text.
"""
OLD_STORY = STORY + """
## Akzeptanz

- Kunde bekommt eine Mail.
- Die Mail nennt die Bestellung.

```
- kein Kriterium, nur ein Beispiel
```

## Notizen

- bleibt wie es ist
"""
LEGACY = {
    ".spine/PROFILE.md": OLD_PROFILE,
    "docs/09-decisions/ADR-0001.md": ADR,
    "docs/01-goals/stories/US-0001.md": OLD_STORY,
    "docs/STATUS.md": "old status\n",
    ".agents/skills/spine-build/SKILL.md": "old skill\n",
    ".agents/skills/spine-init/SKILL.md": "old skill\n",
    ".agents/skills/spine-sec-report/SKILL.md": "a skill of the security spoke\n",
    ".agents/skills/haushalt-release/SKILL.md": "a skill of the project\n",
}


class MigrateTest(ProjectTest):
    def legacy(self, extra=None, commit=True):
        files = dict(LEGACY, **(extra or {}))
        if commit:
            self.commit(files)
        else:
            self.write(files)

    def fm(self, rel):
        return frontmatter.parse((self.root / rel).read_text(encoding="utf-8"))[0]

    def cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["--root", str(self.root), *args])
        return code, out.getvalue(), err.getvalue()


@req("REQ-0109")
class NotMigrated(MigrateTest):
    def test_no_model_recorded(self):
        findings = self.findings({".spine/PROFILE.md": OLD_PROFILE})
        self.assertEqual([(f.code, f.path) for f in findings], [(32, ".spine/PROFILE.md")])
        self.assertIn("model-not-migrated (error 32)", str(findings[0]))
        self.assertIn("migrate", str(findings[0]))

    def test_older_model_recorded(self):
        with mock.patch("docspine.model.version", return_value="1.1"):
            self.assertEqual(self.codes(), [32])

    def test_same_model_is_quiet(self):
        self.assertEqual(self.codes(), [])


@req("REQ-0099")
class TooNew(MigrateTest):
    def test_newer_model_recorded(self):
        findings = self.findings({".spine/PROFILE.md": PROFILE.replace('"1.0"', '"2.0"')})
        self.assertEqual([f.code for f in findings], [28])
        self.assertIn("model-too-new (error 28)", str(findings[0]))

    def test_migrate_refuses(self):
        self.commit({".spine/PROFILE.md": PROFILE.replace('"1.0"', '"2.0"')})
        code, _, err = self.cli("migrate")
        self.assertEqual(code, 2)
        self.assertIn("newer", err)


@req("REQ-0100")
class StepsInOrder(MigrateTest):
    def test_every_step_between_in_order_and_version_recorded(self):
        self.commit({".spine/PROFILE.md": PROFILE.replace('"1.0"', '"1.1"')})
        calls = []
        steps = [(v, lambda root, v=v: calls.append(v) or []) for v in ("1.0", "1.1", "1.2", "2.0")]
        with mock.patch.object(migrate, "STEPS", steps), mock.patch("docspine.model.version", return_value="2.0"):
            migrate.run(self.root)
        self.assertEqual(calls, ["1.2", "2.0"])
        self.assertEqual(self.fm(".spine/PROFILE.md")["model"], "2.0")

    def test_whole_migration_leaves_a_valid_project(self):
        self.legacy()
        migrate.run(self.root)
        self.assertEqual(self.fm(".spine/PROFILE.md")["model"], "1.0")
        self.assertEqual(self.codes(), [])

    def test_nothing_to_migrate(self):
        self.commit()
        code, out, _ = self.cli("migrate")
        self.assertEqual(code, 0)
        self.assertIn("nothing to migrate", out)


@req("REQ-0110")
class CleanTreeOnly(MigrateTest):
    def test_uncommitted_changes_stop_it(self):
        self.legacy(commit=False)
        code, _, err = self.cli("migrate")
        self.assertEqual(code, 2)
        self.assertIn("uncommitted", err)
        self.assertTrue((self.root / "docs/STATUS.md").exists())
        self.assertNotIn("model", self.fm(".spine/PROFILE.md"))

    def test_does_not_commit(self):
        self.legacy()
        head = self.run_git("rev-parse", "HEAD")
        self.cli("migrate")
        self.assertEqual(self.run_git("rev-parse", "HEAD"), head)
        self.assertTrue(self.run_git("status", "--porcelain").strip())


@req("REQ-0111")
class DryRun(MigrateTest):
    def test_lists_everything_and_writes_nothing(self):
        self.legacy(commit=False)  # a dry run also works on a dirty tree
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file() and ".git" not in p.parts}
        code, out, _ = self.cli("migrate", "--dry-run")
        self.assertEqual(code, 0)
        after = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file() and ".git" not in p.parts}
        self.assertEqual(before, after)
        for text in ("would delete docs/STATUS.md", "would delete .agents/skills/spine-build/",
                     "would add ADR-0001 to decisions of REQ-0001", "would remove requires from ADR-0001",
                     "would rename the acceptance section of US-0001", "would record model 1.0"):
            self.assertIn(text, out)


@req("REQ-0112")
class Leftovers(MigrateTest):
    def test_old_files_and_old_skills_only(self):
        self.legacy({"docs/STANDARD.md": "old standard\n"})
        migrate.run(self.root)
        for gone in ("docs/STATUS.md", "docs/STANDARD.md", ".agents/skills/spine-build", ".agents/skills/spine-init"):
            self.assertFalse((self.root / gone).exists(), gone)
        for kept in (".agents/skills/spine-sec-report/SKILL.md", ".agents/skills/haushalt-release/SKILL.md"):
            self.assertTrue((self.root / kept).exists(), kept)
        self.assertNotIn("docspine", self.fm(".spine/PROFILE.md"))

    def test_old_skill_name_delivered_again_stays(self):
        self.legacy({".spine/MANIFEST": ".agents/skills/spine-build/SKILL.md\n"})
        migrate.run(self.root)
        self.assertTrue((self.root / ".agents/skills/spine-build/SKILL.md").exists())

    def test_profile_in_the_old_place(self):
        self.legacy({".spine/PROFILE.md": None, "docs/PROFILE.md": OLD_PROFILE})
        migrate.run(self.root)
        self.assertFalse((self.root / "docs/PROFILE.md").exists())
        data = self.fm(".spine/PROFILE.md")
        self.assertEqual(data["model"], "1.0")
        self.assertNotIn("docspine", data)
        self.assertEqual(data["sources"], ["RFC 6749"])


@req("REQ-0113")
class DecisionsAtTheRequirement(MigrateTest):
    def test_requires_becomes_decisions(self):
        self.legacy()
        migrate.run(self.root)
        self.assertEqual(self.fm("docs/01-goals/requirements/REQ-0001.md")["decisions"], ["ADR-0001"])
        self.assertNotIn("requires", self.fm("docs/09-decisions/ADR-0001.md"))

    def test_two_adrs_and_an_existing_decision(self):
        second = ADR.replace("ADR-0001", "ADR-0002").replace("requires: [REQ-0001]", "requires:\n  - REQ-0001")
        third = ADR.replace("ADR-0001", "ADR-0003").replace("requires: [REQ-0001]\n", "")
        requirement = REQUIREMENT.replace("source:\n", "decisions: [ADR-0003]\nsource:\n")
        self.legacy({"docs/09-decisions/ADR-0002.md": second, "docs/09-decisions/ADR-0003.md": third,
                     "docs/01-goals/requirements/REQ-0001.md": requirement})
        migrate.run(self.root)
        self.assertEqual(self.fm("docs/01-goals/requirements/REQ-0001.md")["decisions"],
                         ["ADR-0003", "ADR-0001", "ADR-0002"])
        self.assertNotIn("requires", self.fm("docs/09-decisions/ADR-0002.md"))
        text = (self.root / "docs/01-goals/requirements/REQ-0001.md").read_text(encoding="utf-8")
        self.assertIn("## REQ-0001 — Something", text)


@req("REQ-0114")
class AcceptanceCriteria(MigrateTest):
    def test_renamed_and_numbered(self):
        self.legacy()
        migrate.run(self.root)
        text = (self.root / "docs/01-goals/stories/US-0001.md").read_text(encoding="utf-8")
        self.assertIn("## Akzeptanzkriterien\n\n| Criterion | Text | Refined by | Gate |\n| --- | --- | --- | --- |\n"
                      "| AC-1 | Kunde bekommt eine Mail. | — |  |\n| AC-2 | Die Mail nennt die Bestellung. | — |  |\n", text)
        self.assertIn("- kein Kriterium, nur ein Beispiel", text)
        self.assertNotIn("AC-3", text)
        self.assertIn("## Notizen\n\n- bleibt wie es ist", text)
        self.assertEqual(self.fm("docs/01-goals/stories/US-0001.md")["id"], "US-0001")

    def test_english_and_already_numbered(self):
        story = STORY + "\n## Acceptance\n\n- AC-1: First.\n- Second.\n"
        self.legacy({"docs/01-goals/stories/US-0001.md": story})
        migrate.run(self.root)
        text = (self.root / "docs/01-goals/stories/US-0001.md").read_text(encoding="utf-8")
        self.assertIn("## Acceptance criteria\n\n| Criterion | Text | Refined by | Gate |\n| --- | --- | --- | --- |\n"
                      "| AC-1 | First. | — |  |\n| AC-2 | Second. | — |  |\n", text)


@req("REQ-0121")
class OldLayout(MigrateTest):
    def old(self):
        files = {".spine/PROFILE.md": None, ".spine/STANDARD.md": None,
                 ".docspine/PROFILE.md": PROFILE, ".docspine/STANDARD.md": STANDARD}
        self.commit(files)

    def test_reported_with_the_skill_to_run(self):
        self.old()
        findings = self.findings({".spine/PROFILE.md": None, ".spine/STANDARD.md": None,
                                  ".docspine/PROFILE.md": PROFILE, ".docspine/STANDARD.md": STANDARD})
        self.assertEqual([(f.code, f.path) for f in findings], [(33, ".docspine/PROFILE.md")])
        self.assertIn("old-layout (error 33)", str(findings[0]))
        self.assertIn("spine-update", str(findings[0]))

    def test_new_layout_is_quiet(self):
        self.assertEqual(self.codes(), [])

    def test_migrate_waits_for_the_move(self):
        self.old()
        code, _, err = self.cli("migrate")
        self.assertEqual(code, 2)
        self.assertIn("spine-update", err)

    def test_readme_of_docspine_still_counts(self):
        old_readme = "<!-- docspine 0.1 · from standard/en/README.md -->\n\n# Documentation\n"
        self.assertEqual(self.codes({"docs/README.md": old_readme}), [])

    def test_dry_run_lists_it_before_the_move(self):
        self.commit({".spine/PROFILE.md": None, ".spine/STANDARD.md": None,
                     ".docspine/PROFILE.md": OLD_PROFILE, ".docspine/STANDARD.md": STANDARD,
                     "docs/09-decisions/ADR-0001.md": ADR})
        code, out, _ = self.cli("migrate", "--dry-run")
        self.assertEqual(code, 0)
        for text in ("would remove the field docspine from the profile",
                     "would add ADR-0001 to decisions of REQ-0001", "would record model 1.0"):
            self.assertIn(text, out)


@req("REQ-0148")
class CriteriaBecomeATable(MigrateTest):
    def migrated(self, criteria: str, extra=None) -> str:
        story = STORY + "\n## Acceptance criteria\n\n" + criteria + "\n\n## Notes\n\nkept\n"
        self.commit(dict({"docs/01-goals/stories/US-0001.md": story}, **(extra or {})))
        migrate.run(self.root)
        return (self.root / "docs/01-goals/stories/US-0001.md").read_text(encoding="utf-8")

    def test_project_on_model_1_0_is_migrated_too(self):
        # 1.0 is not published yet: its steps run again and find the list
        text = self.migrated("- AC-1: Shows up (REQ-0001).")
        self.assertIn("| AC-1 | Shows up. | REQ-0001 |  |", text)
        self.assertIn("## Notes\n\nkept", text)

    def test_requirements_move_into_their_column(self):
        text = self.migrated("- AC-1: Shows up (REQ-0001, `REQ-0002`).\n- AC-2: Is sorted.")
        self.assertIn("| AC-1 | Shows up. | REQ-0001, REQ-0002 |  |", text)
        self.assertIn("| AC-2 | Is sorted. | — |  |", text)

    def test_continuation_line_joins_the_text(self):
        text = self.migrated("- AC-1: Shows up in the list\n  of open orders (REQ-0001).")
        self.assertIn("| AC-1 | Shows up in the list of open orders. | REQ-0001 |  |", text)

    def test_open_question_keeps_its_text(self):
        text = self.migrated("- AC-1: UNKNOWN — open question: does REQ-0001 cover it?")
        self.assertIn("| AC-1 | UNKNOWN — open question: does REQ-0001 cover it? | — |  |", text)

    def test_pipe_is_escaped(self):
        text = self.migrated("- AC-1: Shows a | b.")
        self.assertIn("| AC-1 | Shows a \\| b. | — |  |", text)

    def test_acceptance_column_when_the_spoke_is_installed(self):
        text = self.migrated("- AC-1: Shows up.", {".spine/acceptance/MANIFEST": "acceptance.pyz\n"})
        self.assertIn("| Criterion | Text | Refined by | Gate | Acceptance |", text)

    def test_table_is_left_alone(self):
        self.migrated("- AC-1: Shows up.")
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "migrated")
        self.assertEqual(migrate.plan(self.root), [])

    def test_check_reads_the_same_criteria(self):
        text = self.migrated("- AC-1: Shows up (REQ-0001).\n- AC-2: Is sorted.")
        self.assertEqual(self.codes({"docs/01-goals/stories/US-0001.md": text}), [])
