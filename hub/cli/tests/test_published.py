"""The sources flaechsig/docspine shows: one commit per version on the branch public, without the
example cases, and their tests (hub ADR-0049, US-0074)."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from support import level, req

HUB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HUB / "cli"))
import build  # noqa: E402

ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
           GIT_COMMITTER_EMAIL="t@t")
# a monorepo in small: what goes to public and what does not
PUBLISHED = ["acceptance/cli/tests/test_evals.py", "hub/cli/build.py", "hub/evals/req-results.json",
             "security/README.md"]
UNPUBLISHED = ["hub/evals/run_evals.py", "hub/evals/spine-init/neu/projekt/README.md",
               "hub/evals/spine-init/neu/laeufe/1/cli/req-results.json",
               "acceptance/probe/lauf/README.md", ".idea/misc.xml", "discovery/.idea/modules.xml"]


def fake_delivery(content):
    """A delivery tree of one file in place of the real one: these tests are about public."""
    def write(root):
        root.mkdir(parents=True)
        (root / "geliefert").write_text(content, encoding="utf-8")
    return write


class Repo(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name) / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        for rel in PUBLISHED + UNPUBLISHED:
            self.write(rel, f"{rel}\n")
        self.commit("start")

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True,
                              text=True, env=ENV).stdout.strip()

    def write(self, rel, text):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def patched(self, version, content):
        return (unittest.mock.patch.object(build, "delivery_tree", fake_delivery(content)),
                unittest.mock.patch.object(build, "version", lambda: version),
                unittest.mock.patch.dict(os.environ, ENV))

    def deliver(self, version="1.0", content="a"):
        tree, ver, env = self.patched(version, content)
        with tree, ver, env:
            return build.commit_dist(self.repo)

    def branches(self):
        return sorted(self.git("branch", "--format=%(refname:short)").split())


@req("REQ-0175")
@level("system")  # delivers into a Git repository as build.py dist does
class PublishedSources(Repo):
    def test_without_example_cases_trial_runs_and_ide(self):
        self.deliver()
        self.assertEqual(self.git("ls-tree", "-r", "--name-only", "public").split(), PUBLISHED)

    def test_only_the_checked_in_state(self):
        self.write("hub/cli/build.py", "changed, not committed\n")
        self.write("hub/neu.py", "not added\n")
        self.deliver()
        self.assertEqual(self.git("show", "public:hub/cli/build.py"), "hub/cli/build.py")
        self.assertNotIn("hub/neu.py", self.git("ls-tree", "-r", "--name-only", "public").split())

    def test_one_commit_per_version_on_the_previous_one(self):
        self.deliver("1.0", "a")
        first = self.git("rev-parse", "public")
        self.assertEqual(self.git("log", "-1", "--format=%P", "public"), "")
        self.assertTrue(self.git("log", "-1", "--format=%s", "public").startswith("spine 1.0"))
        self.write("hub/cli/build.py", "1.1\n")
        self.commit("next")
        self.deliver("1.1", "b")
        self.assertEqual(self.git("log", "-1", "--format=%P", "public"), first)  # the only parent
        self.assertTrue(self.git("log", "-1", "--format=%s", "public").startswith("spine 1.1"))
        # nothing of the history of the monorepo: no commit of main is reachable from public
        self.assertFalse(set(self.git("rev-list", "main").split()) & set(self.git("rev-list", "public").split()))

    def test_goes_on_from_the_branch_there(self):
        """As with flaechsig/docspine: public stands on the main branch there, so that the push is a
        fast-forward."""
        self.git("branch", "public", "main")  # stands in for the main branch of the old repository
        there = self.git("rev-parse", "public")
        self.deliver()
        self.assertEqual(self.git("log", "-1", "--format=%P", "public"), there)

    def test_sources_unchanged_no_commit(self):
        self.deliver("1.0", "a")
        before = self.git("rev-parse", "public")
        self.deliver("1.1", "b")  # the delivery changed, the sources did not
        self.assertEqual(self.git("rev-parse", "public"), before)

    def test_nothing_delivered_nothing_published(self):
        self.deliver()
        before = (self.git("rev-parse", "dist"), self.git("rev-parse", "public"))
        self.deliver()
        self.assertEqual((self.git("rev-parse", "dist"), self.git("rev-parse", "public")), before)


@req("REQ-0176")
@level("system")  # delivers as build.py dist does and runs the checks on the command line
class TestsInThePublishedSources(Repo):
    def setUp(self):
        super().setUp()
        # a check that needs the example cases, as the tests of the runner of the evals do
        self.write("hub/needs_evals.py",
                   "import pathlib\nraise SystemExit(0 if pathlib.Path('evals/run_evals.py').is_file() else 1)\n")
        self.write("hub/green.py", "raise SystemExit(0)\n")
        self.commit("checks")

    def dist(self, public_checks):
        tree, ver, env = self.patched("1.0", "a")
        with tree, ver, env:
            return build.dist(self.repo, checks=[("hub", ["needs_evals.py"])], mono=self.repo,
                              public_checks=public_checks)

    def test_red_there_stops_before_the_commit(self):
        with self.assertRaises(SystemExit) as stop:
            self.dist([("hub", ["needs_evals.py"])])
        self.assertIn("in the published sources: hub: python3 needs_evals.py failed", str(stop.exception))
        self.assertEqual(self.branches(), ["main"])
        self.assertEqual(self.git("tag"), "")

    def test_green_there_delivers_dist_and_public(self):
        self.dist([("hub", ["green.py"])])
        self.assertEqual(self.branches(), ["dist", "main", "public"])

    def test_every_module_runs_its_tests_there(self):
        self.assertEqual(build.PUBLIC_CHECKS, [("hub", ["cli/run_tests.py"]),
                                               ("implementation", ["tests/run_tests.py"]),
                                               ("security", ["tools/run_tests.py"]),
                                               ("acceptance", ["cli/run_tests.py"])])


if __name__ == "__main__":
    unittest.main()
