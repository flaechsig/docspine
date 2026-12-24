---
id: E-BACKBONE
title: Befund-Kette und Prüfwerkzeug
---

# E-BACKBONE — Befund-Kette und Prüfwerkzeug

Das Rückgrat: ein Befund je Datei mit fester, unveränderlicher ID und einem festen
Lebenszyklus vom Verdacht bis zum nachgeprüften Fund. Ein Prüfwerkzeug hält die Kette
zusammen — es prüft Vollständigkeit und erzeugt den Bericht.

## Stories

<!-- generated:stories -->
- [US-0001](../stories/US-0001.md) — Befund mit fester ID und Lebenszyklus
- [US-0002](../stories/US-0002.md) — Prüfwerkzeug prüft und erzeugt den Bericht
- [US-0019](../stories/US-0019.md) — security spricht Englisch, schreibt in der Projektsprache
- [US-0020](../stories/US-0020.md) — Kommandozeile, die nichts Unerwartetes tut
- [US-0022](../stories/US-0022.md) — Befundnummern über alle Arbeitskopien
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0008](../requirements/REQ-0008.md) | The code of security shall be written in English: identifiers, comments, docstrings and the messages security.py and tools/build.py print. | umgesetzt |
| [REQ-0009](../requirements/REQ-0009.md) | The sources of what security delivers, its skills, STANDARD.md and the finding template, shall be written in English, and the skills shall tell the agent to write findings, risks and stories in the project language. | umgesetzt |
| [REQ-0010](../requirements/REQ-0010.md) | The fixed texts security writes into a project or requires there, the headings a finding must have, the template of new and the texts of the report, shall be in the language the profile names WHERE it is German or English, and in English otherwise. | umgesetzt |
| [REQ-0011](../requirements/REQ-0011.md) | WHEN security.py pre-push is called without the arguments Git passes to a pre-push hook, it shall check HEAD without reading the standard input. | umgesetzt |
| [REQ-0012](../requirements/REQ-0012.md) | IF security.py is called with -h, --help, an unknown command or arguments its command does not take, THEN it shall print the usage, change nothing and exit with a status other than 0, except for -h and --help, which exit with 0. | umgesetzt |
<!-- /generated -->
