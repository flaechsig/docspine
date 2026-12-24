"""The EARS patterns of a requirement's statement, per statement language (hub US-0105).

`statement_language` in the profile, else the project's `language`, names the language. Only
languages with patterns here are checked; a statement in another language is not checked.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional

# pattern -> form, in the order of STANDARD 3.4
FORMS: Dict[str, List[tuple]] = {
    "en": [
        ("ubiquitous", "The <system> shall <response>.", r"^(?!(WHEN|WHILE|WHERE|IF) )\S.* shall \S"),
        ("event-driven", "WHEN <trigger>, the <system> shall <response>.", r"^WHEN \S.*, \S.* shall \S"),
        ("state-driven", "WHILE <state>, the <system> shall <response>.", r"^WHILE \S.*, \S.* shall \S"),
        ("unwanted behaviour", "IF <condition>, THEN the <system> shall <response>.", r"^IF \S.*, THEN \S.* shall \S"),
        ("optional feature", "WHERE <feature>, the <system> shall <response>.", r"^WHERE \S.*, \S.* shall \S"),
    ],
    "de": [
        ("ubiquitous", "<System> soll <Reaktion>.", r"^(?!(Sobald|Solange|Falls|Sofern|Wenn) )\S.* soll \S"),
        ("event-driven", "Sobald <Auslöser>, soll <System> <Reaktion>.", r"^Sobald \S.*, soll \S"),
        ("state-driven", "Solange <Zustand>, soll <System> <Reaktion>.", r"^Solange \S.*, soll \S"),
        ("unwanted behaviour", "Falls <Bedingung>, dann soll <System> <Reaktion>.", r"^Falls \S.*, dann soll \S"),
        ("optional feature", "Sofern <Merkmal>, soll <System> <Reaktion>.", r"^Sofern \S.*, soll \S"),
    ],
}
_COMPILED = {lang: [re.compile(rx, re.S) for _, _, rx in forms] for lang, forms in FORMS.items()}


def language(profile: dict) -> str:
    """The statement language: `statement_language`, else `language`, else en (US-0105 AC-4)."""
    return str(profile.get("statement_language") or profile.get("language") or "en")


def follows(statement: str, lang: str) -> Optional[bool]:
    """True if the statement follows a pattern of the language, False if not, None if spine has
    no patterns for it."""
    patterns = _COMPILED.get(lang)
    if patterns is None:
        return None
    text = " ".join(str(statement).split())
    return any(p.search(text) for p in patterns)
