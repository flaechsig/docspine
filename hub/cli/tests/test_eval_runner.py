"""The runner of the example cases (ADR-0033): what grade does with the stored proof."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import contextlib
import io
import json

from support import level, req

RUNNER = Path(__file__).resolve().parents[2] / "evals" / "run_evals.py"
if not RUNNER.is_file():  # the published sources come without the example cases (ADR-0049)
    raise unittest.SkipTest("no evals/run_evals.py: the example cases are not part of these sources")


def load_runner():
    spec = importlib.util.spec_from_file_location("run_evals_under_test", RUNNER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@req("REQ-0116")
class StoredProof(unittest.TestCase):
    def setUp(self):
        self.runner = load_runner()
        self._tmp = tempfile.TemporaryDirectory()
        self.results = Path(self._tmp.name) / "req-results.json"
        self.results.write_text('{"results": "stored proof"}\n', encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def test_short_run_leaves_it_unchanged(self):
        with mock.patch.object(self.runner, "RESULTS", self.results):
            self.assertIsNone(self.runner.write_results([], proof=False))
        self.assertEqual(self.results.read_text(encoding="utf-8"), '{"results": "stored proof"}\n')

    def test_complete_proof_replaces_it(self):
        with mock.patch.object(self.runner, "RESULTS", self.results):
            self.assertEqual(self.runner.write_results([], proof=True), self.results)
        self.assertNotIn("stored proof", self.results.read_text(encoding="utf-8"))


@req("REQ-0116")
@level("system")  # runs grade on the command line of the runner
class StoredProofOnTheCommandLine(unittest.TestCase):
    def test_grade_of_a_short_run_leaves_it_unchanged(self):
        runner = load_runner()
        with tempfile.TemporaryDirectory() as tmp:
            stored = Path(tmp) / "req-results.json"
            stored.write_text('{"results": "stored proof"}\n', encoding="utf-8")
            work = Path(tmp) / "work"
            work.mkdir()
            (work / runner.STATE).write_text(json.dumps({"runs": 1, "cases": ["no-such-case"]}), encoding="utf-8")
            err = io.StringIO()
            with mock.patch.object(runner, "RESULTS", stored), contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                self.assertEqual(runner.main(["grade", "--dir", str(work)]), 0)
            self.assertEqual(stored.read_text(encoding="utf-8"), '{"results": "stored proof"}\n')
            self.assertIn("stored proof left as it is", err.getvalue())


class CriterionChecks(unittest.TestCase):
    """A check that proves an acceptance criterion writes it as one (US-0052)."""

    def test_criterion_and_requirement(self):
        runner = load_runner()
        rows = [{"req": "US-0052 AC-4", "check": "a", "case": "spine-init/neu", "target": False, "runs": 3, "problems": {}},
                {"req": "REQ-0088", "check": "b", "case": "spine-adopt/x", "target": False, "runs": 3, "problems": {"1": ["x"]}}]
        out = runner.results(rows)["results"]
        self.assertEqual(out[0], {"story": "US-0052", "criterion": "AC-4", "result": "passed",
                                  "test": "evals/spine-init/neu: a", "level": "system"})
        self.assertEqual(out[1]["req"], "REQ-0088")
        self.assertEqual(out[1]["result"], "failed")
