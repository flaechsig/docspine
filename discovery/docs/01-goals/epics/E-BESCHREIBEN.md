---
id: E-BESCHREIBEN
title: Epics und Stories beschreiben
---

# E-BESCHREIBEN — Epics und Stories beschreiben

Epic für Epic die Stories des heutigen Systems beschreiben, zunächst nur Titel und Absicht, als beobachtet gekennzeichnet. Die Gruppe, die das Fachwissen des Epics hat, bestätigt die Beschreibung und schätzt ein, ob sich das Epic und seine Stories bewährt haben oder hinterfragt werden sollten.

**Warum.** Epics und Stories sagen, was das System leisten will. Erst mit ihnen lässt sich entscheiden, wo es sich lohnt, tiefer zu gehen.

## Stories

<!-- generated:stories -->
- [US-0010](../stories/US-0010.md) — Epics vorschlagen lassen
- [US-0011](../stories/US-0011.md) — Epic mit seiner Gruppe bestätigen
- [US-0012](../stories/US-0012.md) — Stories eines Epics beschreiben
- [US-0013](../stories/US-0013.md) — Stories bestätigen
- [US-0014](../stories/US-0014.md) — Einschätzen: bewährt oder hinterfragt
- [US-0034](../stories/US-0034.md) — Technische Schuld festhalten
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0008](../requirements/REQ-0008.md) | spine-discover shall record each epic in the front matter of the map under epics with its ID, the group that holds its knowledge, and its state, one of proposed, confirmed, described, assessed, drilled. | umgesetzt |
| [REQ-0009](../requirements/REQ-0009.md) | WHEN spine-discover writes a story, it shall set the field discovery to observed and list in derived_from the places in the code it was derived from, and shall set discovery to confirmed only after the group of the epic has confirmed the story. | umgesetzt |
| [REQ-0010](../requirements/REQ-0010.md) | WHEN the person assesses an epic or a story, spine-discover shall set the field assessment to proven or questioned and write the reason in its body. | umgesetzt |
<!-- /generated -->
