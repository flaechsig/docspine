"""The journal of where spine did not suffice (US-0057)."""

from __future__ import annotations

import datetime
import subprocess
import unittest

from docspine import journal, modules

from support import ProjectTest, criterion

DAY = datetime.date(2026, 10, 18)


@criterion("US-0057", "AC-4")
class Collects(ProjectTest):
    def test_entries_of_several_sessions_in_one_journal(self):
        journal.add(self.root, "read", ["red check", "STANDARD 8.1", "tests had no level"], DAY)
        journal.add(self.root, "instruction", ["small steps, one story at a time"], DAY)
        found = journal.entries(self.root)
        self.assertEqual(len(found), 2)
        self.assertIn("## 2026-10-18 read · spine", found[0])
        self.assertIn("- trigger: red check", found[0])
        self.assertIn("- before: tests had no level", found[0])
        self.assertIn("- instruction: small steps, one story at a time", found[1])

    def test_not_versioned(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        journal.add(self.root, "instruction", ["write tests, do not change the product code"], DAY)
        status = subprocess.run(["git", "-C", str(self.root), "status", "--porcelain", "--untracked-files=all"],
                                capture_output=True, text=True, check=True).stdout
        self.assertEqual(status, "")

    def test_kept_when_the_spokes_are_set_up_again(self):
        journal.add(self.root, "instruction", ["small steps"], DAY)
        before = (self.root / journal.FILE).read_text(encoding="utf-8")
        modules.setup(self.root, use=["specification"])
        self.assertEqual((self.root / journal.FILE).read_text(encoding="utf-8"), before)


class Entries(ProjectTest):
    def test_unknown_kind_or_missing_text(self):
        with self.assertRaises(journal.JournalError):
            journal.add(self.root, "note", ["x"])
        with self.assertRaises(journal.JournalError):
            journal.add(self.root, "read", ["only a trigger"])
        with self.assertRaises(journal.JournalError):
            journal.add(self.root, "instruction", ["  "])

    def test_empty_journal(self):
        self.assertEqual(journal.entries(self.root), [])


if __name__ == "__main__":
    unittest.main()
