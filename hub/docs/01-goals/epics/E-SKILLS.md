---
id: E-SKILLS
title: Geführte Abläufe als Skills
---

# E-SKILLS — Geführte Abläufe als Skills

Die Skill-Familie `docspine-*` führt durch die Arbeit mit dem Standard, nach dem offenen Agent-Skills-Standard und ohne eigenes Regelwissen.

## Stories

<!-- generated:stories -->
- [US-0007](../stories/US-0007.md) — docspine-init
- [US-0009](../stories/US-0009.md) — docspine-adopt
- [US-0010](../stories/US-0010.md) — docspine-gate
- [US-0011](../stories/US-0011.md) — Kaltstart-Test
- [US-0016](../stories/US-0016.md) — docspine-update
- [US-0018](../stories/US-0018.md) — Über neue Versionen informiert werden
- [US-0025](../stories/US-0025.md) — Erkennen, wie alt der Versionshinweis ist
- [US-0028](../stories/US-0028.md) — Verhalten der Skills an Beispielfällen nachweisen
- [US-0048](../stories/US-0048.md) — Reverse-Dokumentation für bestehende Projekte
- [US-0050](../stories/US-0050.md) — Getrennte Auslieferung der Skills
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0042](../requirements/REQ-0042.md) | WHEN the command `version` is run, the CLI shall report the installed version and the newest released version and, if the newest is newer, the changelog entries of the versions in between. | umgesetzt |
| [REQ-0043](../requirements/REQ-0043.md) | WHILE the last successful lookup is less than one day old, the CLI shall answer the command `version` from a cache in the user's cache folder without network access, unless the option `--now` is given. | umgesetzt |
| [REQ-0044](../requirements/REQ-0044.md) | IF the newest version cannot be fetched within 5 seconds, THEN the CLI shall report that it could not check, show the last cached result if there is one, and exit with code 0. | umgesetzt |
| [REQ-0067](../requirements/REQ-0067.md) | WHEN the version command answers from its cache, the CLI shall name the date and time of the last check. | umgesetzt |
| [REQ-0080](../requirements/REQ-0080.md) | WHEN docspine-update replaces the skills, it shall remove only the skill folders listed in the manifest of the installed version. | umgesetzt |
| [REQ-0081](../requirements/REQ-0081.md) | WHEN docspine-update skips versions, it shall apply the migrations of every version in between, and the check shall report OK afterwards. | umgesetzt |
| [REQ-0082](../requirements/REQ-0082.md) | WHEN docspine-update meets a risk table in 11-risks.md, it shall move every risk into a file of its own and keep its ID, including SEC IDs. | umgesetzt |
| [REQ-0088](../requirements/REQ-0088.md) | WHEN docspine-adopt moves files, it shall move them in a commit of their own before changing their content. | umgesetzt |
| [REQ-0089](../requirements/REQ-0089.md) | WHEN docspine-adopt finds a story marked as done that names a rejected or superseded requirement, it shall list this as a contradiction in its plan. | umgesetzt |
| [REQ-0116](../requirements/REQ-0116.md) | IF grade finds fewer than three runs of a case, THEN it shall leave evals/req-results.json unchanged. | umgesetzt |
<!-- /generated -->
