"""acceptance (spine) — checker for acceptance tests derived from acceptance criteria (ADR-0021).

acceptance has no download, branch or version of its own: it is delivered with spine, in the
version of spine (hub ADR-0044, REQ-0049). Its address is the one constant of spine
(`docspine.version` in the checker of the hub).
"""

from pathlib import Path


def spine_version() -> str:
    """The version of spine this checker came with: the first line of `.spine/STANDARD.md` next
    to `.spine/acceptance/acceptance.pyz`; without one, the working copy."""
    standard = Path(__file__).resolve().parents[2] / "STANDARD.md"
    try:
        first = standard.read_text(encoding="utf-8").split("\n", 1)[0]
    except OSError:
        return "working copy"
    parts = first.split()
    return parts[2] if len(parts) > 2 and parts[1] == "spine" else "working copy"
