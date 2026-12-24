"""Test helpers: requirement tags and a small product project with docs and acceptance tests."""

from __future__ import annotations

import datetime as dt
import os
import tempfile
import textwrap
import unittest
from pathlib import Path
from typing import Dict, Optional

# accspine reads the acceptance criteria through the docspine checker (ADR-0020); in this
# repository that is the hub, not a .spine/spine.pyz in each test project
os.environ.setdefault("ACCSPINE_DOCSPINE_CLI", str(Path(__file__).resolve().parents[3] / "hub" / "cli"))


def level(name: str):
    """The test level of a test class; without it a test is at level component (hub ADR-0043)."""
    def mark(cls):
        cls._level = name
        return cls
    return mark


def req(*ids: str):
    """Tag a test method or class with the requirement IDs it proves."""
    def mark(obj):
        obj._reqs = tuple(getattr(obj, "_reqs", ())) + ids
        return obj
    return mark


def criterion(story: str, *criteria: str):
    """Tag a test method or class with the acceptance criteria of a story it proves (as in the hub)."""
    return req(*(f"{story} {c}" for c in criteria))


PROFILE = "---\nlanguage: de\n---\n"
STORY = """\
---
id: US-0017
title: Freigabe
epic: E-X
requirements: []
status: open
accepted_by_test: [AC-1, AC-2]
---

Als Reviewer möchte ich freigeben.

## Akzeptanzkriterien

- AC-1: Eingereicht sichtbar (REQ-0013).
- AC-2: Render kennt sie nicht (REQ-0013).
- AC-3: UNKNOWN — offene Frage: produktiv?
"""
TESTS = """\
*** Settings ***
Resource          ../keywords/freigabe.resource

*** Test Cases ***
US-0017 AC-1: Eingereicht sichtbar
    Die Workbench zeigt die Vorlage im Status    SUBMITTED

US-0017 AC-2: Render kennt sie nicht
    [Tags]    braucht:ausfall-render
    Render kennt die Vorlage nicht
"""
ENVIRONMENT = """\
UMGEBUNG = "lokal"
STUDIO_URL = "http://127.0.0.1:18080"
FAEHIGKEITEN = {"ausfall-render": ("start", "stop")}
"""

BASE = {
    ".spine/PROFILE.md": PROFILE,
    "docs/01-goals/stories/US-0017.md": STORY,
    "acceptance/tests/US-0017.robot": TESTS,
    "acceptance/umgebungen/lokal.py": ENVIRONMENT,
}

NOW = dt.datetime(2026, 10, 10, 9, 43)


def junit(cases: Dict[str, str], version: Optional[str] = "abc1234", environment: Optional[str] = "lokal",
          foreign: Optional[str] = "Studio 3.2") -> str:
    """JUnit XML as Robot Framework writes it: properties from --metadata, one testcase per name."""
    props = f'<property name="Fremdsystem" value="{foreign}"/>' if foreign is not None else ""
    if version is not None:
        props += f'<property name="Versionsstand" value="{version}"/>'
    if environment is not None:
        props += f'<property name="Umgebung" value="{environment}"/>'
    body = []
    for name, status in cases.items():
        inner = {"failed": "<failure message='x'/>", "skipped": "<skipped/>"}.get(status, "")
        body.append(f'<testcase classname="Tests.US-0017" name="{name}">{inner}</testcase>')
    return (f'<?xml version="1.0"?><testsuite name="Tests"><properties>{props}</properties>'
            + "".join(body) + "</testsuite>")


@level("system")  # builds a product project and runs a command of the tool on it
class ProjectTest(unittest.TestCase):
    """Builds a temporary product project from BASE plus overrides."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, files: Dict[str, Optional[str]] = None, base: bool = True) -> Path:
        content = dict(BASE) if base else {}
        content.update(files or {})
        for rel, text in content.items():
            path = self.root / rel
            if text is None:
                if path.exists():
                    path.unlink()
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(text), encoding="utf-8")
        return self.root

    def results(self, name: str, text: str) -> Path:
        path = self.root / "out" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path
