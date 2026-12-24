"""What the checker asks Git: is the project in a repository, which is the main branch, and
what did a file look like there and in the commits since (STANDARD 2.6, REQ-0104, REQ-0105,
REQ-0106), and what other working trees and branches hold (REQ-0173, US-0069)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable, Dict, Iterable, List, NamedTuple, Optional, Tuple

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


def current_branch(root: Path) -> str:
    return (_git(root, "branch", "--show-current") or "").strip()


def uncommitted(root: Path) -> List[str]:
    """Paths (relative to the repository) that are changed and not committed, or new and not
    ignored (hub US-0088)."""
    out = _git(root, "status", "--porcelain", "--untracked-files=all") or ""
    return [line[3:] for line in out.splitlines() if line.strip()]


def contains(root: Path, ancestor: str) -> bool:
    """HEAD contains `ancestor`."""
    return _git(root, "merge-base", "--is-ancestor", ancestor, "HEAD") is not None


def merge_base(root: Path, branch: str) -> Optional[str]:
    """The commit where HEAD left `branch`; HEAD itself on the branch."""
    out = _git(root, "merge-base", "HEAD", branch)
    return out.strip() if out else None


def commits_since(root: Path, base: str, folders: Iterable[str]) -> List[Tuple[str, List[str]]]:
    """(commit, changed paths relative to `root`) of every commit after `base` up to HEAD that
    touches the folders, oldest first. A merge names the paths that differ from every parent
    (combined diff, US-0085)."""
    out = _git(root, "log", "--reverse", "--format=commit %H", "--name-only", "-c", "--relative",
               f"{base}..HEAD", "--", *folders) or ""
    commits: List[Tuple[str, List[str]]] = []
    for line in out.splitlines():
        if line.startswith("commit "):
            commits.append((line[7:].strip(), []))
        elif line.strip() and commits:
            commits[-1][1].append(line.strip())
    return commits


def parents(root: Path, commits: Iterable[str]) -> Dict[str, List[str]]:
    """commit -> its parents, as recorded, without the simplification of a path-limited log (US-0085)."""
    commits = list(dict.fromkeys(commits))
    if not commits:
        return {}
    out = _git(root, "log", "--no-walk=unsorted", "--format=%H %P", *commits) or ""
    return {parts[0]: parts[1:] for parts in (line.split() for line in out.splitlines()) if parts}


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


def branch_files(root: Path, folder: str) -> List[Tuple[str, str]]:
    """(branch, name) of the files in `folder` (relative to `root`) on every local branch."""
    branches = (_git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads") or "").split()
    prefix = (_git(root, "rev-parse", "--show-prefix") or "").strip()
    out: List[Tuple[str, str]] = []
    for branch in branches:
        listing = _git(root, "ls-tree", "--name-only", f"{branch}:{prefix}{folder}") or ""
        out += [(branch, line.strip()) for line in listing.splitlines() if line.strip()]
    return out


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


def changed_here(root: Path, main: str, own: Callable[[str], str] = lambda text: text) -> List[str]:
    """Paths under docs/ (relative to `root`) changed since HEAD left `main`, uncommitted ones
    included; only those whose own text, `own` of it, changed (US-0098)."""
    base = merge_base(root, main)
    if not base:
        return []
    return _differ(root, list(dict.fromkeys(_changed(root, base) + _untracked(root))), base, None, own)


def other_branches(root: Path, main: str, own: Callable[[str], str] = lambda text: text) -> Dict[str, List[str]]:
    """{branch: paths under docs/ changed on it} for every local branch other than the current one
    and `main`: its commits since it parted from HEAD unless it is merged into `main`, and its
    uncommitted changes where it is checked out (US-0069); only paths whose own text, `own` of
    it, changed (US-0098). Branches without changes and the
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
            paths += _differ(root, _changed(root, base, branch), base, branch, own)
        where = checked_out.get(branch)
        if where is not None and where.is_dir():
            paths += _differ(where, list(dict.fromkeys(_changed(where, "HEAD") + _untracked(where))), "HEAD", None, own)
        if not paths:
            continue
        result[branch] = list(dict.fromkeys(paths))
    return result


class Work(NamedTuple):
    """What a branch does: the paths under docs/ it changes, the working tree it is checked out in
    or None, and the lines it adds outside docs/, .spine/ and the skills docspine installs
    (hub ADR-0052, US-0081); the remote of a remote-tracking branch or None, and the author and
    date of its last commit (US-0087)."""
    paths: List[str]
    worktree: Optional[Path]
    added: List[str]
    remote: Optional[str] = None
    author: Optional[str] = None
    date: Optional[str] = None


def _branches(root: Path, main: str) -> List[Tuple[str, Optional[str], str, str]]:
    """(name, remote or None, author, date) of every local branch and every remote-tracking branch,
    without <remote>/HEAD, the main branch of a remote and the branches of the delivery (US-0087).
    Only what lies in the repository: nothing is fetched."""
    remotes = set((_git(root, "remote") or "").split())
    out = _git(root, "for-each-ref", "--format=%(refname)%00%(authorname)%00%(authordate:iso-strict)%00%(symref)",
               "refs/heads", "refs/remotes") or ""
    found = []
    for line in out.splitlines():
        ref, author, date, symref = (line.split("\0") + ["", "", ""])[:4]
        if ref.startswith("refs/heads/"):
            found.append((ref[len("refs/heads/"):], None, author, date))
            continue
        if symref or not ref.startswith("refs/remotes/"):
            continue
        name = ref[len("refs/remotes/"):]
        remote = next((r for r in sorted(remotes, key=len, reverse=True) if name.startswith(r + "/")), None)
        if remote is None:
            continue
        short = name[len(remote) + 1:]
        if short in ("HEAD", main) or short in DELIVERY:
            continue
        found.append((name, remote, author, date))
    return found


# outside the documentation and what docspine installs: lines added there tie a branch to a story
# (hub ADR-0052, US-0081 AC-1)
_OUTSIDE_DOCS = (".", ":(exclude)docs", ":(exclude).spine",
                 ":(exclude).agents/skills/spine-*", ":(exclude).claude/skills/spine-*")
_UNTRACKED_LIMIT = 1_000_000


def _added(root: Path, *revisions: str) -> List[str]:
    out = _git(root, "diff", "-U0", "--no-color", "--no-ext-diff", "--relative", *revisions,
               "--", *_OUTSIDE_DOCS) or ""
    return [line[1:] for line in out.splitlines() if line.startswith("+") and not line.startswith("+++")]


def _untracked_lines(root: Path) -> List[str]:
    out = _git(root, "ls-files", "--others", "--exclude-standard", "--", *_OUTSIDE_DOCS) or ""
    lines: List[str] = []
    for rel in (line.strip() for line in out.splitlines() if line.strip()):
        path = root / rel
        try:
            if path.is_file() and path.stat().st_size <= _UNTRACKED_LIMIT:
                lines += path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
    return lines


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def _differ(root: Path, paths: List[str], old: str, new: Optional[str], own: Callable[[str], str]) -> List[str]:
    """The paths whose own text differs between `old` and `new`, two refs, or the working tree for
    None; `own` drops what render writes (US-0081 AC-2)."""
    texts = blobs(root, [(ref, p) for p in paths for ref in ((old, new) if new else (old,))])
    def text(ref: Optional[str], p: str) -> str:
        return texts.get((ref, p), "") if ref else _read(root / p)
    return [p for p in paths if own(text(old, p)) != own(text(new, p))]


def work(root: Path, main: str, own: Callable[[str], str] = lambda text: text) -> Dict[str, Work]:
    """{branch: Work} for every local branch other than `main` and the branches of the delivery,
    the current one included: its commits since it parted from `main` unless it is merged into
    `main`, and its uncommitted changes and new files where it is checked out (hub ADR-0050,
    ADR-0052, US-0077, US-0080). A path counts only if its own text, `own` of it, changed; while
    a merge is pending in a working tree, uncommitted changes count only where they also differ
    from the commit merged in (US-0081). A branch that changes and adds nothing is listed too: its
    name may tie it to a story."""
    current = (_git(root, "branch", "--show-current") or "").strip()
    toplevel = Path((_git(root, "rev-parse", "--show-toplevel") or str(root)).strip())
    prefix = (_git(root, "rev-parse", "--show-prefix") or "").strip()
    checked_out = {branch: path for path, branch in worktrees(root) if branch}
    if current:
        checked_out[current] = toplevel / prefix
    result: Dict[str, Work] = {}
    trunk: Optional[set] = None
    for branch, remote, author, date in _branches(root, main):
        if branch == main or branch in DELIVERY:
            continue
        paths: List[str] = []
        added: List[str] = []
        merged = _git(root, "merge-base", "--is-ancestor", branch, main) is not None
        if merged:
            # A branch without commits of its own points at a commit of the main branch itself:
            # created, not merged; merges are made with --no-ff (METHOD 2.7, US-0080 AC-1).
            if trunk is None:
                trunk = set((_git(root, "rev-list", "--first-parent", main) or "").split())
            merged = (_git(root, "rev-parse", branch) or "").strip() not in trunk
        if not merged:
            base = (_git(root, "merge-base", main, branch) or "").strip()
            if base:
                paths += _differ(root, _changed(root, base, branch), base, branch, own)
                added += _added(root, base, branch)
        where = checked_out.get(branch) if remote is None else None
        if where is not None and where.is_dir():
            candidates = list(dict.fromkeys(_changed(where, "HEAD") + _untracked(where)))
            changed = _differ(where, candidates, "HEAD", None, own)
            lines = _added(where, "HEAD")
            if _git(where, "rev-parse", "-q", "--verify", "MERGE_HEAD") is not None:
                changed = _differ(where, changed, "MERGE_HEAD", None, own)
                theirs = set(_added(where, "MERGE_HEAD"))
                lines = [line for line in lines if line in theirs]
            paths += changed
            added += lines + _untracked_lines(where)
        if merged and not paths and not added:
            continue  # merged and nothing open: no work, whatever its name
        result[branch] = Work(list(dict.fromkeys(paths)), where, added, remote, author, date)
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
