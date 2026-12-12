"""What discovery contributes to the one delivery of spine (hub ADR-0044).

../hub/cli/build.py calls `module_tree` for the delivery (hub ADR-0047); the example cases
(evals/run_evals.py) lay discovery out with it as well: the tool in `.spine/discovery/`, the
skills in `skills/`, the manifest as `spoke.yaml`.
"""
from __future__ import annotations

import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
PAYLOAD = ("discovery.py",)


def module_tree(folder: Path) -> None:
    """The files of discovery in `folder` (in a project `.spine/discovery/`), its skills in
    `skills/` and the manifest as `spoke.yaml`."""
    folder.mkdir(parents=True)
    for name in PAYLOAD:
        shutil.copy(REPO / "tool" / name, folder / name)
    for skill in sorted((REPO / "skills").iterdir()):
        if skill.name.startswith("spine-") and (skill / "SKILL.md").is_file():
            shutil.copytree(skill, folder / "skills" / skill.name)
    shutil.copy(REPO / "spoke.yaml", folder / "spoke.yaml")
