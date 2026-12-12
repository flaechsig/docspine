---
language: de
model: "1.0"
statement_language: en
sources: []
# other modules of the monorepo, referred to as <name>:<ID> (hub ADR-0046)
neighbours:
  specification: ../specification
  implementation: ../implementation
  acceptance: ../acceptance
  security: ../security
  discovery: ../discovery
---

# Profil

Die Werte dieses Projekts für den Standard (Frontmatter oben) und die begründeten
Abweichungen davon (unten). Diese Datei wird von Hand gepflegt. Menschen und KI-Agenten
lesen sie zusammen mit `STANDARD.md`, um zu wissen, was in diesem Projekt gilt.

Der hub ist die Quelle des Standards und nutzt ihn zugleich für die eigene Doku.

## Abweichungen vom Standard

- **Quelle und Kopie im selben Repo.** Die Quellen liegen unter `standard/en/`.
  `.spine/STANDARD.md` ist eine Kopie, `docs/README.md` eine von Hand erstellte
  Übersetzung. Die CLI wird hier direkt aus `cli/` aufgerufen, nicht als
  `.spine/spine.pyz`.
