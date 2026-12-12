"""Where security is downloaded from: with spine, from its one branch (hub ADR-0044, ADR-0049, REQ-0015)."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from support import level, req

REPO = Path(__file__).resolve().parents[2]
HUB = REPO.parent / "hub"
sys.path[:0] = [str(REPO / "tools"), str(REPO / "tool"), str(HUB / "cli")]
import build  # noqa: E402  (security's part of the delivery)
import security  # noqa: E402

OLD_REPO = re.compile(r"flaechsig/secspine\b")
OWN_BRANCH = re.compile(r"dist-security|security/v\d")


def _hub_build():
    import importlib.util
    spec = importlib.util.spec_from_file_location("hub_build", HUB / "cli" / "build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@req("REQ-0015")
@level("system")  # installs spine with security in use and runs security.py on the command line
class DownloadWithSpine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.project = Path(cls._tmp.name) / "projekt"
        cls.project.mkdir()
        _hub_build().install(cls.project, use=["specification", "implementation", "security"])

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_address_from_the_constant_of_spine(self):
        from docspine import version
        self.assertIs(security.spine_version(), version)
        for name in ("REPOSITORY", "BRANCH", "TAG", "INSTALL", "REMOTE_VERSION_URL"):
            self.assertFalse(hasattr(security, name), f"security has a constant {name} of its own")
        self.assertFalse(hasattr(build, "commit_dist") or hasattr(build, "BRANCH"))

    def test_version_names_the_line_of_spine(self):
        """security.py version in a project: the newest version and the installation line come from
        spine, not from a branch of security (a changelog in a file stands in for the download)."""
        with tempfile.TemporaryDirectory() as tmp:
            changelog = Path(tmp) / "CHANGELOG.md"
            changelog.write_text("# Changelog\n\n## 99.0\n\n- newer\n", encoding="utf-8")
            env = dict(os.environ, DOCSPINE_CHANGELOG_URL=changelog.as_uri(), XDG_CACHE_HOME=tmp)
            run = subprocess.run([sys.executable, "-I", ".spine/security/security.py", "version"],
                                 cwd=self.project, capture_output=True, text=True, env=env)
        self.assertEqual(run.returncode, 0, run.stderr)
        from docspine import version
        self.assertIn("spine 99.0 is available", run.stdout)
        self.assertIn(version.INSTALL, run.stdout)
        self.assertNotRegex(run.stdout, OWN_BRANCH)

    def test_nothing_delivered_names_secspine_or_an_own_branch(self):
        hits = []
        for path in (self.project / ".spine/security").rglob("*"):
            if path.is_file() and path.name != "CHANGELOG.md":  # the changelog is history
                text = path.read_text(encoding="utf-8", errors="replace")
                if OLD_REPO.search(text) or OWN_BRANCH.search(text):
                    hits.append(path.relative_to(self.project).as_posix())
        self.assertEqual(hits, [])

    def test_readme_names_the_line_of_spine(self):
        from docspine import version
        text = (REPO / "README.md").read_text(encoding="utf-8")
        self.assertIn(version.INSTALL, text)
        self.assertNotRegex(text, OWN_BRANCH)
