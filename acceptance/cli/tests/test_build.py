"""The delivery of acceptance (ADR-0015, ADR-0021, hub ADR-0044): with spine, from its one branch
`dist`, a checker without installation.

The tests deliver spine as `build.py dist` of the hub does, from a copy of the sources of
acceptance, into a Git repository, and unpack the branch in a project the way the installation
line does (`curl …/dist.tar.gz | tar -xz --strip-components=1 && python3 .spine/spine.pyz modules`),
with `git archive` instead of the download from GitHub. The project's profile names acceptance
under `modules`.
"""

from __future__ import annotations

import ast
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
import unittest.mock
import zipfile
from pathlib import Path

from support import criterion, level, req

REPO = Path(__file__).resolve().parents[2]
HUB = REPO.parent / "hub"
sys.path[:0] = [str(REPO / "cli"), str(HUB / "cli")]
from docspine import version as spine  # noqa: E402  (the one place of the address)
SOURCES = ["cli/accspine", "cli/build.py", "skills", "integrations", "templates", "CHANGELOG.md", "spoke.yaml"]
ALLOWED = (".spine/acceptance/", ".agents/skills/spine-accept-", ".spine/spokes/acceptance.yaml")
ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
PROFILE = "---\nlanguage: de\nmodules: [specification, implementation, acceptance]\n---\n"


def run(*args, cwd: Path, check: bool = True, env=None) -> subprocess.CompletedProcess:
    return subprocess.run(list(args), cwd=cwd, check=check, capture_output=True, text=True, env=env)


def hub_build():
    spec = importlib.util.spec_from_file_location("hub_build_for_acceptance", HUB / "cli" / "build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@level("system")  # installs the delivery into a project
class Delivery(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.source = self.tmp / "acceptance"
        for rel in SOURCES:
            src = REPO / rel
            dst = self.source / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.is_dir():
                shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "dist"))
            else:
                shutil.copy(src, dst)
        self.repo = self.tmp / "spine"
        self.repo.mkdir()
        run("git", "init", "-q", "-b", "main", cwd=self.repo)
        (self.repo / "a").write_text("a\n")
        run("git", "add", "a", cwd=self.repo)
        run("git", "commit", "-q", "-m", "start", cwd=self.repo, env=ENV)
        self.project = self.tmp / "projekt"
        (self.project / ".spine").mkdir(parents=True)
        (self.project / ".spine/PROFILE.md").write_text(PROFILE, encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def dist(self) -> None:
        """spine delivered with this copy of acceptance, as build.py dist of the hub writes it."""
        build = hub_build()
        build.ACC = self.source
        with unittest.mock.patch.dict(os.environ, ENV):
            build.commit_dist(self.repo)

    def unpack(self) -> None:
        """What the installation line does, with git archive instead of the download."""
        archive = subprocess.run(["git", "archive", "--format=tar", "--prefix=spine-dist/", spine.BRANCH],
                                 cwd=self.repo, check=True, capture_output=True).stdout
        subprocess.run(["tar", "-x", "--strip-components=1", "-C", str(self.project)], input=archive, check=True)
        result = subprocess.run(spine.INSTALL.split(" && ", 1)[1], shell=True, cwd=self.project,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def delivered(self) -> list:
        """The files of acceptance in the delivery: its MANIFEST."""
        return run("git", "show", f"{spine.BRANCH}:.spine/acceptance/MANIFEST", cwd=self.repo).stdout.split()


@req("REQ-0051")
class OneDownload(Delivery):
    def test_unpacking_installs_checker_skills_and_integrations(self):
        self.dist()
        self.unpack()
        self.assertTrue((self.project / ".spine/acceptance/acceptance.pyz").is_file())
        self.assertTrue((self.project / ".agents/skills/spine-accept-derive/SKILL.md").is_file())
        self.assertTrue((self.project / ".agents/skills/spine-accept-derive/integrations/robot-browser.md").is_file())

    def test_unpacking_again_updates(self):
        self.dist()
        self.unpack()
        skill = self.source / "skills/spine-accept-derive/SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "\nNeu in der nächsten Version.\n", encoding="utf-8")
        build = hub_build()
        build.ACC = self.source
        with unittest.mock.patch.object(build, "version", lambda: "99.0"), unittest.mock.patch.dict(os.environ, ENV):
            build.commit_dist(self.repo)
        self.unpack()
        out = run(sys.executable, "-I", ".spine/acceptance/acceptance.pyz", "--version", cwd=self.project)
        self.assertIn("delivered with spine", out.stdout)
        self.assertIn("Neu in der nächsten Version.",
                      (self.project / ".agents/skills/spine-accept-derive/SKILL.md").read_text(encoding="utf-8"))


@req("REQ-0031")
class WithoutInstallation(Delivery):
    def test_checker_runs_isolated_in_the_project(self):
        self.dist()
        self.unpack()
        files = {
            # acceptance reads the criteria through the checker of the hub (ADR-0020), which needs its profile
            # the gate reads only its own reports, not those of acceptance (US-0018)
            ".spine/PROFILE.md": "---\nlanguage: de\ntest_reports: [build/test-results]\n---\n",
            "docs/01-goals/stories/US-0001.md": """\
                ---
                id: US-0001
                title: X
                epic: E-X
                requirements: []
                status: open
                accepted_by_test: [AC-1, AC-2]
                ---

                ## Akzeptanzkriterien

                - AC-1: Etwas (REQ-0001).
                - AC-2: Noch etwas (REQ-0001).
                """,
            "acceptance/tests/US-0001.robot": "*** Test Cases ***\nUS-0001 AC-1: Etwas\n    No Operation\n",
        }
        for rel, text in files.items():
            path = self.project / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(text), encoding="utf-8")
        result = run(sys.executable, "-I", ".spine/acceptance/acceptance.pyz", "coverage", cwd=self.project, check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("US-0001 AC-2", result.stdout)
        self.assertNotIn("US-0001 AC-1", result.stdout)

    def test_python_3_9_and_standard_library_only(self):
        self.dist()
        self.unpack()
        with zipfile.ZipFile(self.project / ".spine/acceptance/acceptance.pyz") as pyz:
            modules = {n: pyz.read(n).decode("utf-8") for n in pyz.namelist() if n.endswith(".py")}
        self.assertIn("accspine/coverage.py", modules)
        stdlib = set(sys.stdlib_module_names)
        for name, source in modules.items():
            tree = ast.parse(source, filename=name, feature_version=(3, 9))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    roots = {a.name.split(".")[0] for a in node.names}
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    roots = {node.module.split(".")[0]}
                else:
                    continue
                self.assertLessEqual(roots, stdlib | {"accspine", "__future__"}, f"{name} imports {roots}")


class GuidedAcceptance(Delivery):
    """The user acceptance test as a project gets it (ADR-0022): the template next to the checker,
    the skill with its checklist, the commands of the installed checker."""

    def project_files(self) -> None:
        files = {
            ".spine/PROFILE.md": "---\nlanguage: de\n---\n",
            "docs/01-goals/stories/US-0001.md": "---\nid: US-0001\ntitle: Import\nepic: E-X\nrequirements: []\n"
                                                "status: verified\naccepted_by_person: [AC-1]\n---\n\n## Akzeptanzkriterien\n\n"
                                                "| Kriterium | Text | Verfeinert durch |\n| --- | --- | --- |\n"
                                                "| AC-1 | Eine Datei wird importiert. | — |\n",
        }
        for rel, text in files.items():
            path = self.project / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    @criterion("US-0012", "AC-24")
    def test_protocol_from_the_delivered_template(self):
        self.dist()
        self.unpack()
        self.assertIn(".spine/acceptance/templates/protocol.docx", self.delivered())
        self.project_files()
        out = run(sys.executable, "-I", ".spine/acceptance/acceptance.pyz", "uat-protocol", "--commit", "abc1234",
                  "--environment", "leer", cwd=self.project)
        self.assertIn("written: acceptance/protocols/", out.stdout)
        [protocol] = (self.project / "acceptance/protocols").glob("*-acceptance.docx")
        template = self.project / ".spine/acceptance/templates/protocol.docx"
        with zipfile.ZipFile(protocol) as made, zipfile.ZipFile(template) as given:
            self.assertEqual(made.read("word/styles.xml"), given.read("word/styles.xml"))
        read = run(sys.executable, "-I", ".spine/acceptance/acceptance.pyz", "uat-read",
                   protocol.relative_to(self.project).as_posix(), cwd=self.project)
        self.assertIn('"US-0001 AC-1"', read.stdout)

    @criterion("US-0012", "AC-20")
    def test_checklist_for_the_acceptance_environment(self):
        self.dist()
        self.unpack()
        checklist = self.project / ".agents/skills/spine-accept-guide/integrations/user-acceptance-testing.md"
        text = checklist.read_text(encoding="utf-8").lower()
        for point in ("empty", "home", "invented", "copy"):
            self.assertIn(point, text)
        skill = (self.project / ".agents/skills/spine-accept-guide/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("integrations/user-acceptance-testing.md", skill)


@req("REQ-0052")
class OwnFoldersOnly(Delivery):
    def test_delivery_holds_nothing_else(self):
        self.dist()
        files = self.delivered()
        self.assertTrue(files)
        self.assertEqual([f for f in files if not f.startswith(ALLOWED)], [])

    def test_set_up_holds_nothing_else(self):
        """What setting up acceptance adds to a project lies in its own folders."""
        self.dist()
        self.unpack()
        before = {p.relative_to(self.project).as_posix() for p in self.project.rglob("*") if p.is_file()}
        (self.project / ".spine/PROFILE.md").write_text(PROFILE.replace(", acceptance", ""), encoding="utf-8")
        run(sys.executable, ".spine/spine.pyz", "modules", cwd=self.project)
        after = {p.relative_to(self.project).as_posix() for p in self.project.rglob("*") if p.is_file()}
        self.assertEqual([f for f in before - after if not f.startswith(ALLOWED)], [])

    def test_unpacking_leaves_the_project_alone(self):
        (self.project / "docs").mkdir()
        (self.project / "docs/README.md").write_text("Doku des Projekts\n", encoding="utf-8")
        (self.project / "acceptance").mkdir()
        (self.project / "acceptance/README.md").write_text("Technik des Projekts\n", encoding="utf-8")
        self.dist()
        self.unpack()
        self.assertEqual((self.project / "docs/README.md").read_text(encoding="utf-8"), "Doku des Projekts\n")
        self.assertEqual((self.project / "acceptance/README.md").read_text(encoding="utf-8"), "Technik des Projekts\n")
        top = sorted(p.name for p in self.project.iterdir())
        # everything of spine below .spine/, .agents/ and .claude/ (REQ-0046, hub ADR-0044)
        self.assertEqual(top, [".agents", ".claude", ".spine", "acceptance", "docs"])


@req("REQ-0050")
class RegisteredWithTheHub(Delivery):
    def test_manifest_as_the_hub_reads_it(self):
        self.dist()
        self.unpack()
        from docspine import spokes
        [spoke] = [s for s in spokes.load(self.project) if s.name == "acceptance"]
        self.assertEqual(spoke.path.relative_to(self.project).as_posix(), ".spine/spokes/acceptance.yaml")
        self.assertEqual(spoke.name, "acceptance")
        self.assertTrue(spokes.accepts(spoke.model, "1.0"))
        self.assertFalse(spokes.accepts(spoke.model, "2.0"))
        self.assertEqual(spoke.writes, {"fields": {"story": ["status"]}, "status": {"story": ["validated"]}})


@req("REQ-0046")
class FolderAndNames(Delivery):
    def test_installed_as_acceptance_below_spine(self):
        self.dist()
        self.unpack()
        self.assertTrue((self.project / ".spine/acceptance/acceptance.pyz").is_file())
        self.assertTrue((self.project / ".spine/acceptance/MANIFEST").is_file())
        self.assertTrue((self.project / ".spine/spokes/acceptance.yaml").is_file())
        skills = sorted(p.name for p in (self.project / ".agents/skills").iterdir() if p.name.startswith("spine-accept-"))
        self.assertEqual(skills, ["spine-accept-derive", "spine-accept-guide", "spine-accept-transfer", "spine-accept-triage"])
        listed = (self.project / ".spine/acceptance/MANIFEST").read_text(encoding="utf-8").split()
        # the manifest comes as .spine/acceptance/spoke.yaml; modules sets it up in .spine/spokes/ (hub ADR-0044)
        self.assertIn(".spine/acceptance/spoke.yaml", listed)
        self.assertFalse(any(".accspine" in f or "accspine-" in f for f in listed))

    def test_asks_the_checker_in_spine(self):
        from accspine import project
        self.assertIn('".spine" / "spine.pyz"', Path(project.__file__).read_text(encoding="utf-8"))


# the private monorepo and the frozen repositories of the spokes (hub ADR-0049)
OLD_REPOS = re.compile(r"flaechsig/(spine|secspine|accspine)\b")
OWN_BRANCH = re.compile(r"dist-acceptance|acceptance/v\d")


@req("REQ-0053")
class DownloadWithSpine(Delivery):
    def test_address_from_the_constant_of_spine(self):
        import accspine
        for name in ("REPOSITORY", "BRANCH", "TAG", "INSTALL", "__version__"):
            self.assertFalse(hasattr(accspine, name), f"acceptance has {name} of its own")
        skill = (REPO / "skills/spine-accept-derive/SKILL.md").read_text(encoding="utf-8")
        self.assertIn(f"`{spine.INSTALL}`", skill)
        self.assertNotRegex(skill, OWN_BRANCH)

    def test_one_branch_and_no_old_repository(self):
        self.dist()
        branches = run("git", "branch", "--format=%(refname:short)", cwd=self.repo).stdout.split()
        self.assertEqual(sorted(branches), ["dist", "main", "public"])  # public: the sources (hub ADR-0049)
        self.assertFalse(any(OWN_BRANCH.search(t) for t in run("git", "tag", cwd=self.repo).stdout.split()))
        self.unpack()
        hits = []
        for path in (self.project / ".spine/acceptance").rglob("*"):
            if path.is_file() and path.name != "CHANGELOG.md":  # the changelog is history
                if path.suffix == ".pyz":
                    with zipfile.ZipFile(path) as z:
                        text = "".join(z.read(n).decode("utf-8", "replace") for n in z.namelist() if n.endswith(".py"))
                else:
                    text = path.read_text(encoding="utf-8", errors="replace")
                if OLD_REPOS.search(text) or OWN_BRANCH.search(text):
                    hits.append(path.relative_to(self.project).as_posix())
        self.assertEqual(hits, [])
