"""Working trees for parallel work, all in one place: `.worktree/<branch>` in the root of the
repository, named after the branch with `-` for `/` (hub US-0096, METHOD 2.7)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

from . import repo

FOLDER = ".worktree"
IGNORE = f"{FOLDER}/"


class WorktreeError(Exception):
    pass


def name(branch: str) -> str:
    """The folder of a branch: story/US-0001 -> story-US-0001."""
    return branch.strip("/").replace("/", "-")


def _run(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8")


def _top(root: Path) -> Path:
    run = _run(root, "rev-parse", "--show-toplevel")
    if run.returncode != 0:
        raise WorktreeError("not a Git repository: worktree needs one")
    return Path(run.stdout.strip())


def _main_tree(root: Path) -> Path:
    """The main working tree, where .worktree/ lies, also when called from a linked one."""
    run = _run(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    common = Path(run.stdout.strip()) if run.returncode == 0 else None
    if common is not None and common.name == ".git":
        return common.parent
    return _top(root)


def _checked_out(root: Path) -> List[Tuple[Path, Optional[str]]]:
    out = _run(root, "worktree", "list", "--porcelain").stdout
    found = []
    for block in out.split("\n\n"):
        lines = dict(line.split(" ", 1) for line in block.splitlines() if " " in line)
        if "worktree" in lines:
            branch = lines.get("branch", "")
            found.append((Path(lines["worktree"]),
                          branch[len("refs/heads/"):] if branch.startswith("refs/heads/") else None))
    return found


def _has(root: Path, ref: str) -> bool:
    return _run(root, "rev-parse", "--verify", "-q", ref).returncode == 0


def _ignore(top: Path) -> bool:
    """Put .worktree/ into .gitignore; True when the file was written."""
    path = top / ".gitignore"
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    if any(line.strip() in (FOLDER, IGNORE, "/" + FOLDER, "/" + IGNORE) for line in text.splitlines()):
        return False
    path.write_text(text + ("" if not text or text.endswith("\n") else "\n") + IGNORE + "\n", encoding="utf-8")
    return True


def add(root: Path, branch: str, main: Optional[str], start: Optional[str] = None) -> Tuple[Path, Path, List[str]]:
    """Create the working tree of `branch`; returns (its path, the project folder in it, files written)."""
    top = _main_tree(root)
    prefix = _run(root, "rev-parse", "--show-prefix").stdout.strip()
    target = top / FOLDER / name(branch)
    if target.exists():
        raise WorktreeError(f"{target} exists already")
    for path, other in _checked_out(root):
        if other == branch:
            raise WorktreeError(f"{branch} is checked out in {path} already")
    local = _has(root, f"refs/heads/{branch}")
    remote = _has(root, f"refs/remotes/origin/{branch}")
    if start is not None and local:
        raise WorktreeError(f"{branch} exists already; --from is for a new branch")
    if start is not None and not _has(root, start):
        raise WorktreeError(f"no commit, branch or tag '{start}' in the repository")
    if start is None and not local and not remote and main is None:
        raise WorktreeError("no main branch to start the new branch from; name one with --from")
    if local:
        args = [str(target), branch]
    elif start is None and remote:
        args = ["--track", "-b", branch, str(target), f"origin/{branch}"]
    else:
        args = ["-b", branch, str(target), start or main]
    run = _run(top, "worktree", "add", *args)
    if run.returncode != 0:
        raise WorktreeError((run.stderr.strip().splitlines() or ["git worktree add failed"])[-1])
    written = [".gitignore"] if _ignore(top) else []
    return target, target / prefix, written


def remove(root: Path, branch: str, main: Optional[str]) -> Tuple[Path, List[str]]:
    """Remove the working tree of `branch`, wherever it lies, and delete the branch; returns (its
    path, hints)."""
    found = [path for path, other in _checked_out(root) if other == branch]
    if not found:
        raise WorktreeError(f"no working tree has {branch} checked out")
    path = found[0]
    if path.resolve() == _main_tree(root).resolve():
        raise WorktreeError(f"{branch} is checked out in the main working tree, not in a worktree")
    here = Path(os.getcwd()).resolve()
    if here == path.resolve() or path.resolve() in here.parents:
        raise WorktreeError(f"this command runs inside {path}; run it from the main working tree")
    if repo.uncommitted(path):
        raise WorktreeError(f"{path} has uncommitted changes; commit or discard them first")
    if main is None or _run(root, "merge-base", "--is-ancestor", branch, main).returncode != 0:
        raise WorktreeError(f"{branch} is not merged into {main or 'the main branch'}; merge it first")
    run = _run(root, "worktree", "remove", str(path))
    if run.returncode != 0:
        raise WorktreeError((run.stderr.strip().splitlines() or ["git worktree remove failed"])[-1])
    _run(root, "branch", "-d", branch)
    hints = []
    if _has(root, f"refs/remotes/origin/{branch}"):
        hints.append(f"the branch is on the remote too; delete it there: git push origin --delete {branch}")
    return path, hints
