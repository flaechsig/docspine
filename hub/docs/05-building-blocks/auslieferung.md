---
title: Auslieferung
path: [cli/build.py]
---

# Auslieferung

**Verantwortung.** Baut das Prüfwerkzeug als eine Datei `spine.pyz` und stellt
zusammen, was ein Projekt mit der einen Auslieferung bekommt: den hub und alle Speichen
(specification, implementation, security, acceptance, discovery) in einer Version, jedes Modul
mit eigenem `MANIFEST` (ADR-0038, ADR-0044, ADR-0047). Was security, acceptance und discovery
beitragen, beschreibt deren eigenes `build.py` (`module_tree`). _(confidence: verified — cli/build.py, REQ-0015, REQ-0159)_

**Schnittstelle.**

| Aufruf | Wirkung |
|---|---|
| `python3 cli/build.py` | baut `cli/dist/spine.pyz` |
| `python3 cli/build.py dist` | lässt Tests und Beispielfälle aller Module laufen (`CHECKS`) und schreibt nur, wenn alle grün sind, die Auslieferung als Commit auf den Zweig `dist` und setzt den Tag `spine/v<version>` (ADR-0044) |
| `python3 cli/build.py install <projekt>` | schreibt den Stand der Arbeitskopie in ein Projekt und richtet dessen Speichen ein ([Speichen einrichten](speichen-einrichten.md)), zum Erproben vor einem Release |

**Innen.** Die Datei `spine.pyz` hat feste Zeitstempel, damit dieselben Quellen immer
dieselbe Datei ergeben. Vor einem Commit auf `dist` prüft der Baustein, dass Standard,
README und Prüfwerkzeug dieselbe Version nennen und dass eine geänderte Auslieferung
eine neue Version hat (ADR-0017). Zweig und Tag kommen aus derselben Konstante wie die
Adresse in `version` (`cli/docspine/version.py`, REQ-0124). Was ausgeliefert wird, steht in
[Verteilung](../07-deployment.md). _(confidence: verified — cli/build.py)_

## Umgesetzte Requirements

<!-- generated:realized -->
- ✅ [REQ-0015](../01-goals/requirements/REQ-0015.md) The checker shall run as a single file with Python 3.9 or later without installing further packages.
- ✅ [REQ-0175](../01-goals/requirements/REQ-0175.md) WHEN spine is delivered with build.py dist, it shall also commit the checked-in sources without the example cases, the trial runs and the settings of an IDE to the branch public, with the previous commit of public as the only parent.
- ✅ [REQ-0176](../01-goals/requirements/REQ-0176.md) WHEN spine is delivered with build.py dist, it shall also run the tests of every module in the sources for the branch public and commit nothing if one of them fails.
<!-- /generated -->
