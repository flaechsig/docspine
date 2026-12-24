---
id: E-KARTE
title: Karte
---

# E-KARTE — Karte

Den Stand von discovery festhalten und zeigen, über alle Epics und Sitzungen hinweg: was beschrieben, bestätigt und angebohrt ist, welcher Code zu keinem Epic gehört, welche Fragen offen sind und welche Gruppen beteiligt waren.

**Warum.** Ohne Karte beginnt jede Sitzung von vorn, und niemand sieht, was erreicht ist und was fehlt.

## Stories

<!-- generated:stories -->
- [US-0022](../stories/US-0022.md) — Karte anlegen
- [US-0023](../stories/US-0023.md) — Code den Epics zuordnen
- [US-0024](../stories/US-0024.md) — Fortschritt sehen
- [US-0025](../stories/US-0025.md) — Offene Fragen sammeln
- [US-0026](../stories/US-0026.md) — Dort weitermachen, wo aufgehört wurde
- [US-0037](../stories/US-0037.md) — Unlesbare Datei nennen statt abbrechen
- [US-0039](../stories/US-0039.md) — Stand der Beschreibung in den Übersichten
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0001](../requirements/REQ-0001.md) | WHEN no map exists, spine-discover shall create the folder discovery/ next to docs/ with the file discovery/map.md, whose front matter holds the occasion, the epics of the described system with their state and the date of creation, and whose body is text for people. | umgesetzt |
| [REQ-0003](../requirements/REQ-0003.md) | WHEN a session changes the map, spine-discover shall record in its front matter the date and a short description of the last step. | umgesetzt |
| [REQ-0004](../requirements/REQ-0004.md) | WHILE the map holds no epics, spine-discover shall propose the first step of the outline not yet recorded as done in the map, in this order: occasion, existing documentation, vision, constraints, context, building blocks, glossary, quality requirements. | umgesetzt |
| [REQ-0007](../requirements/REQ-0007.md) | WHEN a question is collected for specialists, spine-discover shall record it in the front matter of the map under questions, with its text, the group that can answer it, and the outline step it arose from. | umgesetzt |
| [REQ-0013](../requirements/REQ-0013.md) | WHEN the person has confirmed the path patterns of an epic, spine-discover shall write them as the list code of that epic's entry in the map. | umgesetzt |
| [REQ-0014](../requirements/REQ-0014.md) | WHEN the person records code as without epic, spine-discover shall write its path pattern and the reason in the person's words as an entry of the list unassigned in the map. | umgesetzt |
<!-- /generated -->
