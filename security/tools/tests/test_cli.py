"""The command line of security does nothing unexpected (REQ-0011, REQ-0012)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from support import level, req

REPO = Path(__file__).resolve().parents[2]
SEC_OPEN = "---\nid: SEC-0001\nstatus: open\n---\n"


@level("system")  # runs the command line in a project
class Project(unittest.TestCase):
    """A Git project with security installed as .spine/security/security.py."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tool = self.root / ".spine" / "security"
        tool.mkdir(parents=True)
        for name in ("security.py", "STANDARD.md", "finding-template.md"):
            shutil.copy(REPO / "tool" / name, tool / name)
        self.git("init", "-q", "-b", "main")
        (self.root / "README.md").write_text("x\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "start")

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, text=True).stdout

    def security(self, *args, stdin=subprocess.DEVNULL):
        return subprocess.run([sys.executable, "-I", ".spine/security/security.py", *args], cwd=self.root,
                              stdin=stdin, capture_output=True, text=True, timeout=10)

    def hook(self):
        return Path(self.git("rev-parse", "--git-path", "hooks").strip(), "pre-push")


@req("REQ-0011")
class PrePushWithoutHook(Project):
    def test_open_pipe_does_not_hang_and_head_is_checked(self):
        risks = self.root / "docs" / "11-risks"
        risks.mkdir(parents=True)
        (risks / "SEC-0001.md").write_text(SEC_OPEN, encoding="utf-8")
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "risk")
        read, write = os.pipe()  # a pipe that stays open, as in the shell of an agent
        try:
            result = self.security("pre-push", stdin=read)
        finally:
            os.close(read)
            os.close(write)
        self.assertEqual(result.returncode, 1)
        self.assertIn("SEC-0001", result.stderr)

    def test_as_hook_it_reads_the_refs_from_git(self):
        head = self.git("rev-parse", "HEAD").strip()
        result = subprocess.run([sys.executable, "-I", ".spine/security/security.py", "pre-push", "origin", "url"],
                                cwd=self.root, input=f"refs/heads/main {head} refs/heads/main {'0' * 40}\n",
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0)


@req("REQ-0012")
class UnexpectedArguments(Project):
    def test_help_after_a_command_changes_nothing(self):
        for args in (("install-hook", "--help"), ("install-hook", "-h"), ("--help",)):
            with self.subTest(args=args):
                result = self.security(*args)
                self.assertEqual(result.returncode, 0)
                self.assertIn("Commands:", result.stdout)
                self.assertFalse((self.root / self.hook()).exists())

    def test_unknown_command_or_extra_arguments(self):
        for args in (("instal-hook",), ("install-hook", "now"), ("check", "x"), ("pre-push", "origin")):
            with self.subTest(args=args):
                result = self.security(*args)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Commands:", result.stdout)
                self.assertFalse((self.root / self.hook()).exists())
                self.assertFalse((self.root / "security-review").exists())

    def test_the_commands_still_work(self):
        self.assertEqual(self.security("new", "F-01", "A", "title").returncode, 0)
        self.assertEqual(self.security("check").returncode, 0)
        self.assertEqual(self.security("install-hook").returncode, 0)
        self.assertTrue((self.root / self.hook()).exists())
