---
id: E-MIGRATION
title: Die bestehenden Projekte umstellen
---

# E-MIGRATION — Die bestehenden Projekte umstellen

Das Ursprungsprojekt, blocpress und 3dPacMan nutzen docspine statt ihrer eigenen Kopien.

## Stories

<!-- generated:stories -->
- [US-0012](../stories/US-0012.md) — 3dPacMan migrieren
- [US-0013](../stories/US-0013.md) — Ursprungsprojekt migrieren
- [US-0014](../stories/US-0014.md) — blocpress migrieren
- [US-0038](../stories/US-0038.md) — Update ohne Nacharbeit
- [US-0039](../stories/US-0039.md) — Update mit Speichen
- [US-0103](../stories/US-0103.md) — Stories „Bestand“ durch das Feld epic ersetzen
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0127](../requirements/REQ-0127.md) | WHEN spine-update moves a project to .spine/, it shall replace every call of .docspine/docspine.pyz in the build files and CI configuration of the project with .spine/spine.pyz, in the commit of the move. | umgesetzt |
| [REQ-0128](../requirements/REQ-0128.md) | WHEN spine-update moves a project to .spine/, it shall also replace the name docspine where it names the tool in the text of AGENTS.md and in comments of the build files, and change nothing else there. | umgesetzt |
| [REQ-0129](../requirements/REQ-0129.md) | spine-update shall run the check of the new version before it proposes, and list in its proposal every finding the update itself does not resolve, with a way to resolve it. | umgesetzt |
| [REQ-0130](../requirements/REQ-0130.md) | IF the working tree has changes of the person that are not committed, THEN spine-update shall name them in its proposal, set them aside for the update, and restore them afterwards without committing them. | umgesetzt |
| [REQ-0131](../requirements/REQ-0131.md) | WHEN spine-update moves a spoke that is installed in its new folder, it shall replace every call of .secspine/secspine.py with .spine/security/security.py and of .accspine/accspine.pyz with .spine/acceptance/acceptance.pyz in the build files and CI configuration of the project, in the commit of the move. | umgesetzt |
| [REQ-0132](../requirements/REQ-0132.md) | WHEN spine-update moves a project to .spine/, it shall replace the names docspine, secspine and accspine where they name a tool in comments and step names of the build files and CI configuration with spine, security and acceptance, and change nothing else there. | umgesetzt |
| [REQ-0133](../requirements/REQ-0133.md) | IF the pre-push hook of the project calls .secspine/secspine.py and security is installed, THEN spine-update shall name it in its proposal and, after approval, move the hook with security.py install-hook. | umgesetzt |
| [REQ-0134](../requirements/REQ-0134.md) | WHEN spine-update moves the spokes, it shall leave the findings under security-review/ unchanged and change the acceptance tests under acceptance/ only where a test needs the ID of a criterion that the migration numbered. | umgesetzt |
<!-- /generated -->
