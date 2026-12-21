"""Every working tree under .worktree/, created and removed by spine (hub US-0096)."""

from __future__ import annotations

import contextlib
import io
import os
import subprocess
from pathlib import Path

from support import ProjectTest, criterion

from docspine import worktree
from docspine.__main__ import main

ROOT = Path(__file__).resolve().parents[3]
ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.org",
           GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.org")


class Worktree(ProjectTest):
    def setUp(self):
        super().setUp()
        self.commit()

    def cli(self, *argv: str, root: Path = None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--root", str(root or self.root), "worktree", *argv])
        return code, out.getvalue(), err.getvalue()

    def git_in(self, where: Path, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=where, env=ENV, check=True, capture_output=True,
                              text=True).stdout

    def branches(self) -> str:
        return self.run_git("branch", "--format=%(refname:short)")

    def origin(self) -> Path:
        bare = self.root.parent / (self.root.name + "-origin.git")
        subprocess.run(["git", "clone", "-q", "--bare", str(self.root), str(bare)], check=True)
        self.addCleanup(lambda: subprocess.run(["rm", "-r", "-f", str(bare)]))
        self.run_git("remote", "add", "origin", str(bare))
        self.run_git("fetch", "-q", "origin")
        return bare

    @criterion("US-0096", "AC-1")
    def test_add_a_new_branch_from_the_main_branch(self):
        self.run_git("checkout", "-q", "-b", "elsewhere")
        self.commit({"docs/02-constraints.md": "# Randbedingungen\n\nNur hier.\n"})
        self.run_git("checkout", "-q", "main")
        code, out, err = self.cli("add", "story/US-0001")
        self.assertEqual(code, 0, err)
        target = self.root / ".worktree" / "story-US-0001"
        self.assertIn(f"worktree: {target}", out)
        self.assertIn(f"project: {target}", out)
        self.assertEqual(self.git_in(target, "branch", "--show-current").strip(), "story/US-0001")
        self.assertEqual(self.git_in(target, "rev-parse", "HEAD"), self.run_git("rev-parse", "main"))
        self.assertEqual(worktree.name("feat/a/b"), "feat-a-b")

    @criterion("US-0096", "AC-1")
    def test_add_from_a_ref(self):
        self.run_git("checkout", "-q", "-b", "elsewhere")
        self.commit({"docs/02-constraints.md": "# Randbedingungen\n\nNur hier.\n"})
        self.run_git("checkout", "-q", "main")
        code, _, err = self.cli("add", "feat/x", "--from", "elsewhere")
        self.assertEqual(code, 0, err)
        target = self.root / ".worktree" / "feat-x"
        self.assertEqual(self.git_in(target, "rev-parse", "HEAD"), self.run_git("rev-parse", "elsewhere"))

    @criterion("US-0096", "AC-1")
    def test_add_an_existing_local_branch(self):
        self.run_git("branch", "spec/thema")
        code, _, err = self.cli("add", "spec/thema")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.git_in(self.root / ".worktree" / "spec-thema", "branch", "--show-current").strip(),
                         "spec/thema")

    @criterion("US-0096", "AC-1")
    def test_add_takes_over_a_branch_from_origin(self):
        bare = self.origin()
        other = self.root.parent / (self.root.name + "-team")  # someone else's clone
        subprocess.run(["git", "clone", "-q", str(bare), str(other)], check=True)
        self.addCleanup(lambda: subprocess.run(["rm", "-r", "-f", str(other)]))
        self.git_in(other, "checkout", "-q", "-b", "feat/remote")
        (other / "docs/02-constraints.md").write_text("# Randbedingungen\n\nVom Team.\n", encoding="utf-8")
        self.git_in(other, "add", "-A")
        self.git_in(other, "commit", "-q", "-m", "team")
        self.git_in(other, "push", "-q", "origin", "feat/remote")
        self.run_git("fetch", "-q", "origin")
        self.assertNotIn("feat/remote", self.branches())
        code, _, err = self.cli("add", "feat/remote")
        self.assertEqual(code, 0, err)
        target = self.root / ".worktree" / "feat-remote"
        self.assertIn("Vom Team.", (target / "docs/02-constraints.md").read_text(encoding="utf-8"))
        self.assertEqual(self.run_git("rev-parse", "--abbrev-ref", "feat/remote@{upstream}").strip(),
                         "origin/feat/remote")

    @criterion("US-0096", "AC-1")
    def test_project_folder_in_a_subfolder_of_the_repository(self):
        sub = self.root / "proj"
        for path in list(self.root.iterdir()):
            if path.name != ".git":
                path.rename(sub / path.name) if sub.exists() else (sub.mkdir(), path.rename(sub / path.name))
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "moved")
        code, out, err = self.cli("add", "feat/sub", root=sub)
        self.assertEqual(code, 0, err)
        target = self.root / ".worktree" / "feat-sub"
        self.assertIn(f"worktree: {target}\n", out)
        self.assertIn(f"project: {target / 'proj'}", out)
        self.assertTrue((self.root / ".gitignore").is_file())
        self.assertFalse((sub / ".worktree").exists())

    @criterion("US-0096", "AC-2")
    def test_gitignore_written_once(self):
        _, out, _ = self.cli("add", "feat/a")
        self.assertIn("written: .gitignore", out)
        self.assertEqual((self.root / ".gitignore").read_text(encoding="utf-8"), ".worktree/\n")
        self.assertEqual(self.run_git("status", "--porcelain", "--untracked-files=all").strip(), "?? .gitignore")
        _, out, _ = self.cli("add", "feat/b")
        self.assertNotIn("written:", out)
        (self.root / ".gitignore").write_text("*.pyc", encoding="utf-8")
        self.cli("add", "feat/c")
        self.assertEqual((self.root / ".gitignore").read_text(encoding="utf-8"), "*.pyc\n.worktree/\n")

    @criterion("US-0096", "AC-2")
    def test_add_refused_when_the_folder_exists_or_the_branch_is_checked_out(self):
        (self.root / ".worktree" / "feat-a").mkdir(parents=True)
        code, _, err = self.cli("add", "feat/a")
        self.assertEqual(code, 2)
        self.assertIn("exists already", err)
        self.assertNotIn("feat/a", self.branches())
        self.assertFalse((self.root / ".gitignore").exists())
        code, _, err = self.cli("add", "main")
        self.assertEqual(code, 2)
        self.assertIn("main is checked out in", err)

    @criterion("US-0096", "AC-3")
    def test_remove_a_merged_worktree_and_its_branch(self):
        self.cli("add", "feat/a")
        target = self.root / ".worktree" / "feat-a"
        self.git_in(target, "commit", "-q", "--allow-empty", "-m", "work")
        self.run_git("merge", "-q", "--no-ff", "feat/a", "-m", "merge")
        code, out, err = self.cli("remove", "feat/a")
        self.assertEqual(code, 0, err)
        self.assertIn(f"removed: {target}", out)
        self.assertFalse(target.exists())
        self.assertNotIn("feat/a", self.branches())

    @criterion("US-0096", "AC-3")
    def test_remove_a_worktree_outside_of_worktree_folder(self):
        old = self.root.parent / (self.root.name + "-US-0001")
        self.run_git("worktree", "add", "-q", "-b", "story/US-0001", str(old))
        self.addCleanup(lambda: subprocess.run(["rm", "-r", "-f", str(old)]))
        code, out, err = self.cli("remove", "story/US-0001")
        self.assertEqual(code, 0, err)
        self.assertFalse(old.exists())

    @criterion("US-0096", "AC-3")
    def test_remove_refused_when_uncommitted_or_not_merged(self):
        self.cli("add", "feat/a")
        target = self.root / ".worktree" / "feat-a"
        self.git_in(target, "commit", "-q", "--allow-empty", "-m", "work")
        code, _, err = self.cli("remove", "feat/a")
        self.assertEqual(code, 2)
        self.assertIn("feat/a is not merged into main", err)
        self.run_git("merge", "-q", "--no-ff", "feat/a", "-m", "merge")
        (target / "neu.txt").write_text("x", encoding="utf-8")
        code, _, err = self.cli("remove", "feat/a")
        self.assertEqual(code, 2)
        self.assertIn("uncommitted changes", err)
        self.assertTrue(target.exists())
        self.assertIn("feat/a", self.branches())
        code, _, err = self.cli("remove", "feat/none")
        self.assertEqual(code, 2)
        self.assertIn("no working tree has feat/none", err)

    @criterion("US-0096", "AC-3")
    def test_remove_names_the_branch_on_the_remote(self):
        self.origin()
        self.cli("add", "feat/a")
        self.run_git("push", "-q", "origin", "feat/a")
        _, out, err = self.cli("remove", "feat/a")
        self.assertIn("hint: the branch is on the remote too; delete it there: git push origin --delete feat/a",
                      out, err)

    @criterion("US-0096", "AC-4")
    def test_method_standard_and_changelog(self):
        method = " ".join((ROOT / "specification/standard/en/METHOD.md").read_text(encoding="utf-8").split())
        self.assertIn("`python3 .spine/spine.pyz worktree add <branch>`", method)
        self.assertIn("`python3 .spine/spine.pyz worktree remove <branch>`", method)
        self.assertIn("`.worktree/`", method)
        self.assertNotIn("git worktree add ../", method)
        standard = " ".join((ROOT / "hub/standard/en/STANDARD.md").read_text(encoding="utf-8").split())
        self.assertIn("- `worktree add <branch> [--from <ref>]` —", standard)
        self.assertIn("- `worktree remove <branch>` —", standard)
        changelog = (ROOT / "hub/CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("hub US-0096", changelog[:changelog.index("## 0.56")])
