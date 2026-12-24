---
id: E-BERICHT
title: Bericht und Risiko
---

# E-BERICHT — Bericht und Risiko

Aus den Befunden entsteht der Bericht — erzeugt, nicht von Hand geschrieben — mit einer
Risiko-Einordnung je Fund und einer ehrlichen Angabe, was nicht getestet wurde.

## Stories

<!-- generated:stories -->
- [US-0008](../stories/US-0008.md) — Bericht mit Risiko-Einordnung erzeugen
- [US-0009](../stories/US-0009.md) — Bericht exportieren und teilen
- [US-0016](../stories/US-0016.md) — Übertragen der Funde nach Kapitel 11 nachweisen
- [US-0017](../stories/US-0017.md) — Am hub angemeldet schreiben
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0001](../requirements/REQ-0001.md) | WHEN secspine-report transfers a confirmed finding into a project documented with docspine 0.21 or newer, it shall create a risk file SEC-NNNN with the next free number, status open and the severity of the finding, and leave the existing risks unchanged. | umgesetzt |
| [REQ-0002](../requirements/REQ-0002.md) | WHEN a confirmed finding is covered by an existing R- risk, secspine-report shall create a new SEC- risk that supersedes it and set the R- risk to superseded. | umgesetzt |
| [REQ-0004](../requirements/REQ-0004.md) | WHEN secspine-report writes risks into a project documented with docspine, it shall commit these changes itself with the trailer "Spoke: secspine", and leave stories for the fix to a commit of their own without that trailer. | umgesetzt |
| [REQ-0005](../requirements/REQ-0005.md) | WHEN security is installed, it shall write its files to .spine/security/, name its skills spine-sec-*, and deliver its manifest as .spine/spokes/security.yaml with the name security. | umgesetzt |
| [REQ-0014](../requirements/REQ-0014.md) | WHEN security is set up in a project, its manifest .spine/spokes/security.yaml shall register the prefix SEC, the field publish, the value info for severity and its write scope. | umgesetzt |
| [REQ-0015](../requirements/REQ-0015.md) | security shall take the address of its download from the one constant of spine, and nothing security delivers shall name the repository of secspine as a source. | umgesetzt |
<!-- /generated -->
