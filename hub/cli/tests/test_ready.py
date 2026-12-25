"""ready says whether the branch is ready to be merged, and why not (hub US-0088)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import time
from pathlib import Path

from support import PROFILE, ProjectTest, criterion
from test_assumptions import ON, story
from test_criteria import STORY_PATH

from docspine.__main__ import main

ROOT = Path(__file__).resolve().parents[3]
RESULTS = json.dumps({"results": []})  # a test run that proves nothing listed: no error either way


class ReadyCase(ProjectTest):
    def setUp(self):
        super().setUp()
        self.commit({".gitignore": "req-results.json\n", "src/app.py": "print('v1')\n"})
        self.cli("render", "--without-tests")
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "rendered")
        self.run_git("switch", "-q", "-c", "feat/x")
        self.tests_ran()

    def tests_ran(self) -> None:
        (self.root / "req-results.json").write_text(RESULTS, encoding="utf-8")
        later = time.time() + 5
        os.utime(self.root / "req-results.json", (later, later))

    def cli(self, *argv: str):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = main(["--root", str(self.root), *argv])
        return code, out.getvalue()

    def change(self, rel: str, text: str, message: str = "change") -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", message)

    def keys(self, out: str) -> list:
        return [line[2:].split(":")[0] for line in out.splitlines() if line.startswith("- ")]


class Ready(ReadyCase):
    @criterion("US-0088", "AC-1")
    def test_ready(self):
        code, out = self.cli("ready")
        self.assertEqual((code, out.strip()), (0, "ready"))

    @criterion("US-0088", "AC-2")
    def test_on_the_main_branch(self):
        self.run_git("switch", "-q", "main")
        code, out = self.cli("ready")
        self.assertEqual(code, 1)
        self.assertEqual(out.splitlines()[0], "not ready")
        self.assertIn("main-branch", self.keys(out))

    @criterion("US-0088", "AC-2")
    def test_uncommitted(self):
        (self.root / "src/new.py").write_text("x = 1\n", encoding="utf-8")
        self.assertEqual(self.keys(self.cli("ready")[1]), ["uncommitted"])

    @criterion("US-0088", "AC-2")
    def test_main_not_merged(self):
        self.run_git("switch", "-q", "main")
        self.change("src/other.py", "y = 2\n")
        self.run_git("switch", "-q", "feat/x")
        self.tests_ran()
        self.assertEqual(self.keys(self.cli("ready")[1]), ["main-not-merged"])

    @criterion("US-0088", "AC-2")
    def test_no_and_stale_results(self):
        (self.root / "req-results.json").unlink()
        self.assertEqual(self.keys(self.cli("ready")[1]), ["no-results"])
        self.tests_ran()
        then = time.time() - 3600
        os.utime(self.root / "req-results.json", (then, then))
        self.change("src/app.py", "print('v2')\n")
        self.assertEqual(self.keys(self.cli("ready")[1]), ["stale-results"])

    @criterion("US-0088", "AC-2")
    def test_check_error(self):
        self.change("docs/01-goals/stories/US-0001.md",
                    (self.root / STORY_PATH).read_text(encoding="utf-8").replace("epic: E-CORE", "epic: E-NONE"))
        code, out = self.cli("ready")
        self.assertEqual(code, 1)
        self.assertIn("check", self.keys(out))
        self.assertIn("error(s): ", out)

    @criterion("US-0088", "AC-3")
    def test_main_changed_only_docs(self):
        self.run_git("switch", "-q", "main")
        self.change("docs/notes.md", "# Notes\n")
        self.run_git("switch", "-q", "feat/x")
        for path in self.root.rglob("*"):  # the code, then the tests, then the merge
            if path.is_file() and ".git" not in path.parts:
                ago = 60 if path.name == "req-results.json" else 120
                os.utime(path, (time.time() - ago, time.time() - ago))
        self.run_git("merge", "-q", "--no-ff", "--no-edit", "main")
        code, out = self.cli("ready")
        self.assertEqual((code, out.strip()), (0, "ready"))

    @criterion("US-0088", "AC-4")
    def test_open_assumptions(self):
        self.change(".spine/PROFILE.md", ON)
        self.change(STORY_PATH, story("- AC-2 (build, open): Newest first.").replace("status: in-progress", "status: open"))
        self.cli("render", "--without-tests")
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "rendered")
        self.tests_ran()
        code, out = self.cli("ready")
        self.assertEqual(self.keys(out), ["open-assumptions"], out)
        self.assertIn("US-0001 AC-2: Newest first.", out)

    @criterion("US-0088", "AC-5")
    def test_verdicts_of_an_acceptance_are_no_test_run(self):
        self.write({"acceptance/runs/req-results.json": RESULTS}, base=False)
        self.assertEqual(self.cli("ready")[0], 0)
        (self.root / "req-results.json").unlink()
        self.assertEqual(self.keys(self.cli("ready")[1]), ["no-results"])

    @criterion("US-0088", "AC-4")
    def test_help_and_standard(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            main(["--help"])
        self.assertIn("ready", out.getvalue())
        text = " ".join((ROOT / "hub/standard/en/STANDARD.md").read_text(encoding="utf-8").split())
        self.assertIn("`ready` — says whether the current branch is ready to be merged", text)
