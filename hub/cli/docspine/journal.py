"""Command `journal`: where spine did not suffice, noted while working (US-0057).

A session adds an entry when it had to read up in the standard, the way of working or a skill
because a rule was missing, or when the person told it how to work. The entries collect in
`.spine/journal/journal.md` across sessions; the folder carries its own `.gitignore`, so the
journal is never versioned, and an installation does not deliver the folder, so an update of
spine leaves it as it is. The protocol for the improvement of spine is written from it (US-0049).

    journal read "<trigger>" "<what was read>" "<what went differently until then>"
    journal instruction "<the instruction in other words, without contents of the project>"
    journal                      lists the entries
"""

from __future__ import annotations

import datetime
import re
from pathlib import Path
from typing import List

from . import __version__

FOLDER = Path(".spine") / "journal"
FILE = FOLDER / "journal.md"
KINDS = {"read": ["trigger", "read", "before"], "instruction": ["instruction"]}
_ENTRY = re.compile(r"^## ", re.M)


class JournalError(Exception):
    pass


def add(root: Path, kind: str, values: List[str], today: datetime.date = None) -> Path:
    """Append an entry of the kind with its values; returns the journal file."""
    fields = KINDS.get(kind)
    if fields is None:
        raise JournalError(f"journal: kind '{kind}' unknown, permitted: {', '.join(KINDS)}")
    if len(values) != len(fields) or not all(v.strip() for v in values):
        raise JournalError(f"journal {kind} needs {len(fields)} non-empty text(s): "
                           + " ".join(f'"<{f}>"' for f in fields))
    folder = root / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    ignore = folder / ".gitignore"
    if not ignore.exists():
        ignore.write_text("*\n", encoding="utf-8")
    path = root / FILE
    text = path.read_text(encoding="utf-8") if path.exists() else "# Journal\n"
    day = (today or datetime.date.today()).isoformat()
    lines = [f"## {day} {kind} · spine {__version__}", ""]
    lines += [f"- {field}: {' '.join(value.split())}" for field, value in zip(fields, values)]
    path.write_text(text.rstrip("\n") + "\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
    return path


def entries(root: Path) -> List[str]:
    """The entries of the journal, each as its text from its heading on."""
    path = root / FILE
    if not path.exists():
        return []
    parts = _ENTRY.split(path.read_text(encoding="utf-8"))[1:]
    return ["## " + p.strip() for p in parts]
