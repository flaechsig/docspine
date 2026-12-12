"""What the hub delivers of implementation into a project (hub ADR-0038; REQ-0088, REQ-0093).

implementation has no build of its own: the hub delivers it together with every spoke (hub
ADR-0044, REQ-0159). The tests install the delivery of hub/cli/build.py into a project, where
implementation is in use by default, as the installation line does.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from support import level, req

HUB = Path(__file__).resolve().parents[2] / "hub"
sys.path.insert(0, str(HUB / "cli"))
import build  # noqa: E402

from docspine import frontmatter, spokes  # noqa: E402


@level("system")  # builds the delivery and reads what a project gets
class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls._tmp.name) / "projekt"
        cls.root.mkdir()
        build.install(cls.root)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()


@req("REQ-0093")
class Manifest(Delivery):
    def test_registered_with_its_write_scope(self):
        [spoke] = spokes.load(self.root)
        self.assertEqual(spoke.name, "implementation")
        self.assertTrue(spokes.accepts(spoke.model, "1.0"))
        self.assertEqual(spoke.writes["status"]["requirement"], ["implemented"])
        self.assertEqual(spoke.writes["status"]["story"], ["in-progress", "verified"])
        self.assertIn("evidence", spoke.writes["fields"]["requirement"])
        self.assertEqual(spoke.writes["create"], {"adr": ["ADR"]})


@req("REQ-0088")
class IntegrationAxes(Delivery):
    def test_three_axes_in_front_matter_and_sections(self):
        folder = self.root / ".agents/skills/spine-build-connect/integrations"
        files = [p for p in folder.glob("*.md") if p.name != "README.md"]
        self.assertTrue(files)
        for path in files:
            data, body = frontmatter.parse(path.read_text(encoding="utf-8"))
            for key in ("language", "build_tool", "test_framework"):
                self.assertTrue(data.get(key), f"{path.name}: {key}")
            for axis, key in (("Test framework", "test_framework"), ("Build tool", "build_tool"), ("Language", "language")):
                self.assertIn(f"\n## {axis}: {data[key]}\n", body, f"{path.name}: section {axis}")
