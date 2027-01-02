"""Test helpers: requirement tags and a small project builder."""

from __future__ import annotations

import os
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path
from typing import Dict, Optional

from docspine import check, project, render


def req(*ids: str):
    """Tag a test method or class with the requirement IDs it proves."""
    def mark(obj):
        obj._reqs = tuple(getattr(obj, "_reqs", ())) + ids
        return obj
    return mark


def criterion(story: str, *criteria: str):
    """Tag a test method or class with the acceptance criteria of a story it proves."""
    return req(*(f"{story} {c}" for c in criteria))


def level(name: str):
    """The test level of a test class where it is not the default of run_tests.py (ADR-0043)."""
    def mark(cls):
        cls._level = name
        return cls
    return mark


PROFILE = """\
---
language: en
model: "1.0"
sources:
  - RFC 6749
---
"""
EPIC = """\
---
id: E-CORE
title: Core
---

# E-CORE

<!-- generated:stories -->
<!-- /generated -->
"""
STORY = """\
---
id: US-0001
title: First story
epic: E-CORE
requirements: [REQ-0001]
status: open
---

As a user I want something so that it helps.
"""
REQUIREMENT = """\
---
id: REQ-0001
statement: The system shall do something.
obligation: MUST
status: planned
source:
rationale: >-
  Because.
---

## REQ-0001 — Something
"""

README = "<!-- spine 0.1 · from standard/en/README.md -->\n\n# Documentation\n"

STANDARD = "<!-- spine 0.1 · source: standard/en/STANDARD.md -->\n\n# docspine Standard\n"

VALID = {
    "docs/README.md": README,
    ".spine/STANDARD.md": STANDARD,
    ".spine/PROFILE.md": PROFILE,
    "docs/01-goals/epics/E-CORE.md": EPIC,
    "docs/01-goals/stories/US-0001.md": STORY,
    "docs/01-goals/requirements/REQ-0001.md": REQUIREMENT,
}


class ProjectTest(unittest.TestCase):
    """Builds a temporary project from VALID plus overrides."""

    git = True  # a project is a Git repository (STANDARD 2.6); a test may switch it off
    subfolder = ""  # the folder of the project in its repository, for a module of a monorepo (US-0076)

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / self.subfolder
        self.root.mkdir(parents=True, exist_ok=True)
        if self.git:
            self.run_git("init", "-q", "-b", "main", self._tmp.name)

    def run_git(self, *args: str) -> str:
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.org",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.org")
        return subprocess.run(["git", *args], cwd=self.root, env=env, check=True,
                              capture_output=True, text=True).stdout

    def commit(self, files: Dict[str, Optional[str]] = None, message: str = "state") -> None:
        """Write the files (VALID plus overrides) and commit them on the current branch."""
        self.write(files or {})
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", message)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, files: Dict[str, Optional[str]], base: bool = True) -> Path:
        content = dict(VALID) if base else {}
        content.update(files)
        for rel, text in content.items():
            if text is None:
                continue
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(text), encoding="utf-8")
        return self.root

    def findings(self, files: Dict[str, Optional[str]] = None, base: bool = True, rendered: bool = True):
        """Check the project. Like the real workflow, render runs first unless rendered=False."""
        self.write(files or {}, base)
        if rendered:
            render.run(project.load(self.root))
        return check.run(project.load(self.root))

    def codes(self, files: Dict[str, Optional[str]] = None, base: bool = True, rendered: bool = True):
        return sorted({f.code for f in self.findings(files, base, rendered)})


def replace(text: str, old: str, new: str) -> str:
    assert old in text, old
    return text.replace(old, new)
