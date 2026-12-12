"""Every requirement of the spoke is proven in the spoke (REQ-0007)."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from support import level, req

MODULE = Path(__file__).resolve().parents[2]
FROM_ELSEWHERE = re.compile(r"\.\./(hub|specification|implementation|security|acceptance)/")


@req("REQ-0007")
@level("system")  # reads the whole module
class OwnProofs(unittest.TestCase):
    def test_runner_of_its_own(self):
        self.assertTrue((MODULE / "tools/run_tests.py").is_file())

    def test_no_requirement_rests_on_tests_of_another_module(self):
        hits = []
        for path in sorted((MODULE / "docs/01-goals/requirements").glob("REQ-*.md")):
            front = path.read_text(encoding="utf-8").split("\n---", 1)[0]
            if FROM_ELSEWHERE.search(front):
                hits.append(path.name)
        self.assertEqual(hits, [])
