"""What the delivery of spine writes into a project and where it goes (hub ADR-0038, ADR-0039,
ADR-0044, ADR-0047, ADR-0049, US-0035, US-0036, US-0052, US-0055, US-0074)."""

from __future__ import annotations

import os
import re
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


MOVE = re.compile(r"of docspine|\.secspine/secspine\.py|`\.docspine/PROFILE\.md` to `\.spine/PROFILE\.md`|^\s*\| `(\.docspine|docspine-)")  # the move and its table of old names
OWN = {".spine/MANIFEST": re.compile(r"^spine-(init|adopt|update)$"),
       ".spine/specification/MANIFEST": re.compile(r"^spine-spec-[a-z]+$"),
       ".spine/implementation/MANIFEST": re.compile(r"^spine-build-[a-z]+$"),
       ".spine/security/MANIFEST": re.compile(r"^spine-sec-[a-z]+$"),
       ".spine/acceptance/MANIFEST": re.compile(r"^spine-accept-[a-z]+$"),
       ".spine/discovery/MANIFEST": re.compile(r"^spine-discover(-[a-z]+)?$")}
SKILL_DIR = re.compile(r"^(?:\.agents/skills|\.spine/[a-z]+/skills)/([^/]+)/")


@level("system")  # builds the delivery and reads what a project gets
class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls._tmp.name) / "tree"
        build.delivery_tree(cls.root)
        cls.files = []
        for folder, dirs, names in os.walk(cls.root):  # does not follow the link .claude/skills
            for name in dirs + names:
                path = Path(folder) / name
                if path.is_symlink() or path.is_file():
                    cls.files.append(path.relative_to(cls.root).as_posix())
        cls.files.sort()

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def manifest(self, rel):
        return (self.root / rel).read_text(encoding="utf-8").split()

    def skills(self):
        """Every skill delivered: those of the hub in .agents/skills/, those of the spokes in
        .spine/<module>/skills/ (ADR-0044)."""
        folders = [self.root / ".agents/skills", *sorted(self.root.glob(".spine/*/skills"))]
        return sorted(p.name for folder in folders for p in folder.iterdir())

    def skill_path(self, name):
        return next(p for p in [self.root / ".agents/skills" / name, *self.root.glob(f".spine/*/skills/{name}")]
                    if p.is_dir())


@req("REQ-0117")
class OneFolder(Delivery):
    def test_hub_in_spine_and_spokes_in_their_folders(self):
        for rel in (".spine/STANDARD.md", ".spine/spine.pyz", ".spine/README.en.md", ".spine/CHANGELOG.md",
                    ".spine/MANIFEST", ".spine/specification/METHOD.md", ".spine/specification/MANIFEST",
                    ".spine/implementation/MANIFEST", ".spine/implementation/spoke.yaml",
                    ".spine/security/MANIFEST", ".spine/security/security.py",
                    ".spine/acceptance/MANIFEST", ".spine/acceptance/acceptance.pyz",
                    ".spine/discovery/MANIFEST", ".spine/discovery/discovery.py", ".spine/discovery/spoke.yaml"):
            self.assertIn(rel, self.files)
        outside = [f for f in self.files if not f.startswith((".spine/", ".agents/skills/spine-", ".claude/skills"))]
        self.assertEqual(outside, [])

    def test_profile_is_left_alone(self):
        self.assertNotIn(".spine/PROFILE.md", self.files)

    def test_every_file_in_exactly_one_manifest(self):
        listed = [f for rel in OWN for f in self.manifest(rel)]
        self.assertEqual(sorted(listed), self.files)
        self.assertEqual(len(listed), len(set(listed)))


@req("REQ-0170")
class SkillNames(Delivery):
    def test_family_and_module_in_the_name(self):
        pattern = re.compile(r"^spine-((init|adopt|update)|(spec|build|sec|accept|discover)(-[a-z]+)?)$")
        self.assertEqual([n for n in self.skills() if not pattern.match(n)], [])
        self.assertIn("spine-spec-require", self.skills())
        self.assertIn("spine-build-connect", self.skills())
        self.assertIn("spine-sec-run", self.skills())
        self.assertIn("spine-accept-derive", self.skills())
        self.assertIn("spine-discover", self.skills())  # a spoke's only skill, without a verb (ADR-0047)

    def test_name_in_the_skill_is_its_folder(self):
        for name in self.skills():
            text = (self.skill_path(name) / "SKILL.md").read_text(encoding="utf-8")
            self.assertRegex(text, rf"(?m)^name: {name}$")

    def test_no_old_names_in_what_is_delivered(self):
        old = re.compile(r"\.docspine/|docspine\.pyz|docspine-(init|adopt|require|decide|impact|gate|build|prove)\b")
        hits = []
        for rel in self.files:
            path = self.root / rel
            # the changelog is history; the move away from docspine has to name its folders
            if path.suffix in (".md", ".yaml") and not rel.endswith("CHANGELOG.md"):
                for line in path.read_text(encoding="utf-8").splitlines():
                    if old.search(line) and not MOVE.search(line):
                        hits.append(f"{rel}: {line.strip()}")
        self.assertEqual(hits, [])


@req("REQ-0171")
class OwnFolders(Delivery):
    def test_each_manifest_lists_only_skills_of_its_module(self):
        for rel, pattern in OWN.items():
            names = {m.group(1) for m in map(SKILL_DIR.match, self.manifest(rel)) if m}
            self.assertTrue(names, rel)
            self.assertEqual([n for n in names if not pattern.match(n)], [], rel)

# the private monorepo and the frozen repositories of the spokes (ADR-0049)
OLD_REPOS = re.compile(r"flaechsig/(spine|secspine|accspine)\b")


@req("REQ-0174")
class OneAddress(Delivery):
    def test_addresses_come_from_the_constant(self):
        from docspine import version
        self.assertEqual((version.REPOSITORY, version.BRANCH), ("flaechsig/docspine", "dist"))
        self.assertIn(f"github.com/{version.REPOSITORY}/archive/refs/heads/{version.BRANCH}.tar.gz", version.INSTALL)
        self.assertEqual(version.CHANGELOG_URL,
                         f"https://raw.githubusercontent.com/{version.REPOSITORY}/{version.BRANCH}/.spine/CHANGELOG.md")
        self.assertEqual(build.BRANCH, version.BRANCH)

    def test_no_old_repository_in_what_is_delivered(self):
        import zipfile
        hits = []
        for rel in self.files:
            path = self.root / rel
            if rel.endswith("CHANGELOG.md") or path.is_symlink() or not path.is_file():
                continue  # the changelog is history
            if path.suffix == ".pyz":
                with zipfile.ZipFile(path) as z:
                    texts = [(f"{rel}:{n}", z.read(n).decode("utf-8", "replace")) for n in z.namelist() if n.endswith(".py")]
            else:
                texts = [(rel, path.read_text(encoding="utf-8", errors="replace"))]
            hits += [name for name, text in texts if OLD_REPOS.search(text)]
        self.assertEqual(hits, [])


@req("REQ-0159")
@level("system")  # delivers into a Git repository as build.py dist does
class BranchAndTag(unittest.TestCase):
    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True, text=True).stdout.strip()

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        self.git("init", "-q", "-b", "main")
        (self.repo / "a").write_text("a\n")
        self.git("add", "a")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "start")
        # the branches of earlier separate downloads, left as they are
        self.git("branch", "dist-security")
        self.git("tag", "security/v0.11")

    def tearDown(self):
        self._tmp.cleanup()

    def deliver(self):
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        with unittest.mock.patch.dict(os.environ, env):
            return build.commit_dist(self.repo)

    def test_one_branch_and_tag_others_untouched(self):
        others = (self.git("rev-parse", "dist-security"), self.git("rev-parse", "security/v0.11"))
        commit = self.deliver()
        self.assertEqual(self.git("rev-parse", "dist"), commit)
        self.assertEqual(self.git("rev-parse", f"spine/v{build.version()}^{{commit}}"), commit)
        self.assertNotIn(f"v{build.version()}", self.git("tag").split())
        self.assertTrue(self.git("log", "-1", "--format=%s", "dist").startswith(f"spine {build.version()} "))
        self.assertEqual((self.git("rev-parse", "dist-security"), self.git("rev-parse", "security/v0.11")), others)
        # public, the published sources, comes with every delivery (ADR-0049, REQ-0175)
        self.assertEqual(sorted(self.git("branch", "--format=%(refname:short)").split()),
                         ["dist", "dist-security", "main", "public"])
        self.assertEqual(sorted(self.git("tag").split()), sorted(["security/v0.11", f"spine/v{build.version()}"]))

    def test_hub_and_all_spokes_in_the_branch(self):
        self.deliver()
        files = self.git("ls-tree", "-r", "--name-only", "dist").split()
        for rel in (".spine/spine.pyz", ".spine/STANDARD.md", ".agents/skills/spine-init/SKILL.md",
                    ".spine/specification/METHOD.md", ".spine/specification/skills/spine-spec-require/SKILL.md",
                    ".spine/implementation/skills/spine-build-code/SKILL.md", ".spine/implementation/spoke.yaml",
                    ".spine/security/security.py", ".spine/security/skills/spine-sec-run/SKILL.md",
                    ".spine/security/spoke.yaml", ".spine/acceptance/acceptance.pyz",
                    ".spine/acceptance/skills/spine-accept-derive/SKILL.md", ".spine/acceptance/spoke.yaml",
                    ".spine/discovery/discovery.py", ".spine/discovery/skills/spine-discover/SKILL.md",
                    ".spine/discovery/spoke.yaml"):
            self.assertIn(rel, files)

    def test_no_spoke_delivers_on_its_own(self):
        """security, acceptance and discovery only contribute their part; no branch, tag or version of their own."""
        for module, folder in (("security", "tools"), ("acceptance", "cli"), ("discovery", "tools")):
            spoke = _spoke_build(module, folder)
            self.assertTrue(hasattr(spoke, "module_tree"), module)
            for name in ("commit_dist", "BRANCH", "TAG", "version", "delivery_tree", "install"):
                self.assertFalse(hasattr(spoke, name), f"{module}/{folder}/build.py has {name}")

    def test_one_version(self):
        """One version for all: the commit names the version of spine, and no part of the branch
        names a version of a spoke of its own in a branch or tag of its own."""
        self.deliver()
        self.assertEqual(self.git("tag", "--points-at", "dist").split(), [f"spine/v{build.version()}"])
        header = self.git("show", "dist:.spine/STANDARD.md").splitlines()[0]
        self.assertIn(f"spine {build.version()} ", header)


def _spoke_build(module, folder):
    """The build.py of a spoke, loaded under its own name next to the hub's build."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(f"{module}_build", HUB.parent / module / folder / "build.py")
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded



@req("REQ-0150")
class StatusAndProofInTheReadme(Delivery):
    def readme(self):
        return (self.root / ".spine/README.en.md").read_text(encoding="utf-8")

    def test_status_diagrams_of_story_and_requirement(self):
        text = self.readme()
        self.assertEqual(text.count("stateDiagram-v2"), 2)
        for status in ("planned --> verified", "verified --> validated", "proposed --> planned",
                       "planned --> implemented"):
            self.assertIn(status, text)

    def test_proof_of_a_criterion_in_gate_and_acceptance(self):
        text = self.readme()
        for word in ("✅ proven", "❌ failed", "— no test", "**Gate**", "**Acceptance**"):
            self.assertIn(word, text)

    def test_points_to_the_test_strategy(self):
        self.assertIn("test strategy, a concept\nin chapter 8 (`docs/08-concepts/`)", self.readme())


@req("REQ-0158")
class SystemLevelInTheStandard(Delivery):
    def test_profile_fields_and_rule(self):
        text = (self.root / ".spine/STANDARD.md").read_text(encoding="utf-8")
        for part in ("test_levels:", "criterion_level:", "has a passing test at level\n`system`",
                     "counts at no level"):
            self.assertIn(part, text)

    def test_legend_in_the_readme(self):
        self.assertIn("| ⚠️ no system test |", (self.root / ".spine/README.en.md").read_text(encoding="utf-8"))
