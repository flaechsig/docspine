"""The acceptance criteria of a story as a table (REQ-0146 to REQ-0148).

    | Criterion | Text | Refined by | Gate | Acceptance |
    |---|---|---|---|---|
    | AC-1 | The template appears in the list. | — | ✅ proven | |

Criterion, text and refined by are written by the person; render fills gate and, where the
project has acceptance, acceptance (ADR-0041). The checker still reads the list form of earlier
versions; migrate turns it into the table.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from typing import Dict, List, Optional

from .text import NOT_FOREIGN, TEXTS

HEADING = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t#]*$")
_SEPARATOR = re.compile(r"^:?-+:?$")
_PIPE = re.compile(r"(?<!\\)\|")
_REQ_REF = re.compile(NOT_FOREIGN + r"\bREQ-\d{4}\b")
# person-written columns: criterion, text, refined by; the rest is written by render
OWN_COLUMNS = 3


def section_names(language: str) -> set:
    """The heading of the section in every language spine knows, so that a heading in another
    language than the profile's is still found."""
    return {texts["acceptance"].lower() for texts in TEXTS.values()}


def is_row(line: str) -> bool:
    return line.lstrip().startswith("|")


def cells(line: str) -> List[str]:
    """The cells of a table row; an escaped pipe stays inside its cell."""
    inner = line.strip()
    inner = inner[1:] if inner.startswith("|") else inner
    inner = inner[:-1] if inner.endswith("|") and not inner.endswith("\\|") else inner
    return [c.strip() for c in _PIPE.split(inner)]


def is_separator(line: str) -> bool:
    parts = cells(line)
    return bool(parts) and all(_SEPARATOR.match(p) for p in parts if p) and any(parts)


def escape(text: str) -> str:
    return text.replace("|", "\\|")


def unescape(text: str) -> str:
    return text.replace("\\|", "|")


def row(values: List[str]) -> str:
    return "| " + " | ".join(values) + " |"


def header(language: str, with_acceptance: bool) -> List[str]:
    t = TEXTS.get(language, TEXTS["en"])
    names = [t["criterion"], t["text_column"], t["refined_by"], t["gate"]]
    if with_acceptance:
        names.append(t["acceptance_level"])
    return [row(names), row(["---"] * len(names))]


def item(values: List[str]) -> str:
    """A table row as the item of the list form: "AC-n: text (REQ-…)", so that both forms are
    read alike."""
    values = values + [""] * (OWN_COLUMNS - len(values))
    ident, text, refined = values[0], unescape(values[1]), values[2]
    refs = list(dict.fromkeys(_REQ_REF.findall(refined)))
    tail = f" ({', '.join(refs)})" if refs else ""
    return f"{ident}: {text}{tail}" if ident else f"{text}{tail}"


def section_rows(lines: List[str], language: str) -> List[int]:
    """Indexes of the lines of the first table in the acceptance criteria section (header and
    separator included), or [] if the section has no table."""
    names = section_names(language)
    inside, found = False, []
    for i, line in enumerate(lines):
        heading = HEADING.match(line)
        if heading:
            if inside and len(heading.group(1)) <= 2:
                break
            inside = inside or (len(heading.group(1)) == 2 and heading.group(2).strip().lower() in names)
            continue
        if not inside:
            continue
        if is_row(line):
            found.append(i)
        elif found:
            break
    return found


# the sentence render writes under the table when a criterion is proven too low (US-0060 AC-4)
NOTE = re.compile(r"^_⚠️ .+_$")


def _without_note(lines: List[str], last: int) -> List[str]:
    """The lines with the note under the table (a blank line, then the note) removed."""
    if last + 2 < len(lines) and lines[last + 1] == "" and NOTE.match(lines[last + 2]):
        return lines[:last + 1] + lines[last + 3:]
    return lines


def fill(text: str, language: str, status: Dict[str, Dict[str, str]], with_acceptance: bool,
         labels: Dict[str, str], note: Optional[str] = None) -> str:
    """The story text with the table's gate and acceptance cells written; other cells unchanged.
    `note`: the sentence under the table, or None for none."""
    lines = text.split("\n")
    indexes = section_rows(lines, language)
    if len(indexes) < 2:
        return text
    lines = _without_note(lines, indexes[-1])
    head = header(language, with_acceptance)
    lines[indexes[0]], lines[indexes[1]] = head
    for i in indexes[2:]:
        values = cells(lines[i])
        own = (values + [""] * OWN_COLUMNS)[:OWN_COLUMNS]
        state = status.get(own[0])
        if state is None:
            generated = [""] * (2 if with_acceptance else 1)
        elif state.get("superseded_by"):   # needs no proof (US-0101)
            generated = [labels["crit.superseded"].format(by=state["superseded_by"])] * (2 if with_acceptance else 1)
        elif unescape(own[1]).startswith("UNKNOWN"):
            generated = [labels["open_question"]] * (2 if with_acceptance else 1)
        else:
            generated = [labels[f"crit.{state['gate']}"]]
            if with_acceptance:
                # render may give the whole cell: outcome, execution and protocol (US-0051, US-0044)
                generated.append(state.get("acceptance_cell") or labels[f"crit.{state['acceptance']}"])
        lines[i] = row(own + generated)
    if note:
        lines[indexes[-1] + 1:indexes[-1] + 1] = ["", f"_{note}_"]
    return "\n".join(lines)


def current_cells(text: str, language: str) -> Dict[str, List[str]]:
    """AC-n -> the cells render wrote last: [gate] or [gate, acceptance], as they stand (US-0084)."""
    lines = text.split("\n")
    out: Dict[str, List[str]] = {}
    for i in section_rows(lines, language)[2:]:
        values = cells(lines[i])
        if values and values[0]:
            out[values[0]] = values[OWN_COLUMNS:]
    return out


def compared(text: str, language: str) -> str:
    """The text with the cells render writes removed, for the comparison of check (REQ-0147)."""
    lines = text.split("\n")
    indexes = section_rows(lines, language)
    for i in indexes:
        lines[i] = row(cells(lines[i])[:OWN_COLUMNS])
    if indexes:
        lines = _without_note(lines, indexes[-1])
    return "\n".join(lines)


def table_from_list(items: List[tuple], language: str, with_acceptance: bool) -> List[str]:
    """The table for a list of (AC-n, text with references) items (REQ-0148)."""
    out = header(language, with_acceptance)
    empty = [""] * (2 if with_acceptance else 1)
    for ident, text in items:
        text, refs = split_refs(text)
        out.append(row([ident or "", escape(text), ", ".join(refs) or "—"] + empty))
    return out


_TRAILING = re.compile(r"\s*\(\s*`?(REQ-\d{4})`?((?:\s*,\s*`?REQ-\d{4}`?)*)\s*\)(\.?)\s*$")


def split_refs(text: str) -> tuple:
    """(text without the trailing "(REQ-…)", the requirements the criterion names). An open
    question keeps its text: requirement IDs in a question are no refinement."""
    if text.startswith("UNKNOWN"):
        return text, []
    m = _TRAILING.search(text)
    if m:
        refs = _REQ_REF.findall(m.group(0))
        text = text[:m.start()] + m.group(3)
    else:
        refs = []
    refs += [r for r in _REQ_REF.findall(text) if r not in refs]
    return text.strip(), refs


_SPACE = re.compile(r"\s+")


def fingerprint(text: str) -> str:
    """The fingerprint of the text of an acceptance criterion (US-0045, STANDARD 3.3): the first 16
    hex digits of SHA-256 over the text as UTF-8, after normalising it.

    The text is the criterion as the checker reads it, without its ID, without the requirements
    that refine it (column Refined by, or the trailing "(REQ-…)" of the list form) and without the
    cells render writes; `\\|` is read as `|`. Normalised: Unicode NFC, every run of whitespace one
    space, no space at either end. So only a change of the words changes the fingerprint."""
    text = _SPACE.sub(" ", unicodedata.normalize("NFC", unescape(split_refs(text)[0]))).strip()
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def labels_for(language: str) -> Dict[str, str]:
    return TEXTS.get(language, TEXTS["en"])


def find_section_list(lines: List[str], language: str) -> Optional[tuple]:
    """(start, end) of the list in the acceptance criteria section, or None if it has no list."""
    names = section_names(language)
    inside, start, end = False, None, None
    for i, line in enumerate(lines):
        heading = HEADING.match(line)
        if heading:
            if inside and len(heading.group(1)) <= 2:
                break
            inside = inside or (len(heading.group(1)) == 2 and heading.group(2).strip().lower() in names)
            continue
        if not inside:
            continue
        if re.match(r"^(?:[-*+]|\d+\.)[ \t]+", line) or (start is not None and line[:1].isspace() and line.strip()):
            start = i if start is None else start
            end = i
        elif start is not None and line.strip():
            break
    return (start, end) if start is not None else None
