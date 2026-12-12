"""Run the tests and write req-results.json (STANDARD.md section 8.1).

Then grade the committed outputs of the skills' example cases and write
evals/req-results.json (ADR-0013).

Each test that carries requirement IDs (see tests/support.py, @req) contributes one result
per ID, and one per acceptance criterion it names (@criterion), as in the hub.
Usage: python3 run_tests.py
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVALS = HERE.parent / "evals"
sys.path[:0] = [str(HERE), str(HERE / "tests")]


class TracingResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.traced = []

    def _trace(self, test, outcome):
        method = getattr(test, getattr(test, "_testMethodName", ""), None)
        reqs = tuple(getattr(type(test), "_reqs", ())) + tuple(getattr(method, "_reqs", ()))
        level = getattr(test, "_level", "component")  # support.level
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
    return (0 if result.wasSuccessful() else 1) | grade_evals()


def grade_evals() -> int:
    """Grade the outputs of the skills' example cases again, without a model (ADR-0013)."""
    if not EVALS.is_dir():  # the published sources come without the example cases (hub ADR-0049)
        print("no evals/: the example cases are not part of these sources, nothing to grade", file=sys.stderr)
        return 0
    sys.path.insert(0, str(EVALS))
    import run_evals

    rows, proof = run_evals.grade(None)
    written = run_evals.write_results(rows, proof)
    if written:
        print(run_evals.report(rows), file=sys.stderr)
        print(f"wrote {written.relative_to(HERE.parent)} ({len(rows)} results)", file=sys.stderr)
    return 1 if any(r["problems"] for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
