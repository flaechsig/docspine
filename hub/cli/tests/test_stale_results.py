"""A hint when the test results are older than the working tree (US-0078)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import time

from support import REQUIREMENT, STORY, ProjectTest, criterion, replace

from docspine.__main__ import main

RESULTS = json.dumps({"results": [{"req": "REQ-0001", "result": "passed", "test": "t"}]})
IMPLEMENTED = replace(REQUIREMENT, "status: planned", "status: implemented\nevidence: [src/app.py]")
VERIFIED = replace(STORY, "status: open", "status: verified")


class StaleResults(ProjectTest):
    def setUp(self):
        super().setUp()
        self.commit({"src/app.py": "print('v1')\n", "req-results.json": RESULTS,
                     "docs/01-goals/requirements/REQ-0001.md": IMPLEMENTED,
                     "docs/01-goals/stories/US-0001.md": VERIFIED})
        self.age("req-results.json", 3600)
        self.age("src/app.py", 7200)
        self.cli("render")

    def age(self, rel: str, seconds: int) -> None:
        then = time.time() - seconds
        os.utime(self.root / rel, (then, then))

    def cli(self, *argv: str):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--root", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()

    def hints(self, command: str) -> list:
        return [l for l in self.cli(command)[1].splitlines() if "test results are older" in l]

    def switch_code(self):
        """As after switching to a branch with other code: the source is newer than the results."""
        (self.root / "src/app.py").write_text("print('v2')\n", encoding="utf-8")

    @criterion("US-0078", "AC-1")
    def test_check_names_both_times_and_the_file(self):
        self.switch_code()
        code, out, _ = self.cli("check")
        hint = next(l for l in out.splitlines() if "test results are older" in l)
        self.assertTrue(hint.startswith("warning: "))
        self.assertIn("src/app.py was changed", hint)
        self.assertIn("run the tests again", hint)
        self.assertEqual(len([w for w in hint.split() if w.count("-") == 2 and w[:2] == "20"]), 2, hint)
        self.assertEqual(code, 0)  # a hint, not an error

    @criterion("US-0078", "AC-1")
    def test_docs_and_configuration_do_not_count(self):
        for rel in ("docs/01-goals/stories/US-0001.md", ".spine/PROFILE.md"):
            path = self.root / rel
            path.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
        self.assertEqual(self.hints("check"), [])

    @criterion("US-0078", "AC-1")
    def test_ignored_files_do_not_count(self):
        self.write({".gitignore": "build/\n", "build/out.bin": "x"})
        self.age(".gitignore", 7200)
        self.assertEqual(self.hints("check"), [])

    @criterion("US-0078", "AC-2")
    def test_render_gives_the_same_hint(self):
        self.switch_code()
        self.assertEqual(self.hints("render"), self.hints("check"))
        self.assertEqual(len(self.hints("render")), 1)

    @criterion("US-0078", "AC-3")
    def test_before_error_34(self):
        story = VERIFIED + "\n## Acceptance criteria\n\n| Criterion | Text | Refined by |\n| --- | --- | --- |\n| AC-1 | Shows up. | — |\n"
        self.write({"docs/01-goals/stories/US-0001.md": story})
        self.cli("render")
        self.switch_code()
        code, out, _ = self.cli("check")
        lines = out.splitlines()
        hint = next(i for i, l in enumerate(lines) if "test results are older" in l)
        error = next(i for i, l in enumerate(lines) if "(error 34)" in l)
        self.assertLess(hint, error)
        self.assertEqual(code, 1)

    @criterion("US-0078", "AC-4")
    def test_not_after_running_the_tests(self):
        self.switch_code()
        (self.root / "req-results.json").write_text(RESULTS, encoding="utf-8")  # the tests ran
        self.assertEqual(self.hints("check"), [])
        self.assertEqual(self.hints("render"), [])

    @criterion("US-0078", "AC-4")
    def test_not_after_the_commit_of_the_build(self):
        self.switch_code()
        (self.root / "req-results.json").write_text(RESULTS, encoding="utf-8")
        self.cli("render")
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "build")
        self.assertEqual(self.hints("check"), [])

    def test_without_results_no_hint(self):
        (self.root / "req-results.json").unlink()
        self.assertEqual(self.hints("check"), [])

    def verdict(self) -> None:
        """What uat-record leaves behind: a protocol and, newest of all, the verdicts."""
        self.write({"acceptance/protocols/2026-01-01-acceptance-US-0001.md": "# Acceptance\n",
                    "acceptance/runs/req-results.json": json.dumps({"results": [
                        {"story": "US-0001", "result": "passed", "level": "acceptance", "execution": "manual",
                         "test": "local: acceptance/protocols/2026-01-01-acceptance-US-0001.md"}]})}, base=False)

    @criterion("US-0078", "AC-5")
    def test_a_verdict_does_not_hide_stale_results(self):
        self.switch_code()
        before = self.hints("check")
        self.assertEqual(len(before), 1)
        self.verdict()
        self.assertEqual(self.hints("check"), before)
        self.assertEqual(self.hints("render"), before)

    @criterion("US-0078", "AC-5")
    def test_a_verdict_makes_fresh_results_not_stale(self):
        self.verdict()
        self.assertEqual(self.hints("check"), [])

    @criterion("US-0078", "AC-5")
    def test_verdicts_alone_still_count(self):
        (self.root / "req-results.json").unlink()
        self.verdict()
        self.switch_code()
        self.age("acceptance/runs/req-results.json", 3600)
        self.assertEqual(len(self.hints("check")), 1)
