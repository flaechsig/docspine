"""What the checker asks Git: is the project in a repository, which is the main branch, and
what did a file look like there and in the commits since (STANDARD 2.6, REQ-0104, REQ-0105,
REQ-0106), and what other working trees and branches hold (REQ-0173, US-0069)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from .version import BRANCH, PUBLIC

# the branches build.py dist writes: deliveries, never worked on. public shares its history with
# main up to docspine 0.23 and changes every file after it (ADR-0049, US-0074 AC-4).
DELIVERY = (BRANCH, PUBLIC)


def _git(root: Path, *args: str, stdin: Optional[str] = None) -> Optional[str]:
    try:
        run = subprocess.run(["git", "-C", str(root), *args], input=stdin, capture_output=True,
                             text=True, encoding="utf-8")
    except OSError:  # git not installed
        return None
    return run.stdout if run.returncode == 0 else None


def is_repository(root: Path) -> bool:
    return (_git(root, "rev-parse", "--is-inside-work-tree") or "").strip() == "true"


def uncommitted(root: Path) -> List[str]:
    """Paths with changes not yet committed, untracked files included (REQ-0110)."""
    out = _git(root, "status", "--porcelain")
    return [line[3:] for line in (out or "").splitlines() if line.strip()]


def files(root: Path) -> List[str]:
    """Paths relative to `root` of the files Git tracks or would track below it (US-0078)."""
    out = _git(root, "ls-files", "--cached", "--others", "--exclude-standard") or ""
    return [line for line in out.splitlines() if line.strip()]


def _exists(root: Path, ref: str) -> bool:
    return _git(root, "rev-parse", "--verify", "--quiet", ref) is not None


def main_branch(root: Path, profile: dict) -> Optional[str]:
    """`main_branch` from the profile, else the target of origin/HEAD, else main, else master."""
    named = str(profile.get("main_branch") or "").strip()
    if named:
        return named
    head = (_git(root, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD") or "").strip()
    if head:
        return head.split("/", 1)[1] if head.startswith("origin/") else head
    for candidate in ("main", "master"):
        if _exists(root, f"refs/heads/{candidate}"):
            return candidate
    return None


def merge_base(root: Path, branch: str) -> Optional[str]:
    """The commit where HEAD left `branch`; HEAD itself on the branch."""
    out = _git(root, "merge-base", "HEAD", branch)
    return out.strip() if out else None


def commits_since(root: Path, base: str, folders: Iterable[str]) -> List[Tuple[str, List[str]]]:
    """(commit, changed paths relative to `root`) of every commit after `base` up to HEAD that
    touches the folders, oldest first."""
    out = _git(root, "log", "--reverse", "--format=commit %H", "--name-only", "--relative",
               f"{base}..HEAD", "--", *folders) or ""
    commits: List[Tuple[str, List[str]]] = []
    for line in out.splitlines():
        if line.startswith("commit "):
            commits.append((line[7:].strip(), []))
        elif line.strip() and commits:
            commits[-1][1].append(line.strip())
    return commits


def blobs(root: Path, wanted: Iterable[Tuple[str, str]]) -> Dict[Tuple[str, str], str]:
    """The content of (ref, path) pairs, paths relative to `root`; missing ones are left out."""
    wanted = list(dict.fromkeys(wanted))
    if not wanted:
        return {}
    prefix = (_git(root, "rev-parse", "--show-prefix") or "").strip()
    request = "".join(f"{ref}:{prefix}{path}\n" for ref, path in wanted)
    out = subprocess.run(["git", "-C", str(root), "cat-file", "--batch"], input=request.encode("utf-8"),
                         capture_output=True).stdout
    result: Dict[Tuple[str, str], str] = {}
    pos = 0
    for key in wanted:
        end = out.index(b"\n", pos)
        header = out[pos:end].decode("utf-8")
        pos = end + 1
        if header.endswith(" missing"):
            continue
        size = int(header.rsplit(" ", 1)[1])
        result[key] = out[pos:pos + size].decode("utf-8")
        pos += size + 1
    return result


def files_on(root: Path, ref: str, paths: Iterable[str]) -> Dict[str, str]:
    """The content of files on `ref`, by their path relative to `root`; missing files are left out."""
    if not _exists(root, ref):
        return {}
    return {path: text for (_, path), text in blobs(root, [(ref, p) for p in paths]).items()}


def commit_of(root: Path, ref: str) -> Optional[str]:
    """The commit a commit, branch or tag names; None if the repository has no such ref (US-0076)."""
    out = _git(root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    return out.strip() if out else None


def names_on(root: Path, ref: str, folder: str) -> List[str]:
    """The names of the files in `folder` (relative to `root`) as committed on `ref`."""
    prefix = (_git(root, "rev-parse", "--show-prefix") or "").strip()
    out = _git(root, "ls-tree", "--name-only", f"{ref}:{prefix}{folder}") or ""
    return [line.strip() for line in out.splitlines() if line.strip()]


def files_on_branches(root: Path, folder: str) -> List[str]:
    """The names of the files in `folder` (relative to `root`) on every local branch."""
    branches = (_git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads") or "").split()
    prefix = (_git(root, "rev-parse", "--show-prefix") or "").strip()
    names: List[str] = []
    for branch in branches:
        out = _git(root, "ls-tree", "--name-only", f"{branch}:{prefix}{folder}") or ""
        names += [line.strip() for line in out.splitlines() if line.strip()]
    return names


def worktrees(root: Path) -> List[Tuple[Path, Optional[str]]]:
    """(the project folder in each other working tree of the repository, its branch or None)."""
    out = _git(root, "worktree", "list", "--porcelain") or ""
    prefix = (_git(root, "rev-parse", "--show-prefix") or "").strip()
    own = Path((_git(root, "rev-parse", "--show-toplevel") or str(root)).strip()).resolve()
    found: List[Tuple[Path, Optional[str]]] = []
    for block in out.split("\n\n"):
        lines = dict(line.split(" ", 1) for line in block.splitlines() if " " in line)
        if "worktree" not in lines or Path(lines["worktree"]).resolve() == own:
            continue
        branch = lines.get("branch", "")
        found.append((Path(lines["worktree"]) / prefix,
                      branch[len("refs/heads/"):] if branch.startswith("refs/heads/") else None))
    return found


def files_in_worktrees(root: Path, folder: str) -> List[str]:
    """The names of the files in `folder` (relative to `root`) in every other working tree,
    committed or not (REQ-0173)."""
    names: List[str] = []
    for path, _ in worktrees(root):
        if (path / folder).is_dir():
            names += [f.name for f in (path / folder).iterdir() if f.is_file()]
    return names


def _changed(root: Path, *revisions: str) -> List[str]:
    out = _git(root, "diff", "--name-only", "--relative", *revisions, "--", "docs") or ""
    return [line.strip() for line in out.splitlines() if line.strip()]


def _untracked(root: Path) -> List[str]:
    out = _git(root, "ls-files", "--others", "--exclude-standard", "--", "docs") or ""
    return [line.strip() for line in out.splitlines() if line.strip()]


def changed_here(root: Path, main: str) -> List[str]:
    """Paths under docs/ (relative to `root`) changed since HEAD left `main`, uncommitted ones included."""
    base = merge_base(root, main)
    return _changed(root, base) + _untracked(root) if base else []


def other_branches(root: Path, main: str) -> Dict[str, List[str]]:
    """{branch: paths under docs/ changed on it} for every local branch other than the current one
    and `main`: its commits since it parted from HEAD unless it is merged into `main`, and its
    uncommitted changes where it is checked out (US-0069). Branches without changes and the
    branches of the delivery are left out."""
    current = (_git(root, "branch", "--show-current") or "").strip()
    checked_out = {branch: path for path, branch in worktrees(root) if branch}
    result: Dict[str, List[str]] = {}
    for branch in (_git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads") or "").split():
        if branch in (current, main) or branch in DELIVERY:
            continue
        paths: List[str] = []
        base = (_git(root, "merge-base", "HEAD", branch) or "").strip()
        if base and _git(root, "merge-base", "--is-ancestor", branch, main) is None:
            paths += _changed(root, base, branch)
        where = checked_out.get(branch)
        if where is not None and where.is_dir():
            paths += _changed(where, "HEAD") + _untracked(where)
        if not paths:
            continue
        result[branch] = list(dict.fromkeys(paths))
    return result


def work(root: Path, main: str) -> Dict[str, Tuple[List[str], Optional[Path]]]:
    """{branch: (paths under docs/ it changes, the working tree it is checked out in or None)} for
    every local branch other than `main` and the branches of the delivery, the current one
    included: its commits since it parted from `main` unless it is merged into `main`, and its
    uncommitted changes where it is checked out (hub ADR-0050, US-0077)."""
    current = (_git(root, "branch", "--show-current") or "").strip()
    own = Path((_git(root, "rev-parse", "--show-toplevel") or str(root)).strip())
    prefix = (_git(root, "rev-parse", "--show-prefix") or "").strip()
    checked_out = {branch: path for path, branch in worktrees(root) if branch}
    if current:
        checked_out[current] = own / prefix
    result: Dict[str, Tuple[List[str], Optional[Path]]] = {}
    for branch in (_git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads") or "").split():
        if branch == main or branch in DELIVERY:
            continue
        paths: List[str] = []
        if _git(root, "merge-base", "--is-ancestor", branch, main) is None:
            base = (_git(root, "merge-base", main, branch) or "").strip()
            if base:
                paths += _changed(root, base, branch)
        where = checked_out.get(branch)
        if where is not None and where.is_dir():
            paths += _changed(where, "HEAD") + _untracked(where)
        if paths:
            result[branch] = (list(dict.fromkeys(paths)), where)
    return result


def changes_since(root: Path, base: str, folder: str) -> List[Tuple[str, str, List[Tuple[str, str]]]]:
    """(commit, value of the trailer Spoke or "", [(status, path)]) of every commit after `base`
    up to HEAD, oldest first; paths relative to `root`, limited to `folder`."""
    out = _git(root, "log", "--reverse", "--format=commit %H%x00%(trailers:key=Spoke,valueonly,separator=%x2C)",
               "--name-status", "--relative", f"{base}..HEAD", "--", folder) or ""
    commits: List[Tuple[str, str, List[Tuple[str, str]]]] = []
    for line in out.splitlines():
        if line.startswith("commit "):
            sha, _, spoke = line[7:].partition("\x00")
            commits.append((sha.strip(), spoke.strip(), []))
        elif line.strip() and commits:
            parts = line.split("\t")
            commits[-1][2].append((parts[0], parts[-1]))
    return commits
