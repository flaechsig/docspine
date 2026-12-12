"""What acceptance contributes to the one delivery of spine (hub ADR-0044, REQ-0049).

    python3 cli/build.py          builds cli/dist/acceptance.pyz

acceptance has no download, branch, tag or version of its own: the hub's cli/build.py delivers
it together with every module, in the version of spine, and calls `module_tree` for its part.
To try a state of the working copy in a project: `python3 ../hub/cli/build.py install <project>`,
then name `acceptance` under `modules` in the project's profile and run `.spine/spine.pyz modules`.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import zipapp
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
FIXED_TIME = 315532800  # 1980-01-01, the earliest time a ZIP file can store


def build(target: Path) -> Path:
    """The checker as one file that runs without installation (REQ-0031)."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        staging = Path(tmp)
        shutil.copytree(HERE / "accspine", staging / "accspine",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        (staging / "__main__.py").write_text(
            "from accspine.__main__ import main\nraise SystemExit(main())\n", encoding="utf-8")
        # fixed timestamps, so that the same sources always give the same file
        for path in staging.rglob("*"):
            os.utime(path, (FIXED_TIME, FIXED_TIME))
        zipapp.create_archive(staging, target, interpreter="/usr/bin/env python3", compressed=True)
    return target


def module_tree(folder: Path) -> None:
    """What acceptance contributes to the one delivery of spine (hub ADR-0044): the checker, the
    template of the acceptance protocol (`templates/`, ADR-0022) and the changelog in `folder` (in a
    project `.spine/acceptance/`), the skills with their integrations in `skills/` and the manifest
    as `spoke.yaml`, which the hub sets up only where the profile names acceptance."""
    build(folder / "acceptance.pyz")
    shutil.copytree(REPO / "templates", folder / "templates")
    shutil.copy(REPO / "CHANGELOG.md", folder / "CHANGELOG.md")
    shutil.copy(REPO / "spoke.yaml", folder / "spoke.yaml")
    for skill in sorted((REPO / "skills").iterdir()):
        if (skill / "SKILL.md").is_file():
            shutil.copytree(skill, folder / "skills" / skill.name)
            shutil.copytree(REPO / "integrations", folder / "skills" / skill.name / "integrations")


if __name__ == "__main__":
    out = build(HERE / "dist" / "acceptance.pyz")
    print(f"built {out.relative_to(REPO)}", file=sys.stderr)
