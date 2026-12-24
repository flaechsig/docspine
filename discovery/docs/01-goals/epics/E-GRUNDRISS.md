---
id: E-GRUNDRISS
title: Grundriss des Systems
---

# E-GRUNDRISS — Grundriss des Systems

Einmal in der Breite: Vision, Randbedingungen, Kontext, Glossar und Qualitätsanforderungen des beschriebenen Systems. Was der Code hergibt, wird abgeleitet; was nur Menschen wissen, wird in kurzen, vorbereiteten Gesprächen erfragt.

**Warum.** Ohne Grundriss fehlt die Orientierung, in welche Gebiete das System zerfällt und wohin es will; jede weitere Beschreibung verliert sich im Detail.

## Stories

<!-- generated:stories -->
- [US-0001](../stories/US-0001.md) — Anlass festhalten
- [US-0002](../stories/US-0002.md) — Vorhandene Doku sichten
- [US-0003](../stories/US-0003.md) — Vision erheben
- [US-0004](../stories/US-0004.md) — Randbedingungen ableiten
- [US-0005](../stories/US-0005.md) — Kontext ableiten
- [US-0006](../stories/US-0006.md) — Bausteine ableiten
- [US-0007](../stories/US-0007.md) — Glossar beginnen
- [US-0008](../stories/US-0008.md) — Qualitätsanforderungen erheben
- [US-0009](../stories/US-0009.md) — Vorhandene Doku übernehmen lassen
- [US-0030](../stories/US-0030.md) — Discovery ohne Vorarbeit beginnen
- [US-0031](../stories/US-0031.md) — Konfidenz in Randbedingungen und Kontext
- [US-0032](../stories/US-0032.md) — Bewusst ohne Zielwert festhalten
- [US-0033](../stories/US-0033.md) — Zugangsdaten im Klartext als Risiko festhalten
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0002](../requirements/REQ-0002.md) | The front matter of the map shall hold the occasion as one of takeover, modernisation, replacement, knowledge or other, together with a sentence in the words of the person. | umgesetzt |
| [REQ-0005](../requirements/REQ-0005.md) | WHEN the person has confirmed the classification of the existing documentation, spine-discover shall record in the front matter of the map, under documents, each document with its path, topic and currency (current, partly-outdated, outdated, unclear), and under excluded the paths the person excluded from the review. | umgesetzt |
| [REQ-0006](../requirements/REQ-0006.md) | spine-discover shall not write credentials found in the code or configuration of the described system (passwords, tokens, private keys, and connection strings that contain them) into any file it writes or into its messages to the person; where such a value matters, it names only that it exists and where it is configured. | umgesetzt |
| [REQ-0007](../requirements/REQ-0007.md) | WHEN a question is collected for specialists, spine-discover shall record it in the front matter of the map under questions, with its text, the group that can answer it, and the outline step it arose from. | umgesetzt |
<!-- /generated -->
