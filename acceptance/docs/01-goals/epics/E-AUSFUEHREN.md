---
id: E-AUSFUEHREN
title: Läufe gegen eine Umgebung
---

# E-AUSFUEHREN — Läufe gegen eine Umgebung

Akzeptanztests laufen gegen eine Umgebung, auf einem eigenen Branch je Lauf, mit Commit und Umgebung bei jedem Ergebnis.

**Warum.** Akzeptanztests laufen nicht im Merge-Gate; ein Ergebnis ohne Angabe, wogegen getestet wurde, sagt nichts.

## Stories

<!-- generated:stories -->
- [US-0003](../stories/US-0003.md) — Lauf gegen eine Umgebung
- [US-0007](../stories/US-0007.md) — Ergebnisse an ein Testmanagement-Werkzeug übergeben
- [US-0011](../stories/US-0011.md) — Abnahme als Teststufe
- [US-0012](../stories/US-0012.md) — Geführter Benutzerabnahmetest
- [US-0013](../stories/US-0013.md) — Urteile je Kriterium ohne Protokolldokument übernehmen
- [US-0014](../stories/US-0014.md) — Abgelöste Kriterien ohne Abnahmetest und ohne Protokollzeile
- [US-0017](../stories/US-0017.md) — Ein Lauf über einige Stories
- [US-0018](../stories/US-0018.md) — Ein Abnahmelauf überschreibt die Ergebnisse des Gates nicht
- [US-0019](../stories/US-0019.md) — Abnahmeart lesen und das Fremdsystem nennen
- [US-0020](../stories/US-0020.md) — Eine Story vor dem vollen Build abnehmen
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0004](../requirements/REQ-0004.md) | WHEN the results of a run are processed, the checker shall write a run protocol to `acceptance/runs/<date>-<environment>.md` whose first line states the overall result and the number of confirmed acceptance criteria, followed by time, version, environment and the result per acceptance criterion. | umgesetzt |
| [REQ-0005](../requirements/REQ-0005.md) | WHEN a run protocol is written, the checker shall update `acceptance/runs/README.md` with the latest run per environment. | umgesetzt |
| [REQ-0006](../requirements/REQ-0006.md) | WHEN a test case was not run because the environment lacks a capability it requires, the checker shall report its acceptance criterion as not executable and name the missing capability. | umgesetzt |
| [REQ-0007](../requirements/REQ-0007.md) | IF the results of a run name no version or no environment, THEN the checker shall write no run protocol and report what is missing. | umgesetzt |
| [REQ-0008](../requirements/REQ-0008.md) | WHEN a run protocol is written, the checker shall print a merge message of the form `acc: Lauf <date> <environment> – <result> (<confirmed>/<total>)`. | umgesetzt |
| [REQ-0020](../requirements/REQ-0020.md) | IF the version of a run is neither a commit hash nor a release version of the product, THEN the checker shall write no run protocol and report it. | umgesetzt |
| [REQ-0028](../requirements/REQ-0028.md) | IF the results of a run name an acceptance criterion that does not exist, THEN the checker shall list it in the run protocol and state the run as red. | umgesetzt |
| [REQ-0040](../requirements/REQ-0040.md) | IF a test case did not run although the environment has every capability it requires, THEN the checker shall report its acceptance criterion as not run, not as not executable. | umgesetzt |
| [REQ-0048](../requirements/REQ-0048.md) | WHEN acceptance protocol writes req-results.json, it shall give every result the level acceptance. | umgesetzt |
| [REQ-0054](../requirements/REQ-0054.md) | IF a run has no red result but an acceptance criterion with a test case that is not confirmed, THEN the checker shall state the overall result as incomplete, in the first line of the protocol and in the merge message. | umgesetzt |
| [REQ-0055](../requirements/REQ-0055.md) | WHEN a run protocol is written, the checker shall write `acceptance/runs/req-results.json` with the latest result per environment of every acceptance criterion that has a test case, as passed for confirmed, failed for error or flaky, and skipped otherwise, and shall keep the earlier result of a criterion without test case. | umgesetzt |
| [REQ-0056](../requirements/REQ-0056.md) | The checker shall state the overall result of a run as red if any acceptance criterion with a test case is an error, flaky or unknown, and as green only if every acceptance criterion with a test case is confirmed. | umgesetzt |
<!-- /generated -->
