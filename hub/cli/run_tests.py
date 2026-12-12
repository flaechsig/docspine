"""Run the tests and write req-results.json (STANDARD.md section 8.1).

Each test that carries requirement IDs (see tests/support.py, @req) contributes one result
per ID, and one per acceptance criterion it names (@criterion). A test that builds a whole project and runs the checker on it (support.ProjectTest) is at
level system, every other one at level component, unless the class names its level
(support.level) (ADR-0043, docs/08-concepts).
Usage: python3 run_tests.py
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "tests")]


class TracingResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.traced = []

    def _trace(self, test, outcome):
        method = getattr(test, getattr(test, "_testMethodName", ""), None)
        reqs = tuple(getattr(type(test), "_reqs", ())) + tuple(getattr(method, "_reqs", ()))
        from support import ProjectTest
        level = getattr(test, "_level", None) or ("system" if isinstance(test, ProjectTest) else "component")
        for req in dict.fromkeys(reqs):
            story, _, criterion = req.partition(" ")
            if criterion:  # an acceptance criterion, "US-NNNN AC-n" (support.criterion)
                self.traced.append({"story": story, "criterion": criterion, "result": outcome,
                                    "test": test.id(), "level": level})
            else:
                self.traced.append({"req": req, "result": outcome, "test": test.id(), "level": level})

    def addSuccess(self, test):
        super().addSuccess(test)
        self._trace(test, "passed")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._trace(test, "failed")

    def addError(self, test, err):
        super().addError(test, err)
        self._trace(test, "failed")

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._trace(test, "skipped")


def main() -> int:
    suite = unittest.defaultTestLoader.discover(str(HERE / "tests"), top_level_dir=str(HERE / "tests"))
    runner = unittest.TextTestRunner(resultclass=TracingResult, verbosity=1)
    result = runner.run(suite)
    out = HERE / "req-results.json"
    out.write_text(json.dumps({"results": result.traced}, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(HERE)} ({len(result.traced)} results)", file=sys.stderr)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
