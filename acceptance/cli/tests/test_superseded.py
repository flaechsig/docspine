"""Criteria another story supersedes (hub US-0101) need no acceptance test and no row (US-0014)."""

from __future__ import annotations

from support import criterion
from test_uat import UatTest, fill, story

from accspine import coverage

# US-0003 is released and supersedes US-0001 AC-2 (hub US-0101)
SUPERSEDING = story("US-0003", "Kategorien verwalten", "planned", [("AC-1", "Ich benenne eine Kategorie um.")]) \
    .replace("status: planned", "status: planned\nsupersedes_criteria: [US-0001 AC-2]")


class Superseded(UatTest):
    def setUp(self):
        super().setUp()
        self.write({"docs/01-goals/stories/US-0003.md": SUPERSEDING}, base=False)

    @criterion("US-0014", "AC-1")
    def test_coverage_neither_missing_nor_unknown(self):
        path = self.root / "docs/01-goals/stories/US-0001.md"   # accepted by tests (hub ADR-0056)
        path.write_text(path.read_text(encoding="utf-8").replace("accepted_by_person:", "accepted_by_test:", 1),
                        encoding="utf-8")
        found = [(f.kind, f.where) for f in coverage.run(self.root)]
        self.assertIn(("missing", "US-0001 AC-1"), found)
        self.assertNotIn(("missing", "US-0001 AC-2"), found)
        self.write({"acceptance/tests/US-0001.robot": "*** Test Cases ***\nUS-0001 AC-2: Sortiert\n    No Operation\n"},
                   base=False)
        self.assertFalse([f for f in coverage.run(self.root) if "US-0001 AC-2" in f.where or "US-0001 AC-2" in f.message])

    @criterion("US-0014", "AC-2")
    def test_no_row_and_ready_without_it(self):
        plan = self.plan("--story", "US-0001")
        keys = [c for s in plan["sections"] for r in s["rows"] for c in r["criteria"]]
        self.assertEqual(keys, ["US-0001 AC-1"])
        path = self.protocol("--story", "US-0001")
        fill(path, {"US-0001 AC-1": ("ok", "")})
        self.assertEqual(self.read(path, "--write")["transfer"]["ready"], ["US-0001"])
