---
id: E-FLOTTE
title: Scanner-Flotte dirigieren
---

# E-FLOTTE — Scanner-Flotte dirigieren

secspine baut keine eigenen Scanner, sondern dirigiert fertige über die Ebenen SAST,
Abhängigkeiten, Secrets und laufende Anwendung. Das Werkzeug wählt passend zum erkannten
Stack aus und fährt fehlende Scanner als Container.

## Stories

<!-- generated:stories -->
- [US-0003](../stories/US-0003.md) — Scanner passend zum Stack wählen
- [US-0004](../stories/US-0004.md) — Fehlende Scanner als Container fahren
- [US-0013](../stories/US-0013.md) — Ports permissiv scannen (naabu)
- [US-0021](../stories/US-0021.md) — Nur erfundene Daten in Tests und Historie
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0016](../requirements/REQ-0016.md) | WHEN security.py scanners is called for a folder, it shall select each scanner exactly when its condition in the table of REQ-0016 holds. | umgesetzt |
<!-- /generated -->
