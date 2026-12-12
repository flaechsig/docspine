"""The skills of spine and the journal in the project's AGENTS.md (US-0059, US-0057).

The section of spine in `AGENTS.md` carries a generated region `skills`: which task is done
with which skill, only for the skills set up in `.agents/skills/` (the hub's and those of the
spokes in use), and when to note something in the journal. An agent reads `AGENTS.md` without
loading any skill, so this is where it learns which skill to load. The skills that write the
section (spine-init, spine-adopt, spine-update) place the empty region; render and modules fill
it and leave the rest of the file as it is.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, Optional

from . import frontmatter

FILE = "AGENTS.md"
SKILLS = Path(".agents") / "skills"
REGION = re.compile(r"<!-- generated:skills -->\n.*?<!-- /generated -->", re.S)

# skill -> task, in the order of the list: the hub, then the spokes (modules.SPOKES)
TASKS: Dict[str, Dict[str, str]] = {
    "spine-init": {"de": "Doku eines neuen Projekts anlegen",
                   "en": "Start the documentation of a new project"},
    "spine-adopt": {"de": "Ein bestehendes Projekt mit Code oder Doku unter spine bringen",
                    "en": "Bring an existing project with code or documentation under spine"},
    "spine-update": {"de": "Ein Update von spine abschließen, nachdem die Installation erneut lief",
                     "en": "Finish an update of spine after the installation ran again"},
    "spine-spec-require": {"de": "Story, Akzeptanzkriterien oder Requirements anlegen, ändern oder zum Bau freigeben",
                           "en": "Add, change or release a story, acceptance criteria or requirements"},
    "spine-spec-decide": {"de": "Eine Architekturentscheidung (ADR) festhalten, korrigieren oder ablösen",
                          "en": "Record, correct or supersede an architecture decision (ADR)"},
    "spine-spec-impact": {"de": "Prüfen, was eine Anforderung oder Änderung für die Architektur bedeutet",
                          "en": "Check what a requirement or change means for the architecture"},
    "spine-spec-explore": {"de": "Eine Idee ausprobieren und messen, ohne etwas zuzusagen (Experiment)",
                           "en": "Try and measure an idea without committing to it (experiment)"},
    "spine-build-code": {"de": "Eine freigegebene Story bauen oder ihre Kriterien mit Tests belegen",
                         "en": "Build a released story or prove its criteria with tests"},
    "spine-build-connect": {"de": "Build und Tests an spine anbinden",
                            "en": "Connect the build and the tests to spine"},
    "spine-build-prove": {"de": "Fehler des Checks klären; prüfen, ob die Tests die Kriterien wirklich belegen",
                          "en": "Resolve errors of the check; audit whether the tests really prove the criteria"},
    "spine-sec-run": {"de": "Einen Security-Test der eigenen Anwendung ganz durchlaufen",
                      "en": "Run a security test of your own application end to end"},
    "spine-sec-enum": {"de": "Die Angriffsfläche erfassen", "en": "Record the attack surface"},
    "spine-sec-scan": {"de": "Die Scanner gegen die eigene Anwendung laufen lassen",
                       "en": "Run the scanners against your own application"},
    "spine-sec-verify": {"de": "Einen Befund-Kandidaten bestätigen oder verwerfen",
                         "en": "Confirm or dismiss a finding candidate"},
    "spine-sec-triage": {"de": "Neue Ergebnisse der Scanner sichten", "en": "Triage new scanner results"},
    "spine-sec-report": {"de": "Den Security-Bericht erstellen", "en": "Write the security report"},
    "spine-accept-derive": {"de": "Abnahmetests aus den Akzeptanzkriterien ableiten",
                            "en": "Derive acceptance tests from the acceptance criteria"},
    "spine-accept-guide": {"de": "Einen Abnahmetest durch Personen begleiten",
                           "en": "Guide a user acceptance test"},
    "spine-accept-triage": {"de": "Rote Ergebnisse eines Abnahmelaufs einordnen",
                            "en": "Classify the red results of an acceptance run"},
    "spine-accept-transfer": {"de": "Befunde aus Abnahmeläufen in die Doku übernehmen",
                              "en": "Transfer findings of acceptance runs into the documentation"},
    "spine-discover": {"de": "Ein bestehendes System beschreiben, über mehrere Sessions",
                       "en": "Describe an existing system, over many sessions"},
}

TEXT = {
    "de": {
        "intro": "Für diese Aufgaben gibt es einen Skill von spine. Lade ihn, bevor du dafür Doku, "
                 "Tests oder Code änderst, auch wenn die Person ihn nicht nennt.",
        "task": "Aufgabe",
        "branch": "**Branch.** Ändere auf dem Hauptzweig nichts. Lege vor der ersten Änderung an Doku, Tests "
                  "oder Code einen eigenen Branch an, auch ohne Skill.",
        "journal": "**Journal.** Musst du mitten in der Arbeit im Standard (`.spine/STANDARD.md`), in der "
                   "Arbeitsweise oder in einem Skill nachlesen, weil dir eine Regel fehlte, halte es fest:\n"
                   "`python3 .spine/spine.pyz journal read \"<Auslöser>\" \"<was du nachgelesen hast>\" "
                   "\"<was bis dahin anders lief>\"`. Sagt dir die Person, wie du allgemein arbeiten sollst (nicht, "
                   "was du gerade tun sollst), halte die Anweisung sinngemäß fest, ohne Namen, IDs, Pfade oder Zitate aus dem Projekt:\n"
                   "`python3 .spine/spine.pyz journal instruction \"<Anweisung>\"`.",
    },
    "en": {
        "intro": "For these tasks there is a skill of spine. Load it before you change documentation, "
                 "tests or code for them, even if the person does not name it.",
        "task": "Task",
        "branch": "**Branch.** Change nothing on the main branch. Before the first change to documentation, "
                  "tests or code, create a branch of its own, also without a skill.",
        "journal": "**Journal.** If you have to read up in the standard (`.spine/STANDARD.md`), the way of "
                   "working or a skill in the middle of your work because a rule was missing, note it:\n"
                   "`python3 .spine/spine.pyz journal read \"<trigger>\" \"<what you read>\" "
                   "\"<what went differently until then>\"`. If the person tells you how to work in general "
                   "(not what to do right now), note the instruction in your own words, without names, IDs, paths or quotes from the project:\n"
                   "`python3 .spine/spine.pyz journal instruction \"<instruction>\"`.",
    },
}


def content(root: Path, language: str) -> str:
    """The region's content: the tasks of the skills set up, the rule on branches (US-0064), then the
    journal."""
    t = TEXT.get(language, TEXT["en"])
    rows = [f"| {task.get(language, task['en'])} | `{name}` |" for name, task in TASKS.items()
            if (root / SKILLS / name / "SKILL.md").is_file()]
    lines = [t["intro"], ""]
    if rows:
        lines += [f"| {t['task']} | Skill |", "| --- | --- |", *rows, ""]
    lines += [t["branch"], "", t["journal"]]
    return "\n".join(lines)


def updated(root: Path, language: str, old: Optional[str]) -> Optional[str]:
    """The text of AGENTS.md with the region filled, or None if the file has no region."""
    if old is None or not REGION.search(old):
        return None
    block = f"<!-- generated:skills -->\n{content(root, language)}\n<!-- /generated -->"
    return REGION.sub(lambda m: block, old, count=1)


def refresh(root: Path) -> bool:
    """Fill the region after the spokes were set up (modules); True if the file changed."""
    path = root / FILE
    old = path.read_text(encoding="utf-8") if path.is_file() else None
    new = updated(root, _language(root), old)
    if new is None or new == old:
        return False
    path.write_text(new, encoding="utf-8")
    return True


def missing(root: Path) -> Optional[str]:
    """A warning if skills of spine are set up but AGENTS.md has no region `skills` (US-0066):
    then no session learns which skill to load, the rule on branches or the journal."""
    if not any((root / SKILLS).glob("spine-*/SKILL.md")):
        return None
    path = root / FILE
    text = path.read_text(encoding="utf-8") if path.is_file() else None
    if text is not None and REGION.search(text):
        return None
    where = f"{FILE} has no region 'skills'" if text is not None else f"{FILE} does not exist"
    return (f"{where}, so sessions do not learn which skill to load, the rule on branches or the "
            f"journal; run the skill spine-update, it adds a section of spine with the region")


def _language(root: Path) -> str:
    profile = root / ".spine" / "PROFILE.md"
    try:
        fm, _ = frontmatter.parse(profile.read_text(encoding="utf-8"))
    except (OSError, frontmatter.FrontMatterError):
        return "en"
    return str((fm or {}).get("language") or "en")
