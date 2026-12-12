"""Spokes in use per project (ADR-0044, US-0052): the installation line unpacks the branch
`dist` and runs `spine.pyz modules`, which sets up what the profile names. The tests deliver into
a Git repository as `build.py dist` does, unpack the branch in a project as `tar` does and run
the rest of the line `INSTALL` on the command line."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from support import ProjectTest, criterion, level, req

HUB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HUB / "cli"))
import build  # noqa: E402
from docspine import version  # noqa: E402

HUB_SKILLS = ["spine-adopt", "spine-init", "spine-update"]
SPEC = ["spine-spec-decide", "spine-spec-explore", "spine-spec-impact", "spine-spec-require"]
IMPL = ["spine-build-code", "spine-build-connect", "spine-build-prove"]
SEC = ["spine-sec-enum", "spine-sec-report", "spine-sec-run", "spine-sec-scan", "spine-sec-triage", "spine-sec-verify"]
ACC = ["spine-accept-derive", "spine-accept-guide", "spine-accept-transfer", "spine-accept-triage"]
DISC = ["spine-discover"]
ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")


def git(cwd: Path, *args: str, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, env=ENV, **kw)


@level("system")  # installs as the installation line does and runs the checker on the command line
class Installed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._repo = tempfile.TemporaryDirectory()
        cls.repo = Path(cls._repo.name)
        git(cls.repo, "init", "-q", "-b", "main")
        (cls.repo / "a").write_text("a\n")
        git(cls.repo, "add", "a")
        git(cls.repo, "commit", "-q", "-m", "start")
        with unittest.mock.patch.dict(os.environ, ENV):
            build.commit_dist(cls.repo)

    @classmethod
    def tearDownClass(cls):
        cls._repo.cleanup()

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name)
        git(self.project, "init", "-q", "-b", "main")

    def tearDown(self):
        self._tmp.cleanup()

    def profile(self, front: str = "language: de\n") -> None:
        path = self.project / ".spine/PROFILE.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"---\n{front}---\n", encoding="utf-8")

    def install(self) -> str:
        """`curl … | tar -xz --strip-components=1 && python3 .spine/spine.pyz modules`, with
        `git archive` of the branch instead of the download from GitHub."""
        archive = git(self.repo, "archive", "--format=tar", "--prefix=spine-dist/", version.BRANCH).stdout
        subprocess.run(["tar", "-x", "--strip-components=1", "-C", str(self.project)], input=archive, check=True)
        rest = version.INSTALL.split(" && ", 1)[1]
        run = subprocess.run(rest, shell=True, cwd=self.project, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        return run.stdout

    def modules(self) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, ".spine/spine.pyz", "modules"], cwd=self.project,
                              capture_output=True, text=True)

    def skills(self) -> list:
        return sorted(p.name for p in (self.project / ".agents/skills").iterdir())

    def manifests(self) -> list:
        folder = self.project / ".spine/spokes"
        return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []


@req("REQ-0159")
class EverythingInOneInstallation(Installed):
    def test_hub_and_every_spoke_in_one_version(self):
        self.install()
        spine = self.project / ".spine"
        self.assertTrue((spine / "spine.pyz").is_file())
        for module in ("specification", "implementation", "security", "acceptance", "discovery"):
            self.assertTrue((spine / module / "MANIFEST").is_file(), module)
            self.assertTrue((spine / module / "skills").is_dir(), module)
        self.assertTrue((spine / "security/security.py").is_file())
        self.assertTrue((spine / "acceptance/acceptance.pyz").is_file())
        self.assertTrue((spine / "discovery/discovery.py").is_file())
        first = (spine / "STANDARD.md").read_text(encoding="utf-8").splitlines()[0]
        self.assertIn(f"spine {build.version()} ", first)


@criterion("US-0052", "AC-2")
class OnlyTheSpokesInUse(Installed):
    def test_skills_and_manifests_of_the_named_spokes(self):
        self.profile("language: de\nmodules: [specification, acceptance]\n")
        self.install()
        self.assertEqual(self.skills(), sorted(HUB_SKILLS + SPEC + ACC))
        self.assertEqual(self.manifests(), ["acceptance.yaml"])
        self.assertEqual(os.readlink(self.project / ".claude/skills"), "../.agents/skills")

    def test_the_others_lie_unused_below_spine(self):
        self.profile("language: de\nmodules: [security]\n")
        self.install()
        self.assertEqual(self.skills(), sorted(HUB_SKILLS + SEC))
        self.assertEqual(self.manifests(), ["security.yaml"])
        for name in SPEC + IMPL + ACC:
            self.assertTrue(list(self.project.glob(f".spine/*/skills/{name}/SKILL.md")), name)
        # security protects its raw output and keys once it is in use
        self.assertTrue((self.project / "logs/.gitignore").is_file())
        self.assertTrue((self.project / "certs/.gitignore").is_file())

    def test_only_hub(self):
        self.profile("language: de\nmodules: []\n")
        self.install()
        self.assertEqual(self.skills(), HUB_SKILLS)
        self.assertEqual(self.manifests(), [])
        self.assertFalse((self.project / "logs").exists())

    def test_unknown_spoke_changes_nothing(self):
        self.install()
        before = self.skills()
        self.profile("language: de\nmodules: [specification, acceptence]\n")
        run = self.modules()
        self.assertEqual(run.returncode, 2)
        self.assertIn("'acceptence'", run.stderr)
        self.assertEqual(self.skills(), before)


@criterion("US-0055", "AC-1")
@req("REQ-0170")
class DiscoverySetUp(Installed):
    def test_named_in_the_profile(self):
        self.profile("language: de\nmodules: [specification, discovery]\n")
        out = self.install()
        self.assertEqual(self.skills(), sorted(HUB_SKILLS + SPEC + DISC))
        self.assertEqual(self.manifests(), ["discovery.yaml"])
        self.assertIn("set up: discovery (spine-discover)", out)
        # the skill calls its tool where the installation puts it
        self.assertIn(".spine/discovery/discovery.py",
                      (self.project / ".agents/skills/spine-discover/SKILL.md").read_text(encoding="utf-8"))
        # and the tool runs there, reading the map with the checker of the installation
        (self.project / "discovery").mkdir()
        (self.project / "discovery/map.md").write_text("---\ncreated: 2026-10-15\nepics: []\n---\n", encoding="utf-8")
        tool = subprocess.run([sys.executable, ".spine/discovery/discovery.py", "progress"], cwd=self.project,
                              capture_output=True, text=True)
        self.assertEqual(tool.returncode, 0, tool.stdout + tool.stderr)

    def test_not_named_not_set_up(self):
        self.profile("language: de\nmodules: [specification]\n")
        self.install()
        self.assertNotIn("spine-discover", self.skills())
        self.assertTrue((self.project / ".spine/discovery/skills/spine-discover/SKILL.md").is_file())


@criterion("US-0055", "AC-2")
@req("REQ-0171")
class DiscoverySwitchedOff(Installed):
    def test_removed_with_its_exact_name_others_stay(self):
        self.profile("language: de\nmodules: [specification, discovery]\n")
        self.install()
        for name in ("haushalt-release", "spine-discovery-notes"):  # project skills, not discovery's
            (self.project / ".agents/skills" / name).mkdir()
            (self.project / ".agents/skills" / name / "SKILL.md").write_text("project skill\n", encoding="utf-8")
        self.profile("language: de\nmodules: [specification]\n")
        out = self.install()
        self.assertEqual(self.skills(), sorted(HUB_SKILLS + SPEC + ["haushalt-release", "spine-discovery-notes"]))
        self.assertEqual(self.manifests(), [])
        self.assertIn("removed: .agents/skills/spine-discover (discovery is not in use)", out)


@criterion("US-0052", "AC-3")
class WithoutTheField(Installed):
    def test_profile_without_modules(self):
        self.profile()
        self.install()
        self.assertEqual(self.skills(), sorted(HUB_SKILLS + SPEC + IMPL))
        self.assertEqual(self.manifests(), ["implementation.yaml"])

    def test_before_the_profile_exists(self):
        self.install()
        self.assertEqual(self.skills(), sorted(HUB_SKILLS + SPEC + IMPL))
        self.assertEqual(self.manifests(), ["implementation.yaml"])

    def test_a_spoke_installed_on_its_own_before_stays(self):
        """Up to 0.25 security had a download of its own; its manifest shows it is in use."""
        self.profile()
        (self.project / ".spine/spokes").mkdir(parents=True)
        (self.project / ".spine/spokes/security.yaml").write_text("name: security\n", encoding="utf-8")
        self.install()
        self.assertEqual(self.skills(), sorted(HUB_SKILLS + SPEC + IMPL + SEC))
        self.assertEqual(self.manifests(), ["implementation.yaml", "security.yaml"])


@criterion("US-0052", "AC-5")
@req("REQ-0171")
class UpdateKeepsTheSelection(Installed):
    def test_selection_unchanged_after_an_update(self):
        front = "language: de\nmodules: [specification, implementation, security]\n"
        self.profile(front)
        self.install()
        # the agent's copy is stale, as after the next release
        stale = self.project / ".agents/skills/spine-sec-run/SKILL.md"
        stale.write_text("old\n", encoding="utf-8")
        self.install()  # the update: the same line again
        self.assertEqual((self.project / ".spine/PROFILE.md").read_text(encoding="utf-8"), f"---\n{front}---\n")
        self.assertEqual(self.skills(), sorted(HUB_SKILLS + SPEC + IMPL + SEC))
        self.assertNotEqual(stale.read_text(encoding="utf-8"), "old\n")

    def test_switched_on_set_up_switched_off_removed(self):
        self.profile("language: de\nmodules: [specification, implementation, security]\n")
        self.install()
        own = self.project / ".agents/skills/haushalt-release"
        own.mkdir()
        (own / "SKILL.md").write_text("project skill\n", encoding="utf-8")
        foreign = self.project / ".agents/skills/spine-arch-review"  # a prefix no module here owns
        foreign.mkdir()
        self.profile("language: de\nmodules: [specification, acceptance]\n")
        self.install()
        self.assertEqual(self.skills(), sorted(HUB_SKILLS + SPEC + ACC + ["haushalt-release", "spine-arch-review"]))
        self.assertEqual(self.manifests(), ["acceptance.yaml"])
        self.assertEqual((own / "SKILL.md").read_text(encoding="utf-8"), "project skill\n")

    def test_skill_no_longer_delivered_is_removed(self):
        self.profile("language: de\nmodules: [specification]\n")
        self.install()
        gone = self.project / ".agents/skills/spine-spec-gone"
        gone.mkdir()
        (gone / "SKILL.md").write_text("from an older version\n", encoding="utf-8")
        out = self.install()
        self.assertFalse(gone.exists())
        self.assertIn("spine-spec-gone (no longer delivered)", out)


class ProfileField(ProjectTest):
    def test_unknown_spoke_is_invalid(self):
        profile = "---\nlanguage: en\nmodel: \"1.0\"\nsources: []\nmodules: [security, archi]\n---\n"
        found = [f for f in self.findings({".spine/PROFILE.md": profile}) if f.code == 1 and "PROFILE" in f.path]
        self.assertEqual(len(found), 1, found)
        self.assertIn("'archi'", found[0].message)

    def test_known_spokes_are_valid(self):
        profile = "---\nlanguage: en\nmodel: \"1.0\"\nsources: []\nmodules: [security, discovery]\n---\n"
        self.assertEqual([f for f in self.findings({".spine/PROFILE.md": profile})
                          if f.code == 1 and "PROFILE" in f.path], [])


@criterion("US-0052", "AC-7")
@level("system")  # delivers as build.py dist does
class RedIsNotDelivered(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name) / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        (self.repo / "a").write_text("a\n")
        git(self.repo, "add", "a")
        git(self.repo, "commit", "-q", "-m", "start")
        self.mono = Path(self._tmp.name) / "mono"
        for module in ("hub", "security"):
            (self.mono / module).mkdir(parents=True)
        (self.mono / "hub/green.py").write_text("raise SystemExit(0)\n")
        (self.mono / "security/red.py").write_text("print('FAIL REQ-0001'); raise SystemExit(1)\n")

    def tearDown(self):
        self._tmp.cleanup()

    def branches(self):
        return git(self.repo, "branch", "--format=%(refname:short)", text=True).stdout.split()

    def test_red_stops_before_the_commit(self):
        checks = [("hub", ["green.py"]), ("security", ["red.py"])]
        with unittest.mock.patch.dict(os.environ, ENV), self.assertRaises(SystemExit) as stop:
            build.dist(self.repo, checks=checks, mono=self.mono, public_checks=[])
        self.assertIn("security: python3 red.py failed", str(stop.exception))
        self.assertIn("FAIL REQ-0001", str(stop.exception))
        self.assertEqual(self.branches(), ["main"])
        self.assertEqual(git(self.repo, "tag", text=True).stdout.split(), [])

    def test_green_delivers(self):
        with unittest.mock.patch.dict(os.environ, ENV):
            build.dist(self.repo, checks=[("hub", ["green.py"])], mono=self.mono, public_checks=[])
        self.assertEqual(sorted(self.branches()), ["dist", "main", "public"])

    def test_every_module_with_the_checks_of_its_agents_md(self):
        mono = HUB.parent
        modules = {module for module, _ in build.CHECKS}
        self.assertEqual(modules, {"hub", "specification", "implementation", "security", "acceptance", "discovery"})
        for module, args in build.CHECKS:
            # the published sources come without the example cases and their runner (ADR-0049)
            if build.UNPUBLISHED.search(f"{module}/{args[0]}") and not (mono / module / "evals").joinpath(
                    "run_evals.py").is_file():
                continue
            self.assertTrue((mono / module / args[0]).is_file(), f"{module}/{args[0]}")
            self.assertIn(f"python3 {' '.join(args)}", (mono / module / "AGENTS.md").read_text(encoding="utf-8"))
