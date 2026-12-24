from __future__ import annotations

import ast
import contextlib
import io
import subprocess
import sys
import tempfile
from pathlib import Path

from support import REQUIREMENT, STORY, ProjectTest, criterion, replace, req

from docspine import project, render
from docspine.__main__ import main

CLI = Path(__file__).resolve().parents[1]


def run_main(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(args))
    return code, out.getvalue(), err.getvalue()


@criterion("US-0063", "AC-1")
class IdsRejected(ProjectTest):
    def test_render_and_check_with_an_id(self):
        self.write({})
        for command in ("render", "check", "migrate", "modules", "version"):
            before = {p: p.read_text(encoding="utf-8") for p in self.root.rglob("*.md")}
            code, out, err = run_main("--root", str(self.root), command, "US-0001")
            self.assertEqual(code, 2, command)
            self.assertIn(f"{command} takes no IDs (US-0001); it always works on the whole project", err)
            self.assertEqual({p: p.read_text(encoding="utf-8") for p in self.root.rglob("*.md")}, before, command)

    def test_commands_with_ids_still_take_them(self):
        code, out, _ = run_main("explain", "34")
        self.assertEqual(code, 0)
        self.assertIn("criterion-not-proven", out)


@criterion("US-0063", "AC-2")
class OptionsRejected(ProjectTest):
    """An option that a command does not process is refused through the real process, before
    anything is written (found by deskspine: `render --dry-run` wrote anyway)."""

    def spine(self, *argv: str):
        done = subprocess.run([sys.executable, "-m", "docspine", "--root", str(self.root), *argv],
                              capture_output=True, text=True, env={"PYTHONPATH": str(CLI), "PATH": "/usr/bin:/bin"})
        return done.returncode, done.stdout, done.stderr

    def test_render_with_dry_run_writes_nothing(self):
        self.write({})
        readme = self.root / "docs/01-goals/README.md"
        self.assertFalse(readme.exists())
        code, out, err = self.spine("render", "--dry-run")
        self.assertEqual(code, 2, out + err)
        self.assertIn("spine: --dry-run belongs to migrate, decide and archive, not to render", err)
        self.assertFalse(readme.exists())   # nothing written

    def test_other_options_name_their_commands(self):
        self.write({})
        for argv, message in ((("check", "--complete"), "--complete belongs to render, not to check"),
                              (("check", "--now"), "--now belongs to version, not to check"),
                              (("render", "--by", "ADR-0001"), "--by belongs to decide and archive, not to render"),
                              (("version", "--without-tests"), "--without-tests belongs to check, render"),
                              (("render", "--at", "main"), "--at belongs to query and export, not to render")):
            with self.subTest(argv=argv):
                code, out, err = self.spine(*argv)
                self.assertEqual(code, 2, out + err)
                self.assertIn(message, err)

    def test_options_of_the_command_still_work(self):
        self.write({})
        code, out, err = self.spine("render", "--complete")
        self.assertEqual(code, 0, out + err)
        code, out, err = self.spine("check", "--without-tests")
        self.assertEqual(code, 0, out + err)


@req("REQ-0012")
class ExitStatus(ProjectTest):
    def test_errors_give_non_zero_exit(self):
        self.write({"docs/01-goals/stories/US-0001.md": replace(STORY, "epic: E-CORE", "epic: E-X")})
        code, out, _ = run_main("--root", str(self.root), "check")
        self.assertEqual(code, 1)
        self.assertIn("error 3", out)

    def test_no_errors_give_zero_exit(self):
        self.write({})
        run_main("--root", str(self.root), "render")
        code, out, _ = run_main("--root", str(self.root), "check")
        self.assertEqual((code, out.strip()), (0, "OK"))


@req("REQ-0033")
class WithoutTests(ProjectTest):
    IMPLEMENTED = replace(REQUIREMENT, "status: planned", "status: implemented")

    def test_skips_checks_that_need_test_results(self):
        self.write({"docs/01-goals/requirements/REQ-0001.md": self.IMPLEMENTED,
                    "a/req-results.json": '{"results": [{"req": "REQ-0099", "result": "passed"}]}'})
        run_main("--root", str(self.root), "render")
        code, out, _ = run_main("--root", str(self.root), "--without-tests", "check")
        self.assertEqual(code, 0)
        self.assertIn("without test results", out)
        code, out, _ = run_main("--root", str(self.root), "check")
        self.assertEqual(code, 1)
        self.assertIn("error 8", out)
        self.assertIn("error 10", out)

    def test_other_checks_still_run(self):
        self.write({"docs/01-goals/stories/US-0001.md": replace(STORY, "epic: E-CORE", "epic: E-X")})
        run_main("--root", str(self.root), "render")
        code, out, _ = run_main("--root", str(self.root), "--without-tests", "check")
        self.assertEqual(code, 1)
        self.assertIn("error 3", out)


@req("REQ-0013")
class StatusOverview(ProjectTest):
    def test_status_region_written(self):
        self.write({"docs/01-goals/stories/US-0002.md":
                    STORY.replace("US-0001", "US-0002").replace("status: open", "status: verified")
                    .replace("[REQ-0001]", "[]") + "evidence: []\n"})
        render.run(project.load(self.root))
        text = (self.root / "docs/01-goals/README.md").read_text(encoding="utf-8")
        self.assertIn("<!-- generated:status -->", text)
        self.assertNotIn("| Stories |", text)  # no counts per status (hub US-0091)
        self.assertIn("## [E-CORE](epics/E-CORE.md) — Core", text)
        self.assertIn("Status: 🟡 in progress", text)
        self.assertIn("| [US-0001](stories/US-0001.md) | First story | ⚪ open |", text)

    def test_hand_written_text_is_kept(self):
        self.write({"docs/01-goals/README.md": "# Goals\n\nIntro.\n\n<!-- generated:status -->\nold\n<!-- /generated -->\n"})
        render.run(project.load(self.root))
        text = (self.root / "docs/01-goals/README.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Goals\n\nIntro.\n"))
        self.assertNotIn("old", text)

    def test_project_language(self):
        self.write({".spine/PROFILE.md": "---\ndocspine: 0.1\nlanguage: de\n---\n"})
        render.run(project.load(self.root))
        self.assertIn("⚪ offen", (self.root / "docs/01-goals/README.md").read_text(encoding="utf-8"))

    def test_render_is_stable(self):
        self.write({})
        render.run(project.load(self.root))
        self.assertEqual(render.run(project.load(self.root)), [])


@req("REQ-0014")
class EpicStories(ProjectTest):
    def test_stories_region_written(self):
        self.write({})
        render.run(project.load(self.root))
        text = (self.root / "docs/01-goals/epics/E-CORE.md").read_text(encoding="utf-8")
        self.assertIn("<!-- generated:stories -->\n- [US-0001](../stories/US-0001.md) — First story\n<!-- /generated -->", text)

    def test_region_added_if_missing(self):
        self.write({"docs/01-goals/epics/E-CORE.md": "---\nid: E-CORE\ntitle: Core\n---\n\n# E-CORE\n"})
        render.run(project.load(self.root))
        text = (self.root / "docs/01-goals/epics/E-CORE.md").read_text(encoding="utf-8")
        self.assertIn("## Stories\n\n<!-- generated:stories -->", text)


@req("REQ-0015")
class SingleFile(ProjectTest):
    def test_runs_as_single_file_without_installed_packages(self):
        sys.path.insert(0, str(CLI))
        import build
        self.write({})
        with tempfile.TemporaryDirectory() as tmp:
            pyz = build.build(Path(tmp) / "docspine.pyz")
            # -I: isolated, -S: no site-packages, so a system-wide PyYAML is not visible
            cmd = [sys.executable, "-I", "-S", str(pyz), "--root", str(self.root)]
            subprocess.run(cmd + ["render"], capture_output=True, text=True, check=True)
            proc = subprocess.run(cmd + ["check"], capture_output=True, text=True)
        self.assertEqual((proc.returncode, proc.stdout.strip()), (0, "OK"), proc.stderr)

    def test_syntax_is_python_3_9(self):
        for path in sorted((CLI / "docspine").rglob("*.py")):
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path), feature_version=(3, 9))
