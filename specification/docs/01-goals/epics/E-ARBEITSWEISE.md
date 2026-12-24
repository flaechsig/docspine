---
id: E-ARBEITSWEISE
title: Spezifizieren und entscheiden
---

# E-ARBEITSWEISE — Spezifizieren und entscheiden

Die Skills der Speiche specification und ihre Arbeitsweise (`METHOD.md`), nachgewiesen an Beispielfällen.

## Stories

<!-- generated:stories -->
- [US-0008](../stories/US-0008.md) — Methodik-Skills zusammenführen
- [US-0035](../stories/US-0035.md) — Skills von specification an Beispielfällen nachweisen
- [US-0036](../stories/US-0036.md) — Kriterien statt wiederholender Requirements
- [US-0037](../stories/US-0037.md) — Kriterien als Tabelle schreiben
- [US-0038](../stories/US-0038.md) — Entscheidungen mit Text und Wirkung vorlegen
- [US-0039](../stories/US-0039.md) — Übernommene Kriterien neu begründen
- [US-0040](../stories/US-0040.md) — ADR korrigieren statt ablösen
- [US-0041](../stories/US-0041.md) — Ausprobieren, ohne zuzusagen
- [US-0042](../stories/US-0042.md) — Parallele Sessions
- [US-0043](../stories/US-0043.md) — Ein Bauplan für ein Vorhaben über mehrere Repositories
- [US-0044](../stories/US-0044.md) — Ein Worktree je Repository für das ganze Vorhaben
- [US-0045](../stories/US-0045.md) — Werkzeuge, die für die Person Status schreiben
- [US-0046](../stories/US-0046.md) — METHOD 3.4 nennt den Schritt, der nicht übersprungen wird, wie das Modell
- [US-0047](../stories/US-0047.md) — METHOD 8.2 sagt, wann ein Bau den Status ändert
- [US-0048](../stories/US-0048.md) — Voraussetzungen beim Spezifizieren und Freigeben
- [US-0049](../stories/US-0049.md) — Arbeit im Team über den Remote
- [US-0050](../stories/US-0050.md) — Bereit zum Zusammenführen
- [US-0051](../stories/US-0051.md) — Nacharbeit nach dem Review
- [US-0052](../stories/US-0052.md) — Annahmen im Bau und Entscheidungen per decide
- [US-0053](../stories/US-0053.md) — Baureife beim Freigeben
- [US-0054](../stories/US-0054.md) — Ein Anliegen einordnen, bevor eine Story entsteht
- [US-0055](../stories/US-0055.md) — Ein Epic durchsehen, wenn es zu groß wird
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0084](../requirements/REQ-0084.md) | WHEN the content of an acceptance criterion changes, docspine-require shall give it a new ID and keep acceptance criteria that start with UNKNOWN open. | umgesetzt |
| [REQ-0085](../requirements/REQ-0085.md) | docspine-require shall write new requirements as proposed and shall not write code. | umgesetzt |
| [REQ-0087](../requirements/REQ-0087.md) | spine-spec-require shall write a requirement only where it adds a rule, a number or a limit to an acceptance criterion or states a quality that no criterion states, and shall name it in each criterion it refines. | umgesetzt |
| [REQ-0088](../requirements/REQ-0088.md) | WHEN the person releases a story for building, spine-spec-require shall set the story and every requirement its acceptance criteria name to planned, in one commit of its own. | umgesetzt |
| [REQ-0089](../requirements/REQ-0089.md) | spine-spec-require shall write the acceptance criteria of a story as rows of the table under the acceptance criteria heading, with criterion ID, text and the requirements that refine it, and leave the cells for gate and acceptance empty. | umgesetzt |
| [REQ-0090](../requirements/REQ-0090.md) | WHEN a story or requirement is superseded and a criterion or requirement is carried over into its successor, spine-spec-require and spine-spec-decide shall present to the user the reason it arose from, with its source, in this order: the rationale of the refining requirement, the ADR in its decisions, the origin and text of the old story, the commit message that added the criterion, and carry it over only after the user confirms that the reason still holds. | umgesetzt |
| [REQ-0091](../requirements/REQ-0091.md) | IF no reason is recorded for a carried-over criterion or requirement, THEN spine-spec-require and spine-spec-decide shall tell the user so and carry it over only if the user states a reason. | umgesetzt |
| [REQ-0092](../requirements/REQ-0092.md) | WHEN a criterion or requirement is carried over, spine-spec-require and spine-spec-decide shall write the confirmed or stated reason into the rationale of the requirement that refines it in the successor. | umgesetzt |
| [REQ-0093](../requirements/REQ-0093.md) | WHEN the user wants to change an accepted ADR, spine-spec-decide shall check whether any artifact refers to it; IF none does, it shall offer to set the ADR back to proposed, correct it, record date and content of the correction under consequences and present it to the user for acceptance again, and otherwise propose superseding it and name the referring artifacts. | umgesetzt |
<!-- /generated -->
