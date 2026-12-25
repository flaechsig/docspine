---
title: Projekt laden
path: [cli/docspine/project.py, cli/docspine/frontmatter.py, cli/docspine/_vendor/]
---

# Projekt laden

**Verantwortung.** Liest Profil, alle Artefakte unter `docs/` und die Testergebnisse in
ein gemeinsames Modell, auf dem Prüfung und Erzeugung arbeiten. Probleme beim Lesen
werden als Befund gesammelt, nicht als Abbruch. _(confidence: verified —
cli/docspine/project.py)_

**Frontmatter.** Alle Werte werden als Text gelesen. YAML 1.1 würde sonst `0.1` zur Zahl,
`2026-10-03` zum Datum und `NO` zu `False` machen. PyYAML liegt eingepackt unter
`_vendor/`, damit keine Installation nötig ist. _(confidence: verified —
cli/docspine/frontmatter.py, REQ-0015)_

**Testergebnisse.** Zwei Quellen, beide in dasselbe Modell:
- `req-results.json` (Standard 8.1), überall im Repository gesucht
- JUnit-XML-Berichte: aus den Orten in `test_reports` des Profils oder, wenn dort nichts
  steht, aus jeder XML-Datei mit `<testsuite`. `docs/`, `.spine/`, `.agents/` und
  `.claude/` werden dabei übersprungen, ebenso der alte Ordner `.docspine/`. Die
  Requirement-ID steht im Testnamen.

_(confidence: verified — cli/docspine/project.py, REQ-0029, REQ-0030, REQ-0031, REQ-0038)_

## Umgesetzte Requirements

<!-- generated:realized -->
- ✅ [REQ-0001](../01-goals/requirements/REQ-0001.md) IF a required front-matter field is missing or holds a value that is not permitted, THEN the checker shall report error 1 with file and field.
- ✅ [REQ-0010](../01-goals/requirements/REQ-0010.md) IF a test result names a requirement that does not exist, THEN the checker shall report error 10.
- ✅ [REQ-0015](../01-goals/requirements/REQ-0015.md) The checker shall run as a single file with Python 3.9 or later without installing further packages.
- ✅ [REQ-0029](../01-goals/requirements/REQ-0029.md) WHEN the profile names locations in test_reports, the checker shall read every JUnit XML report there and count each test case for every requirement ID in its name or class name.
- ✅ [REQ-0030](../01-goals/requirements/REQ-0030.md) IF a test case in a JUnit XML report contains a failure or an error, THEN the checker shall count it as failed for its requirements, and IF it contains skipped, THEN as skipped.
- ✅ [REQ-0031](../01-goals/requirements/REQ-0031.md) IF a location in test_reports does not exist or a report there cannot be parsed, THEN the checker shall report error 10.
- ✅ [REQ-0038](../01-goals/requirements/REQ-0038.md) WHERE the profile names no test_reports, the checker shall read every XML file in the repository whose root is a test suite, outside .git, docs, .docspine and the skill folders.
- ✅ [REQ-0046](../01-goals/requirements/REQ-0046.md) WHEN the checker loads a project, it shall read every Markdown file in docs/11-risks/ except README.md as a risk, and report error 1 or 2 if its id is not of the form R-NNNN, SEC-NNNN or TD-NNNN matching the file name, or its status is not open, accepted, closed or superseded.
- ✅ [REQ-0054](../01-goals/requirements/REQ-0054.md) WHEN a test case name contains a story ID, the checker shall count the test case only for that story and not for any requirement ID in the same name.
- ✅ [REQ-0064](../01-goals/requirements/REQ-0064.md) IF a test result names an acceptance criterion that the story does not have, THEN the checker shall report error 10.
- ✅ [REQ-0072](../01-goals/requirements/REQ-0072.md) IF every test result of a requirement is skipped, THEN the checker shall not count the requirement as passed.
- ✅ [REQ-0073](../01-goals/requirements/REQ-0073.md) The checker shall read every file named req-results.json in the repository outside .git, the skipped folders and folders below the root that hold their own .git (a nested repository or a worktree), whether or not the profile names test_reports, and shall skip those folders when it looks for JUnit reports too.
- ✅ [REQ-0074](../01-goals/requirements/REQ-0074.md) WHEN the name of a test case contains a story ID followed by an acceptance criterion ID, separated only by spaces, a colon or a slash, the checker shall count the result for that acceptance criterion.
- ✅ [REQ-0101](../01-goals/requirements/REQ-0101.md) The checker shall name the rule of every finding by its name and its number.
<!-- /generated -->
