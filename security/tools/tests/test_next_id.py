"""The next free finding number across branches and working trees (US-0022)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from support import level, req
from test_cli import Project

FINDING = "---\nid: {fid}\ntitle: t\n---\n"


@req("US-0022 AC-1")
class NextId(Project):
    def finding(self, fid: str, root: Path = None) -> None:
        folder = (root or self.root) / "security-review"
        folder.mkdir(exist_ok=True)
        (folder / f"{fid}.md").write_text(FINDING.format(fid=fid), encoding="utf-8")

    def next_id(self, *args) -> str:
        run = self.security("next-id", *args)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        return run.stdout.strip()

    def commit(self, message: str = "state") -> None:
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", message)

    def test_without_findings(self):
        self.assertEqual(self.next_id(), "F-01")

    def test_after_the_highest_here(self):
        self.finding("F-01")
        self.finding("F-07")
        self.assertEqual(self.next_id(), "F-08")

    def test_keeps_the_width_in_use(self):
        self.finding("F-0012")
        self.assertEqual(self.next_id(), "F-0013")

    def test_reserved_on_another_branch(self):
        self.git("switch", "-q", "-c", "scan/other")
        self.finding("F-04")
        self.commit()
        self.git("switch", "-q", "main")
        self.assertEqual(self.next_id(), "F-05")

    def test_uncommitted_in_another_working_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            other = Path(tmp) / "other"
            self.git("worktree", "add", "-q", "-b", "scan/other", str(other))
            self.finding("F-09", other)
            self.assertEqual(self.next_id(), "F-10")

    def test_black_box_prefix(self):
        self.finding("F-03")
        self.finding("BB-02")
        self.assertEqual(self.next_id("BB"), "BB-03")

    def test_unknown_prefix(self):
        run = self.security("next-id", "SEC")
        self.assertEqual(run.returncode, 2)


@req("US-0022 AC-2")
@level("system")  # reads the skills of the module
class SkillsTakeTheNumberFromTheTool(unittest.TestCase):
    """Every skill that creates a finding takes its number from next-id, never from the files."""

    def test_scan_and_triage(self):
        skills = Path(__file__).resolve().parents[2] / "skills"
        for name in ("spine-sec-scan", "spine-sec-triage"):
            text = (skills / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("security.py next-id", text, name)
            for line in text.splitlines():
                if "security.py new F-NN" in line:
                    window = text[text.index(line) - 200:text.index(line) + len(line) + 120]
                    self.assertIn("next-id", window, f"{name}: {line.strip()}")
