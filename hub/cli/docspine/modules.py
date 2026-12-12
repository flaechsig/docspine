"""Command `modules`: set up the spokes a project uses (ADR-0044).

One installation brings the hub and every spoke. Each spoke lies in `.spine/<module>/`, with its
skills in `.spine/<module>/skills/` and its manifest as `.spine/<module>/spoke.yaml`. What the agent
uses is only what is set up:

- the skills of the hub, always (`.agents/skills/spine-init`, `-adopt`, `-update`, delivered there);
- the skills of every spoke the profile names under `modules`, copied to `.agents/skills/`, and
  its manifest, copied to `.spine/spokes/<module>.yaml`;
- files a spoke places in the project once it is used, from `.spine/<module>/root/` (for
  security the `.gitignore` of `logs/` and `certs/`), only where they do not exist yet.

The skills and the manifest of a spoke that is not named are removed. A spoke removes only skill
folders named `spine-<short name>` or with its own prefix `spine-<short name>-` (ADR-0038,
ADR-0047, REQ-0171); nothing removes `spine-*` as a whole, and project skills stay.

Without `modules` in the profile, specification and implementation are used, as the download
spine had them up to 0.25, together with every spoke that is already set up (its manifest is in
`.spine/spokes/`), so that an update does not take a tool away from a project that installed it
on its own before (US-0052 AC-3).
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import agents, frontmatter

# the spokes and the short names of their skills (ADR-0038)
SPOKES: Dict[str, str] = {"specification": "spec", "implementation": "build",
                          "security": "sec", "acceptance": "accept", "discovery": "discover"}
DEFAULT = ["specification", "implementation"]
CONFIG = Path(".spine")
SKILLS = Path(".agents") / "skills"
LINK = Path(".claude") / "skills"


class ModulesError(Exception):
    pass


def profile_modules(root: Path) -> Optional[list]:
    """The field `modules` of the profile, or None if the profile or the field is missing."""
    path = root / CONFIG / "PROFILE.md"
    if not path.is_file():
        return None
    try:
        fm, _ = frontmatter.parse(path.read_text(encoding="utf-8"))
    except frontmatter.FrontMatterError as exc:
        raise ModulesError(f"{CONFIG / 'PROFILE.md'}: {exc}") from exc
    if not fm or "modules" not in fm or fm["modules"] is None:
        return None
    return fm["modules"]


def invalid(value) -> Optional[str]:
    """Why a value of `modules` is not permitted, or None (STANDARD 2.3)."""
    if not isinstance(value, list):
        return "field 'modules' must be a list of spokes"
    unknown = [str(v) for v in value if v not in SPOKES]
    if unknown:
        return (f"field 'modules' names {', '.join(repr(u) for u in unknown)}, "
                f"permitted: {', '.join(SPOKES)}")
    return None


def selected(root: Path) -> Tuple[List[str], bool]:
    """(the spokes in use, whether the profile names them)."""
    value = profile_modules(root)
    if value is None:
        kept = [m for m in SPOKES if m not in DEFAULT and (root / CONFIG / "spokes" / f"{m}.yaml").is_file()]
        return [m for m in SPOKES if m in DEFAULT or m in kept], False
    reason = invalid(value)
    if reason:
        raise ModulesError(f"{CONFIG / 'PROFILE.md'}: {reason}")
    return [m for m in SPOKES if m in value], True


def _replace(src: Path, dst: Path) -> None:
    if dst.is_symlink() or dst.is_file():
        dst.unlink()
    elif dst.is_dir():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))


def setup(root: Path, use: Optional[List[str]] = None) -> List[str]:
    """Set up the spokes in use and remove the others; returns what changed, as lines to print.
    `use` replaces the selection of the profile (for tests and example cases)."""
    if use is None:
        use, named = selected(root)
    else:
        use, named = [m for m in SPOKES if m in use], True
    lines = [f"spokes in use: {', '.join(use) or 'none'}"
             + ("" if named else " (no 'modules' in the profile: the default and the spokes already set up)")]
    skills = root / SKILLS
    skills.mkdir(parents=True, exist_ok=True)
    link = root / LINK
    if not link.is_symlink() and not link.exists():
        link.parent.mkdir(parents=True, exist_ok=True)
        os.symlink("../.agents/skills", link)
        lines.append(f"linked: {LINK.as_posix()}")
    for module, short in SPOKES.items():
        folder = root / CONFIG / module
        stock = folder / "skills"
        prefix = f"spine-{short}-"
        own = sorted(p for p in skills.iterdir()
                     if (p.name == prefix[:-1] or p.name.startswith(prefix)) and (p.is_dir() or p.is_symlink()))
        manifest = root / CONFIG / "spokes" / f"{module}.yaml"
        if module in use:
            if not stock.is_dir():
                lines.append(f"{module}: not in this installation, left as it is")
                continue
            delivered = sorted(p for p in stock.iterdir() if (p / "SKILL.md").is_file())
            names = {p.name for p in delivered}
            for path in own:
                if path.name not in names:  # a skill the spoke no longer delivers
                    _remove(path)
                    lines.append(f"removed: {(SKILLS / path.name).as_posix()} (no longer delivered)")
            for src in delivered:
                _replace(src, skills / src.name)
            lines.append(f"set up: {module} ({', '.join(sorted(names))})")
            if (folder / "spoke.yaml").is_file():
                manifest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(folder / "spoke.yaml", manifest)
            extra = folder / "root"
            if extra.is_dir():
                for src in sorted(p for p in extra.rglob("*") if p.is_file()):
                    dst = root / src.relative_to(extra)
                    if not dst.exists():
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy(src, dst)
                        lines.append(f"added: {dst.relative_to(root).as_posix()}")
        else:
            for path in own:
                _remove(path)
                lines.append(f"removed: {(SKILLS / path.name).as_posix()} ({module} is not in use)")
            if manifest.is_file():
                manifest.unlink()
                lines.append(f"removed: {(CONFIG / 'spokes' / manifest.name).as_posix()}")
    if agents.refresh(root):  # the list of skills follows the spokes in use (US-0059)
        lines.append(f"updated: {agents.FILE} (skills of docspine)")
    return lines


def _remove(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    else:
        shutil.rmtree(path)
