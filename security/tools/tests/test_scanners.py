"""security.py scanners detects the stack of an application and chooses the scanners (US-0003)."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from support import level, req

REPO = Path(__file__).resolve().parents[2]
SOURCES = {"Python": ["a.py"], "JavaScript": ["a.js", "a.jsx", "a.mjs", "a.cjs"], "TypeScript": ["a.ts", "a.tsx"],
           "Java": ["A.java"], "Kotlin": ["a.kt"], "Go": ["a.go"], "C#": ["A.cs"], "PHP": ["a.php"],
           "Ruby": ["a.rb"], "Rust": ["a.rs"]}
FOR_TRIVY = ["requirements.txt", "pyproject.toml", "package.json", "pom.xml", "build.gradle",
             "build.gradle.kts", "go.mod", "Cargo.toml", "composer.json", "Gemfile", "app.csproj",
             "Dockerfile", "main.tf"]
MANIFEST = "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: x\n"


def snapshot(root):
    return {str(p.relative_to(root)): p.read_bytes() if p.is_file() else None for p in root.rglob("*")}


@level("system")  # runs the command line in a project
class Scanners(unittest.TestCase):
    """security installed as .spine/security/security.py in a folder that is not yet a Git repository."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        tool = self.root / ".spine" / "security"
        tool.mkdir(parents=True)
        for name in ("security.py", "STANDARD.md", "finding-template.md"):
            shutil.copy(REPO / "tool" / name, tool / name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, name, text="x\n"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def run_scanners(self, *args):
        return subprocess.run([sys.executable, "-I", str(self.root / ".spine/security/security.py"), "scanners", *args],
                              cwd=self.root, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)

    def selected(self, *args):
        """The scanners of the section "Scanners:" with their reasons."""
        result = self.run_scanners(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        section = result.stdout.split("Scanners:\n", 1)[1].split("\n\n", 1)[0]
        return {line.split()[0]: line.split(None, 1)[1] for line in section.splitlines() if line.startswith("  ")
                and line.split()[0] != "none"}

    @req("US-0003 AC-1")
    def test_names_stack_and_scanners_with_reason_and_changes_nothing(self):
        self.write("src/app.py")
        self.write("requirements.txt")
        (self.root / ".git").mkdir()
        before = snapshot(self.root)
        result = self.run_scanners()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Python", result.stdout.split("Scanners:")[0])
        chosen = self.selected()
        self.assertEqual(sorted(chosen), ["Semgrep", "Trivy", "gitleaks"])
        self.assertIn("src/app.py", chosen["Semgrep"])
        self.assertIn("requirements.txt", chosen["Trivy"])
        self.assertIn("Git repository", chosen["gitleaks"])
        self.assertEqual(snapshot(self.root), before)

    @req("US-0003 AC-2", "REQ-0016")
    def test_source_code_selects_semgrep(self):
        for language, names in SOURCES.items():
            for name in names:
                with self.subTest(name=name):
                    path = self.write("app/" + name)
                    chosen = self.selected("app")
                    self.assertEqual(sorted(chosen), ["Semgrep"])
                    self.assertIn(language, chosen["Semgrep"])
                    path.unlink()

    @req("US-0003 AC-3", "REQ-0016")
    def test_dependencies_dockerfile_and_infrastructure_select_trivy(self):
        cases = [(name, "x\n") for name in FOR_TRIVY]
        cases += [("deploy.yaml", MANIFEST), ("deploy.yml", "\ufeff" + MANIFEST)]
        for name, text in cases:
            with self.subTest(name=name):
                path = self.write("app/" + name, text)
                chosen = self.selected("app")
                self.assertEqual(sorted(chosen), ["Trivy"])
                self.assertIn(name, chosen["Trivy"])
                path.unlink()

    @req("US-0003 AC-3", "REQ-0016")
    def test_other_yaml_is_no_infrastructure(self):
        self.write("app/compose.yaml", "services:\n  web:\n    kind: x\n")
        self.write("app/openapi.yml", "openapi: 3.0.0\n  apiVersion: 1\n")
        self.assertEqual(self.selected("app"), {})

    @req("US-0003 AC-4", "REQ-0016")
    def test_git_repository_selects_gitleaks(self):
        self.write("app/README.md")
        self.assertNotIn("gitleaks", self.selected("app"))
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.assertIn("gitleaks", self.selected("app"))  # a folder inside the repository
        self.assertIn("gitleaks", self.selected())

    @req("US-0003 AC-5", "REQ-0016")
    def test_address_selects_zap_and_nuclei(self):
        chosen = self.selected("--url", "http://localhost:8080")
        self.assertEqual(sorted(chosen), ["Nuclei", "ZAP"])
        self.assertIn("http://localhost:8080", chosen["ZAP"])
        self.write("app/a.py")
        self.assertEqual(sorted(self.selected("app", "--url", "https://x.test")), ["Nuclei", "Semgrep", "ZAP"])

    @req("US-0003 AC-5", "REQ-0016")
    def test_without_address_the_output_says_why(self):
        result = self.run_scanners()
        self.assertNotIn("ZAP", self.selected())
        self.assertIn("ZAP, Nuclei: no address of the running application (--url)", result.stdout)

    @req("US-0003 AC-5")
    def test_unusable_address_or_arguments(self):
        for args in (("--url",), ("--url", ""), ("--url", "localhost"), ("--url", "http://"),
                     ("--url", "http://a", "--url", "http://b"), ("--port", "1"), ("a", "b")):
            with self.subTest(args=args):
                result = self.run_scanners(*args)
                self.assertEqual(result.returncode, 2)
                self.assertIn("Commands:", result.stdout)
                self.assertNotIn("Scanners:", result.stdout.split("Commands:")[0])

    @req("US-0003 AC-6", "REQ-0016")
    def test_own_files_findings_packages_and_build_output_do_not_count(self):
        for folder in (".git", ".spine", ".agents", "security-review", "node_modules", "vendor", "target",
                       "build", "dist", ".venv", "venv", "sub/node_modules"):
            self.write(f"app/{folder}/a.py")
            self.write(f"app/{folder}/package.json")
        self.write("app/env-of-any-name/pyvenv.cfg")
        self.write("app/env-of-any-name/lib/a.py")
        self.assertEqual(list(self.selected("app")), ["gitleaks"])  # app/.git makes app a repository
        self.assertEqual(self.selected(), {})  # security itself in .spine/

    @req("US-0003 AC-7")
    def test_nothing_detected_is_said(self):
        self.write("app/README.md")
        (self.root / "empty").mkdir()
        for folder in ("app", "empty"):
            with self.subTest(folder=folder):
                result = self.run_scanners(folder)
                self.assertEqual(result.returncode, 0)
                self.assertIn("No stack detected", result.stdout)
                self.assertEqual(self.selected(folder), {})

    @req("US-0003 AC-8")
    def test_folder_that_does_not_exist(self):
        self.write("file.py")
        for folder in ("missing", "file.py", ""):
            with self.subTest(folder=folder):
                result = self.run_scanners(folder)
                self.assertEqual(result.returncode, 1)
                self.assertIn("No such folder", result.stderr)
                self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
