"""Build spine for delivery.

    python3 cli/build.py          builds cli/dist/spine.pyz
    python3 cli/build.py dist     runs the tests and evals of every module and the tests in the
                                  published sources and, if all pass, commits the delivery tree to
                                  the branch `dist` and the published sources to `public`
    python3 cli/build.py install <project>
                                  writes the delivery tree of the working copy into a
                                  project and sets up its spokes, to try an unreleased state there

One delivery for every module (ADR-0044, REQ-0159): the branch `dist` contains the hub and all
spokes, at their paths in a project, in one version; `dist` also writes the tag
`spine/v<version>`. A project uses only the spokes its profile names under `modules`;
`spine.pyz modules` sets them up. Projects install or update with the line `INSTALL` in
cli/docspine/version.py.

Published in flaechsig/docspine (ADR-0049): `dist`, and `public` as its `main`, the sources of each
version without what UNPUBLISHED names. The monorepo itself stays private.
"""

from __future__ import annotations

import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipapp
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
from docspine.version import BRANCH, PUBLIC, TAG  # noqa: E402  (one place, REQ-0174)
# every spoke is delivered together with the hub (ADR-0044, REQ-0159)
MONO = REPO.parent
SPEC = MONO / "specification"
IMPL = MONO / "implementation"
SEC = MONO / "security"
ACC = MONO / "acceptance"
DISC = MONO / "discovery"
# before a delivery: the tests and the grading of the example cases of every module, as the
# AGENTS.md of each module names them (US-0052 AC-7)
CHECKS = [
    ("hub", ["cli/run_tests.py"]),
    ("hub", ["evals/run_evals.py", "grade"]),
    ("specification", ["evals/run_evals.py", "grade"]),
    ("implementation", ["tests/run_tests.py"]),
    ("implementation", ["evals/run_evals.py", "grade"]),
    ("security", ["tools/run_tests.py"]),
    ("security", ["evals/run_evals.py", "grade"]),
    ("acceptance", ["cli/run_tests.py"]),  # grades the example cases as well
    ("discovery", ["evals/run_evals.py", "grade"]),
]
# the sources as flaechsig/docspine shows them, one commit per version on the branch PUBLIC
# (ADR-0049, REQ-0175): the checked-in state without the example cases with their sample projects
# and recorded runs, the trial runs against other projects and the settings of an IDE. The stored
# results of the example cases stay: they name cases and results, no content.
UNPUBLISHED = re.compile(r"(^|/)evals/(?!req-results\.json$)|(^|/)\.idea/|^acceptance/probe/")
# the tests every module runs in these sources as well (REQ-0176): its checks without the grading
# of the example cases, which are not there
PUBLIC_CHECKS = [check for check in CHECKS if "evals/run_evals.py" not in check[1]]
FIXED_TIME = 315532800  # 1980-01-01, the earliest time a ZIP file can store


def build(target: Path) -> Path:
    """The CLI as one file, including its embedded libraries."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp)
        shutil.copytree(HERE / "docspine", staging / "docspine",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        (staging / "__main__.py").write_text(
            "from docspine.__main__ import main\nraise SystemExit(main())\n", encoding="utf-8")
        # fixed timestamps, so that the same sources always give the same file
        for path in staging.rglob("*"):
            os.utime(path, (FIXED_TIME, FIXED_TIME))
        zipapp.create_archive(staging, target, interpreter="/usr/bin/env python3", compressed=True)
    return target


def _header_version(path: Path) -> str:
    first = path.read_text(encoding="utf-8").splitlines()[0]
    match = re.match(r"<!--\s*(?:spine|docspine)\s+(\S+)", first)
    if not match:
        raise SystemExit(f"{path.relative_to(REPO)} does not name its version in the first line")
    return match.group(1)


def version() -> str:
    """The version of everything docspine delivers (ADR-0017). Source: standard/en/STANDARD.md."""
    ver = _header_version(REPO / "standard/en/STANDARD.md")
    readme = _header_version(REPO / "standard/en/README.md")
    sys.path.insert(0, str(HERE))
    from docspine import __version__
    if readme != ver or __version__ != ver:
        raise SystemExit(f"versions differ: STANDARD.md {ver}, README.md {readme}, checker {__version__}")
    return ver


def _manifest(root: Path, folder: str, files: list) -> None:
    """MANIFEST of one module: what it delivered, so that an update knows what it owns (REQ-0117)."""
    path = root / folder / "MANIFEST"
    rel = path.relative_to(root).as_posix()
    path.write_text("\n".join(sorted(files + [rel])) + "\n", encoding="utf-8")


def _skills(target: Path, source: Path) -> list:
    out = []
    for skill in sorted(source.iterdir()):
        if (skill / "SKILL.md").is_file():
            shutil.copytree(skill, target / skill.name)
            out.append(skill.name)
    return out


def _files_below(root: Path, *paths: str) -> list:
    out = []
    for rel in paths:
        path = root / rel
        if path.is_symlink():  # .claude/skills points to the skills; listed as the link itself
            out.append(rel)
        elif path.is_dir():
            out += [p.relative_to(root).as_posix() for p in path.rglob("*") if p.is_file()]
        elif path.is_file():
            out.append(rel)
    return out


def _load(name: str, path: Path):
    """The build.py of a spoke, loaded under its own name next to this one."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def delivery_tree(root: Path) -> None:
    """Write the files of spine into a project, at their paths there (ADR-0044, REQ-0159): the
    hub in .spine/ with its skills in .agents/skills/, every spoke in .spine/<module>/ with its
    skills in .spine/<module>/skills/ and its manifest as .spine/<module>/spoke.yaml, each module
    with its own MANIFEST (REQ-0117). Which spokes a project uses, `spine.pyz modules` sets up."""
    spine = root / ".spine"
    spine.mkdir(parents=True)
    # the hub: always in use
    shutil.copy(REPO / "standard/en/STANDARD.md", spine / "STANDARD.md")
    shutil.copy(REPO / "standard/en/README.md", spine / "README.en.md")
    build(spine / "spine.pyz")
    shutil.copy(REPO / "LICENSE", spine / "LICENSE")
    shutil.copy(REPO / "CHANGELOG.md", spine / "CHANGELOG.md")
    hub_skills = _skills(root / ".agents/skills", REPO / "skills")
    (root / ".claude").mkdir()
    os.symlink("../.agents/skills", root / ".claude/skills")
    # specification
    (spine / "specification").mkdir()
    shutil.copy(SPEC / "standard/en/METHOD.md", spine / "specification/METHOD.md")
    _skills(spine / "specification/skills", SPEC / "skills")
    # implementation, with the integrations next to the skill that applies them
    (spine / "implementation").mkdir()
    _skills(spine / "implementation/skills", IMPL / "skills")
    shutil.copytree(IMPL / "integrations", spine / "implementation/skills/spine-build-connect/integrations")
    shutil.copy(IMPL / "spoke.yaml", spine / "implementation/spoke.yaml")
    # security, acceptance and discovery, each as its own build describes it
    _load("security_build", SEC / "tools" / "build.py").module_tree(spine / "security")
    _load("acceptance_build", ACC / "cli" / "build.py").module_tree(spine / "acceptance")
    _load("discovery_build", DISC / "tools" / "build.py").module_tree(spine / "discovery")

    _manifest(root, ".spine", _files_below(root, ".spine/STANDARD.md", ".spine/README.en.md", ".spine/spine.pyz",
                                           ".spine/LICENSE", ".spine/CHANGELOG.md", ".claude/skills",
                                           *[f".agents/skills/{n}" for n in hub_skills]))
    for module in ("specification", "implementation", "security", "acceptance", "discovery"):
        _manifest(root, f".spine/{module}", _files_below(root, f".spine/{module}"))


def install(project: Path, use=None) -> None:
    """Write the delivery tree into a project and set up its spokes, as the installation line
    `INSTALL` does (unpacking, then `spine.pyz modules`). `use` names the spokes in place of the
    profile, as if the profile named them (for tests and example cases of a spoke)."""
    unpack(project)
    from docspine import modules
    modules.setup(project, use)


def unpack(project: Path) -> None:
    """Write the delivery tree into a project, as unpacking the archive does (without `modules`,
    as the installation line of 0.25 and older)."""
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp) / "tree"
        delivery_tree(tree)
        for src in sorted(tree.rglob("*")):
            dst = project / src.relative_to(tree)
            if src.is_symlink():
                if not dst.is_symlink() and not dst.exists():
                    os.symlink(os.readlink(src), dst)
            elif src.is_dir():
                dst.mkdir(parents=True, exist_ok=True)
            else:
                shutil.copy2(src, dst)


def _git(*args: str, env=None, input=None, cwd=REPO) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True,
                          env=env, input=input).stdout.strip()


def preflight(checks=None, mono: Path = MONO) -> list:
    """Run the tests and evals of every module (US-0052 AC-7); returns the checks that failed."""
    failed = []
    for module, args in (CHECKS if checks is None else checks):
        print(f"{module}: python3 {' '.join(args)}", file=sys.stderr)
        run = subprocess.run([sys.executable, *args], cwd=mono / module, capture_output=True, text=True)
        if run.returncode != 0:
            tail = "\n".join((run.stdout + run.stderr).strip().splitlines()[-15:])
            failed.append(f"{module}: python3 {' '.join(args)} failed\n{tail}")
    return failed


def _top(repo: Path) -> Path:
    """The root of the repository: in a subfolder, git archive and update-index would work on
    that subfolder only."""
    return Path(_git("rev-parse", "--show-toplevel", cwd=repo))


def public_tree(repo: Path = REPO, commit: str = "HEAD") -> str:
    """The tree of the published sources: the checked-in state of `commit` without what
    UNPUBLISHED names (ADR-0049, REQ-0175)."""
    top = _top(repo)
    listing = _git("ls-tree", "-r", "-z", "--full-tree", commit, cwd=top)
    keep = [entry for entry in listing.split("\0")
            if entry and not UNPUBLISHED.search(entry.split("\t", 1)[1])]
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))
        _git("update-index", "-z", "--index-info", env=env, cwd=top,
             input="".join(entry + "\0" for entry in keep))
        return _git("write-tree", env=env, cwd=top)


def export(tree: str, target: Path, repo: Path = REPO) -> None:
    """Write a tree of the repository into a folder, as a clone of it has the files."""
    archive = subprocess.run(["git", "archive", "--format=tar", tree], cwd=_top(repo), check=True,
                             capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        # the filter of Python 3.12 and later; older versions extract as they always did
        tar.extractall(target, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))


def preflight_public(repo: Path = REPO, checks=None) -> list:
    """Run the tests of every module in the sources as `public` gets them, without the example
    cases (REQ-0176); returns the checks that failed."""
    with tempfile.TemporaryDirectory() as tmp:
        export(public_tree(repo), Path(tmp), repo)
        failed = preflight(PUBLIC_CHECKS if checks is None else checks, Path(tmp))
    return [f"in the published sources: {failure}" for failure in failed]


def dist(repo: Path = REPO, checks=None, mono: Path = MONO, public_checks=None) -> str:
    """Deliver: first every module's tests and evals, then the tests in the published sources,
    then the commits to `dist` and `public`. If anything is red, nothing is committed
    (US-0052 AC-7, REQ-0176)."""
    failed = preflight(checks, mono) or preflight_public(repo, public_checks)
    if failed:
        raise SystemExit("not delivered, red before the delivery:\n\n" + "\n\n".join(failed))
    return commit_dist(repo)


def commit_dist(repo: Path = REPO) -> str:
    """Commit the delivery tree of hub and all spokes to the branch `dist` and tag it
    `spine/v<version>`, and the published sources to the branch `public` (REQ-0175), without
    touching the working tree or other branches and tags (REQ-0159)."""
    ver = version()
    with tempfile.TemporaryDirectory() as tmp:
        tree_dir = Path(tmp) / "tree"
        delivery_tree(tree_dir)
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))
        _git("--work-tree", str(tree_dir), "add", "-A", ".", env=env, cwd=repo)
        tree = _git("write-tree", env=env, cwd=repo)
    parent = subprocess.run(["git", "rev-parse", "--verify", "-q", f"refs/heads/{BRANCH}"],
                            cwd=repo, capture_output=True, text=True).stdout.strip()
    if parent and _git("rev-parse", f"{parent}^{{tree}}", cwd=repo) == tree:
        return parent
    if parent:
        previous = re.match(r"(?:spine|docspine) (\S+)", _git("log", "-1", "--format=%s", parent, cwd=repo))
        if previous and previous.group(1) == ver:
            raise SystemExit(f"delivered files changed, but the version is still {ver}: "
                             "raise it and add a CHANGELOG.md entry (ADR-0017)")
    if subprocess.run(["git", "rev-parse", "--verify", "-q", f"refs/tags/{TAG}{ver}"],
                      cwd=repo, capture_output=True).returncode == 0:
        raise SystemExit(f"tag {TAG}{ver} already exists: raise the version (ADR-0017)")
    source = _git("rev-parse", "--short", "HEAD", cwd=repo)
    args = ["commit-tree", tree] + (["-p", parent] if parent else [])
    commit = _git(*args, input=f"spine {ver} (from {source})\n", cwd=repo)
    public = _commit_public(repo, ver, source)
    _git("update-ref", f"refs/heads/{BRANCH}", commit, cwd=repo)
    if public:
        _git("update-ref", f"refs/heads/{PUBLIC}", public, cwd=repo)
    _git("tag", f"{TAG}{ver}", commit, cwd=repo)
    return commit


def _commit_public(repo: Path, ver: str, source: str):
    """The commit of the published sources on `public`, whose only parent is the previous commit
    of `public`, never a commit of the monorepo (ADR-0049, REQ-0175); None if they are unchanged."""
    tree = public_tree(repo)
    parent = subprocess.run(["git", "rev-parse", "--verify", "-q", f"refs/heads/{PUBLIC}"],
                            cwd=repo, capture_output=True, text=True).stdout.strip()
    if parent and _git("rev-parse", f"{parent}^{{tree}}", cwd=repo) == tree:
        return None
    args = ["commit-tree", tree] + (["-p", parent] if parent else [])
    message = (f"spine {ver}\n\nThe sources of spine {ver} (from {source}), without the example cases,\n"
               "the trial runs and the settings of an IDE (hub ADR-0049).\n")
    return _git(*args, input=message, cwd=repo)


if __name__ == "__main__":
    out = build(HERE / "dist" / "spine.pyz")
    print(f"built {out.relative_to(REPO)}", file=sys.stderr)
    if sys.argv[1:2] == ["install"] and len(sys.argv) == 3:
        install(Path(sys.argv[2]).resolve())
        print(f"installed spine {version()} (working copy) into {sys.argv[2]}", file=sys.stderr)
    if sys.argv[1:] == ["dist"]:
        commit = dist()
        public = _git("rev-parse", "--short", f"refs/heads/{PUBLIC}")
        print(f"branch {BRANCH} at {commit[:10]}, {PUBLIC} at {public} (spine {version()})", file=sys.stderr)
