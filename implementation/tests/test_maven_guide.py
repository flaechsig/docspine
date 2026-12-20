"""The guide for Maven and JUnit 5 for older Surefire versions (US-0044)."""

from __future__ import annotations

import unittest
from pathlib import Path

from support import criterion, level

GUIDE = Path(__file__).resolve().parents[1] / "integrations/maven-junit5.md"


@level("system")  # reads the guide as it is delivered
class Guide(unittest.TestCase):
    def setUp(self):
        self.text = GUIDE.read_text(encoding="utf-8")


@criterion("US-0044", "AC-1")
class FromWhichVersion(Guide):
    def test_names_the_version_for_both_plugins(self):
        self.assertIn("The reporter exists from Surefire and Failsafe 3.0.0-M4 on", self.text)
        self.assertIn("write only the method name into the report", self.text)


@criterion("US-0044", "AC-2")
class OlderVersions(Guide):
    def test_ids_in_the_method_name(self):
        self.assertIn("**With Surefire or Failsafe before 3.0.0-M4.**", self.text)
        self.assertIn("`US_0012_AC3_rejectsEmptyCart()` proves criterion AC-3 of US-0012", self.text)
        self.assertIn("`REQ_0012_rejectsEmptyCart()` counts for REQ-0012", self.text)


if __name__ == "__main__":
    unittest.main()


@criterion("US-0054", "AC-2")
class MeasureWithTheFlightRecorder(Guide):
    def test_records_a_test_run(self):
        self.assertIn("## Measuring a slow or flaky test", self.text)
        self.assertIn("-XX:StartFlightRecording=filename=target/jfr/test.jfr", self.text)

    def test_reads_the_recording(self):
        for command in ("jfr summary", "jfr view", "jfr print"):
            self.assertIn(command, self.text)

    def test_recordings_are_not_committed(self):
        self.assertIn("Recordings are not committed", self.text)
