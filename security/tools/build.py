"""What security contributes to the one delivery of spine (hub ADR-0044, REQ-0013).

security has no download, branch, tag or version of its own: the hub's cli/build.py delivers it
together with every module, in the version of spine, and calls `module_tree` for its part.
To try a state of the working copy in a project: `python3 ../hub/cli/build.py install <project>`,
then name `security` under `modules` in the project's profile and run `.spine/spine.pyz modules`.
"""
from __future__ import annotations

import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
PAYLOAD = ("STANDARD.md", "finding-template.md", "security.py")


def module_tree(folder: Path) -> None:
    """What security contributes to the one delivery of spine (hub ADR-0044): its files in
    `folder` (in a project `.spine/security/`), the skills in `skills/` and the manifest as
    `spoke.yaml`, which the hub sets up only where the profile names security; `root/` holds the
    `.gitignore` of `logs/` and `certs/` that the hub adds to the project once security is in use."""
    folder.mkdir(parents=True)
    for name in PAYLOAD:
        shutil.copy(REPO / "tool" / name, folder / name)
    shutil.copy(REPO / "LICENSE", folder / "LICENSE")
    shutil.copy(REPO / "tool/CHANGELOG.md", folder / "CHANGELOG.md")
    for skill in sorted((REPO / "skills").iterdir()):
        if skill.name.startswith("spine-sec-") and (skill / "SKILL.md").is_file():
            shutil.copytree(skill, folder / "skills" / skill.name)
    shutil.copy(REPO / "tool/spoke.yaml", folder / "spoke.yaml")
    for d in ("logs", "certs"):
        (folder / "root" / d).mkdir(parents=True)
        (folder / "root" / d / ".gitignore").write_text("*\n!.gitignore\n", encoding="utf-8")
