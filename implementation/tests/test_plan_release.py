"""What a project gets to read about the release as the approval of the build plan (US-0057,
specification ADR-0041): METHOD and CHANGELOG as the delivery of the hub installs them."""

from __future__ import annotations

import re
import unittest

from support import criterion, level
from test_delivery import Delivery


def _section(text: str, start: str, end: str) -> str:
    return " ".join(text[text.index(start):text.index(end, text.index(start))].split())


@level("system")  # builds the delivery and reads what a project gets
@criterion("US-0057", "AC-4")
class PlanRelease(Delivery):
    def setUp(self):
        self.method = (self.root / ".spine/specification/METHOD.md").read_text(encoding="utf-8")

    def test_method_names_the_release_as_approval(self):
        text = _section(self.method, "### 3.4 ", "**Granularity.**")
        self.assertIn("`build_assumptions: true`, the release is also the approval of the build plan", text)

    def test_method_describes_both_ways(self):
        text = _section(self.method, "**The plan of a build.**", "### 8.3 ")
        self.assertIn("By default it then waits for the approval of the person", text)
        self.assertIn("goes on in the same run", text)
        self.assertIn("prerequisite is neither `verified` nor `validated`", text)

    def test_changelog_says_what_changes_with_the_switch(self):
        text = " ".join((self.root / ".spine/CHANGELOG.md").read_text(encoding="utf-8").split())
        entry = re.search(r"- \*\*With assumptions, the release approves the build plan\*\*.*?(?= - \*\*| ## )", text)
        self.assertIsNotNone(entry)
        self.assertIn("you are no longer asked at the plan", entry.group(0))
        self.assertIn("Without the switch nothing changes", entry.group(0))


if __name__ == "__main__":
    unittest.main()
