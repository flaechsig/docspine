---
id: E-EINRICHTEN
title: accspine im Projekt einrichten
---

# E-EINRICHTEN — accspine im Projekt einrichten

Prüfwerkzeug, Skills, Integrationen und Lauf-Skript kommen ins Projekt, ohne dass etwas installiert werden muss.

**Warum.** Ohne sie im Projekt prüft der Skill seine Ausgabe nur von Hand, und ein Lauf gegen eine Umgebung braucht erst Handarbeit.

## Stories

## Stories

<!-- generated:stories -->
- [US-0009](../stories/US-0009.md) — acceptance ins Projekt holen
- [US-0010](../stories/US-0010.md) — Am hub angeschlossen
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0031](../requirements/REQ-0031.md) | The checker `.accspine/accspine.pyz` shall run with Python 3.9 or later and its standard library, without installation. | umgesetzt |
| [REQ-0033](../requirements/REQ-0033.md) | WHEN the derivation skill derives test cases in a project whose acceptance folder lacks the run script of the integration, it shall create the run script from the integration's template. | umgesetzt |
| [REQ-0034](../requirements/REQ-0034.md) | WHEN the derivation skill has derived test cases, it shall run the checker's coverage check of the project and report its findings. | umgesetzt |
| [REQ-0044](../requirements/REQ-0044.md) | accspine shall read the acceptance criteria of the stories through the docspine checker of the project and shall not parse the story files itself. | umgesetzt |
| [REQ-0046](../requirements/REQ-0046.md) | WHEN acceptance is installed, it shall write its files to .spine/acceptance/, name its skills spine-accept-*, deliver its manifest as .spine/spokes/acceptance.yaml with the name acceptance, and find the checker at .spine/spine.pyz. | umgesetzt |
| [REQ-0050](../requirements/REQ-0050.md) | WHEN acceptance is set up in a project, its manifest .spine/spokes/acceptance.yaml shall name the model versions it works with and its write scope. | umgesetzt |
| [REQ-0051](../requirements/REQ-0051.md) | The delivery of spine shall contain the checker of acceptance as .spine/acceptance/acceptance.pyz and its skills, each with the integrations inside its folder, so that setting up acceptance makes them available in the project. | umgesetzt |
| [REQ-0052](../requirements/REQ-0052.md) | Setting up acceptance shall write no file outside .spine/acceptance/, .spine/spokes/acceptance.yaml and .agents/skills/spine-accept-*/. | umgesetzt |
| [REQ-0053](../requirements/REQ-0053.md) | acceptance shall take the address of its download from the one constant of spine, and nothing acceptance delivers shall name the repository of accspine as a source. | umgesetzt |
<!-- /generated -->
