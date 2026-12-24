"""The integration a project uses (ADR-0006): its front matter, found in the project first.

An integration is a Markdown file with front matter. The project's own ones lie in
`acceptance/integrations/` (US-0015); the delivered ones next to the skill
`spine-accept-derive`. The one that applies is the first whose `detect` matches a file of the
project, the project's own first. Fields read here:

- `test_name`: a regular expression for the line that names a test case in files that are not
  `.robot` (US-0016); its first two groups may be the story and the criterion.
- `technique`: regular expressions for technique that belongs into the adapter (US-0016).
- `reports`: the folder an acceptance run writes its reports to (US-0018).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

PROJECT = "acceptance/integrations"
SKILL = "spine-accept-derive"
DELIVERED = (f".spine/acceptance/skills/{SKILL}/integrations", f".agents/skills/{SKILL}/integrations",
             f".claude/skills/{SKILL}/integrations")
# acceptance/README.md names the integration it applies: "… integration robot-browser" (section 7)
_NAMED = re.compile(r"\bintegration\W{0,3}([a-z0-9][a-z0-9-]*[a-z0-9])", re.I)


@dataclass
class Integration:
    name: str
    path: Path
    fields: Dict[str, object] = field(default_factory=dict)

    def patterns(self, key: str) -> List[re.Pattern]:
        value = self.fields.get(key)
        values = value if isinstance(value, list) else ([value] if value else [])
        return [re.compile(str(v)) for v in values]

    @property
    def reports(self) -> Optional[str]:
        value = self.fields.get("reports")
        return str(value).strip("/") if value else None


def _value(text: str):
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
        return text[1:-1]
    if text.startswith("[") and text.endswith("]"):
        return [_value(v) for v in text[1:-1].split(",") if v.strip()]
    return text


def front_matter(text: str) -> Dict[str, object]:
    """The keys of a simple front matter: `key: value`, `key: [a, b]` and block lists `- value`."""
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    out: Dict[str, object] = {}
    key = None
    for line in text[4:end if end >= 0 else len(text)].splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):[ \t]*(.*)$", line)
        if m:
            key = m.group(1)
            out[key] = _value(m.group(2)) if m.group(2).strip() else []
        elif key and re.match(r"^[ \t]+- ", line):
            if not isinstance(out[key], list):
                out[key] = []
            out[key].append(_value(line.split("- ", 1)[1]))
    return out


def candidates(root: Path) -> List[Path]:
    """The integration files, the project's own first (US-0015)."""
    out: List[Path] = []
    for folder in (PROJECT, *DELIVERED):
        base = root / folder
        if base.is_dir():
            out += sorted(p for p in base.glob("*.md") if p.name != "README.md")
    return out


def find(root: Path, name: str) -> Optional[Path]:
    """The integration called `name`: the project's own, else a delivered one."""
    for path in candidates(root):
        if path.stem == name:
            return path
    return None


def named(root: Path) -> Optional[str]:
    """The name of the integration that acceptance/README.md names, if any."""
    try:
        text = (root / "acceptance" / "README.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    m = _NAMED.search(text)
    return m.group(1).lower() if m else None


def places(root: Path, name: str) -> List[str]:
    """Where an integration of this name is looked for, in order (US-0015 AC-2)."""
    return [f"{PROJECT}/{name}.md", *(f"{d}/{name}.md" for d in DELIVERED if (root / d).is_dir())] \
        or [f"{PROJECT}/{name}.md"]


def _load(path: Path) -> Optional[Integration]:
    try:
        fields = front_matter(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return None
    return Integration(str(fields.get("name") or path.stem), path, fields)


def active(root: Path) -> Optional[Integration]:
    """The integration of the project: the one acceptance/README.md names, the project's own before a
    delivered one (US-0015); without a name, the first whose `detect` matches a file of the project."""
    name = named(root)
    if name:
        path = find(root, name)
        return _load(path) if path else None
    for path in candidates(root):
        try:
            fields = front_matter(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
        detect = fields.get("detect")
        globs = detect if isinstance(detect, list) else [detect] if detect else []
        if any(next(iter(root.glob(str(g))), None) is not None for g in globs):
            return Integration(str(fields.get("name") or path.stem), path, fields)
    return None
