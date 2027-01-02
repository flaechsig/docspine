---
id: E-GENERATOR
title: Prüfen und Erzeugen per CLI
---

# E-GENERATOR — Prüfen und Erzeugen per CLI

Eine eigenständige CLI prüft die Doku gegen den Standard und erzeugt generierte Bereiche und Ansichten, mit optionaler Anbindung an den Build und an Testergebnisse.

## Stories

<!-- generated:stories -->
- [US-0004](../stories/US-0004.md) — CLI-Kern mit check und render
- [US-0005](../stories/US-0005.md) — Neue Prüfungen und generierte Bereiche
- [US-0006](../stories/US-0006.md) — Testergebnisse anbinden, Beispiel Maven und JUnit 5
- [US-0015](../stories/US-0015.md) — Veraltete Diagrammbilder erkennen
- [US-0019](../stories/US-0019.md) — Bausteine zeigen nur gültige Requirements
- [US-0020](../stories/US-0020.md) — Risiken und Schulden mit ID
- [US-0021](../stories/US-0021.md) — Akzeptanz als Vollständigkeitsprobe
- [US-0022](../stories/US-0022.md) — Requirements nennen ihre Entscheidung
- [US-0023](../stories/US-0023.md) — Akzeptanzkriterien mit Kennung
- [US-0024](../stories/US-0024.md) — Fortschritt eines Risikos sichtbar
- [US-0026](../stories/US-0026.md) — Akzeptanzkriterien und Akzeptanztests ohne Rauschen und ohne Verstecke
- [US-0027](../stories/US-0027.md) — Gerissene Glieder der Kette melden
- [US-0044](../stories/US-0044.md) — Protokoll der Abnahme in der Spalte „Abnahme“ verlinken
- [US-0045](../stories/US-0045.md) — Neue ID bei geändertem Inhalt durchsetzen
- [US-0051](../stories/US-0051.md) — Durchführung eines Tests als eigenes Feld (automatisiert oder manuell)
- [US-0062](../stories/US-0062.md) — Kriterien-IDs ohne Bindestrich im Testnamen
- [US-0063](../stories/US-0063.md) — Befehle weisen Argumente ab, die sie nicht verarbeiten
- [US-0065](../stories/US-0065.md) — Die erreichte Teststufe in der Übersicht
- [US-0067](../stories/US-0067.md) — Woher ein Nachweis stammt
- [US-0069](../stories/US-0069.md) — Parallel arbeiten ohne Kollisionen
- [US-0070](../stories/US-0070.md) — Testberichte anderer Repositories, auch aus einem Worktree
- [US-0071](../stories/US-0071.md) — Render hängt nur an eingecheckten Daten
- [US-0072](../stories/US-0072.md) — Beinahe-Treffer im Nachweis
- [US-0073](../stories/US-0073.md) — Verweise auf entfernte Kriterien
- [US-0076](../stories/US-0076.md) — query liest einen committeten Stand
- [US-0077](../stories/US-0077.md) — query zeigt, wo an einer Story gearbeitet wird
- [US-0078](../stories/US-0078.md) — Hinweis auf veraltete Testergebnisse
- [US-0079](../stories/US-0079.md) — Die Meldung zu reserved-status sagt, was eine Abnahme von Hand braucht
- [US-0080](../stories/US-0080.md) — query zeigt einen Bau, bevor er die Story-Datei ändert
- [US-0081](../stories/US-0081.md) — work trennt echte Arbeit von Lieferung, Erzeugtem und Merge und sagt, weshalb
- [US-0082](../stories/US-0082.md) — Eine Story nennt ihre Voraussetzungen
- [US-0083](../stories/US-0083.md) — render lässt Gate und Stufe bei veralteten Ergebnissen stehen
- [US-0084](../stories/US-0084.md) — render schreibt nach einem Teillauf der Tests keine Belege herunter
- [US-0085](../stories/US-0085.md) — check vergleicht den Status eines Commits mit seinen Eltern
- [US-0086](../stories/US-0086.md) — decide schreibt Entscheidungen der Person nach den Regeln
- [US-0087](../stories/US-0087.md) — query zeigt Arbeit auf Branches des Remote, mit Autor und Datum
- [US-0088](../stories/US-0088.md) — ready sagt, ob ein Branch bereit zum Zusammenführen ist, und warum nicht
- [US-0091](../stories/US-0091.md) — Mergen ohne Konflikte in erzeugten Bereichen
- [US-0092](../stories/US-0092.md) — decide lehnt ab, legt still und verwirft
- [US-0093](../stories/US-0093.md) — query nennt den Status eines Epics und die Überschneidungen
- [US-0094](../stories/US-0094.md) — Die Doku als ein Dokument exportieren
- [US-0095](../stories/US-0095.md) — decide schreibt beide Seiten einer Ablösung
- [US-0096](../stories/US-0096.md) — Worktrees einheitlich unter .worktree
- [US-0097](../stories/US-0097.md) — Statussprünge während eines Merges richtig prüfen
- [US-0098](../stories/US-0098.md) — Überschneidungen für jede Datei der Doku, ohne erzeugte Bereiche
- [US-0099](../stories/US-0099.md) — validate ohne Beleg von Hand, wenn jedes Kriterium in der Abnahme belegt ist
- [US-0100](../stories/US-0100.md) — decide retire nimmt eine Entscheidung als Nachfolger einer Story
- [US-0101](../stories/US-0101.md) — Einzelne Akzeptanzkriterien durch eine andere Story ablösen
- [US-0104](../stories/US-0104.md) — Ein Projekt neu aufsetzen und die alte Spezifikation als Nachbar behalten
- [US-0107](../stories/US-0107.md) — Eine Story auf ihrem Branch abnehmen, bevor er in den Hauptzweig kommt
- [US-0108](../stories/US-0108.md) — Eine Story vor dem vollen Build abnehmen, zusammenführen nur nach ihm
- [US-0109](../stories/US-0109.md) — Werkzeuge können sich auf die Felder von query verlassen
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0001](../requirements/REQ-0001.md) | IF a required front-matter field is missing or holds a value that is not permitted, THEN the checker shall report error 1 with file and field. | umgesetzt |
| [REQ-0002](../requirements/REQ-0002.md) | IF an artifact's id does not match its file name or is used by more than one file, THEN the checker shall report error 2. | umgesetzt |
| [REQ-0003](../requirements/REQ-0003.md) | IF a front-matter reference names an ID that does not exist, THEN the checker shall report error 3. | umgesetzt |
| [REQ-0004](../requirements/REQ-0004.md) | IF a requirement's source is not listed in the profile, THEN the checker shall report error 4. | umgesetzt |
| [REQ-0006](../requirements/REQ-0006.md) | IF a verified story refers to a requirement that is not implemented, THEN the checker shall report error 6. | umgesetzt |
| [REQ-0007](../requirements/REQ-0007.md) | IF an artifact is superseded or retired without superseded_by, THEN the checker shall report error 7. | umgesetzt |
| [REQ-0009](../requirements/REQ-0009.md) | IF a requirement is planned or proposed and a passing test result exists, THEN the checker shall report error 9. | umgesetzt |
| [REQ-0010](../requirements/REQ-0010.md) | IF a test result names a requirement that does not exist, THEN the checker shall report error 10. | umgesetzt |
| [REQ-0011](../requirements/REQ-0011.md) | IF a relative Markdown link outside code blocks points to a file that does not exist, THEN the checker shall report error 13. | umgesetzt |
| [REQ-0012](../requirements/REQ-0012.md) | WHEN check finds at least one error, the checker shall exit with a non-zero status. | umgesetzt |
| [REQ-0013](../requirements/REQ-0013.md) | WHEN render runs, the checker shall write the status region of 01-goals/README.md with every epic, its derived status and the status of each of its stories. | umgesetzt |
| [REQ-0014](../requirements/REQ-0014.md) | WHEN render runs, the checker shall write the stories region of every epic. | umgesetzt |
| [REQ-0015](../requirements/REQ-0015.md) | The checker shall run as a single file with Python 3.9 or later without installing further packages. | umgesetzt |
| [REQ-0016](../requirements/REQ-0016.md) | IF a generated region or view differs from what render would write, THEN the checker shall report error 11. | umgesetzt |
| [REQ-0018](../requirements/REQ-0018.md) | IF an evidence path does not exist, THEN the checker shall report error 15. | umgesetzt |
| [REQ-0019](../requirements/REQ-0019.md) | WHEN render runs, the checker shall write the requirements region of every story that has requirements, with obligation, statement and status of each. | umgesetzt |
| [REQ-0022](../requirements/REQ-0022.md) | WHEN render runs, the checker shall write the scenarios region of every story that a runtime scenario refers to. | umgesetzt |
| [REQ-0024](../requirements/REQ-0024.md) | WHEN render runs and quality requirements exist, the checker shall write docs/10-quality.md listing them with statement, status and verification. | umgesetzt |
| [REQ-0027](../requirements/REQ-0027.md) | IF docs/README.md was translated from a docspine version other than the one named in .docspine/STANDARD.md, or either file names none, THEN the checker shall report error 14. | umgesetzt |
| [REQ-0029](../requirements/REQ-0029.md) | WHEN the profile names locations in test_reports, the checker shall read every JUnit XML report there and count each test case for every requirement ID in its name or class name. | umgesetzt |
| [REQ-0030](../requirements/REQ-0030.md) | IF a test case in a JUnit XML report contains a failure or an error, THEN the checker shall count it as failed for its requirements, and IF it contains skipped, THEN as skipped. | umgesetzt |
| [REQ-0031](../requirements/REQ-0031.md) | IF a location in test_reports does not exist or a report there cannot be parsed, THEN the checker shall report error 10. | umgesetzt |
| [REQ-0032](../requirements/REQ-0032.md) | IF a requirement is implemented without a passing test result and without both evidence and verification, THEN the checker shall report error 8. | umgesetzt |
| [REQ-0033](../requirements/REQ-0033.md) | WHERE check runs with --without-tests, the checker shall skip the checks that need test results (errors 8, 9 and 10) and say so in its result. | umgesetzt |
| [REQ-0038](../requirements/REQ-0038.md) | WHERE the profile names no test_reports, the checker shall read every XML file in the repository whose root is a test suite, outside .git, docs, .docspine and the skill folders. | umgesetzt |
| [REQ-0039](../requirements/REQ-0039.md) | IF a DOT or PlantUML source under docs, outside docs/legacy, has no SVG next to it, or its SVG does not carry the checksum of the current source, THEN the checker shall report error 12. | umgesetzt |
| [REQ-0040](../requirements/REQ-0040.md) | WHEN the diagram command runs for a DOT or PlantUML source, the CLI shall render the source to an SVG next to it with Graphviz or PlantUML and record the checksum of the source in the SVG. | umgesetzt |
| [REQ-0041](../requirements/REQ-0041.md) | IF the tool needed to render a diagram source is not installed or reports an error, THEN the CLI shall stop with a message naming the tool and leave the SVG unchanged. | umgesetzt |
| [REQ-0045](../requirements/REQ-0045.md) | WHEN render runs, the checker shall write the realized region of every building block with the requirements whose evidence lies under the block's path, leaving out requirements that are superseded or rejected. | umgesetzt |
| [REQ-0046](../requirements/REQ-0046.md) | WHEN the checker loads a project, it shall read every Markdown file in docs/11-risks/ except README.md as a risk, and report error 1 or 2 if its id is not of the form R-NNNN, SEC-NNNN or TD-NNNN matching the file name, or its status is not open, accepted, closed or superseded. | umgesetzt |
| [REQ-0047](../requirements/REQ-0047.md) | IF a story lists an ID in addresses that is not a risk of the project, THEN the checker shall report error 3. | umgesetzt |
| [REQ-0048](../requirements/REQ-0048.md) | IF a risk has the status closed and a story that lists it in addresses is neither verified nor superseded, THEN the checker shall report error 16. | umgesetzt |
| [REQ-0049](../requirements/REQ-0049.md) | WHEN render runs, the checker shall write the stories region of every risk with the stories that list it in addresses and their status. | umgesetzt |
| [REQ-0050](../requirements/REQ-0050.md) | WHEN render runs and the project has risks, the checker shall write the risks region of docs/11-risks/README.md with every risk, grouped into architecture risks, security risks and technical debt. | umgesetzt |
| [REQ-0051](../requirements/REQ-0051.md) | IF renumber is asked to give a risk an ID with a different prefix, THEN the CLI shall refuse and change nothing. | umgesetzt |
| [REQ-0053](../requirements/REQ-0053.md) | IF an item of a story's acceptance section names a requirement ID that does not exist, THEN the checker shall report error 3. | umgesetzt |
| [REQ-0054](../requirements/REQ-0054.md) | WHEN a test case name contains a story ID, the checker shall count the test case only for that story and not for any requirement ID in the same name. | umgesetzt |
| [REQ-0055](../requirements/REQ-0055.md) | IF a test result names a story that does not exist, THEN the checker shall report error 10. | umgesetzt |
| [REQ-0056](../requirements/REQ-0056.md) | IF a requirement lists an ID in decisions that is not an ADR of the project, THEN the checker shall report error 3. | umgesetzt |
| [REQ-0057](../requirements/REQ-0057.md) | IF a requirement is planned or implemented and lists in decisions an ADR that is proposed or rejected, THEN the checker shall report error 18. | umgesetzt |
| [REQ-0058](../requirements/REQ-0058.md) | IF an ADR has the field requires, THEN the checker shall report error 1 and name decisions in the requirements as its replacement. | umgesetzt |
| [REQ-0059](../requirements/REQ-0059.md) | WHEN render runs, the checker shall write the context region of every requirement with its stories, their epics and the ADRs listed in its decisions. | umgesetzt |
| [REQ-0060](../requirements/REQ-0060.md) | WHEN render runs, the checker shall write the requirements region of every ADR with the requirements that list it in decisions and their status. | umgesetzt |
| [REQ-0061](../requirements/REQ-0061.md) | IF an ADR lists in supersedes an ADR that is neither accepted nor superseded, THEN the checker shall report error 19. | umgesetzt |
| [REQ-0063](../requirements/REQ-0063.md) | IF an acceptance criterion does not start with an ID of the form AC-n, or its ID occurs twice in the story, THEN the checker shall report error 20. | umgesetzt |
| [REQ-0064](../requirements/REQ-0064.md) | IF a test result names an acceptance criterion that the story does not have, THEN the checker shall report error 10. | umgesetzt |
| [REQ-0065](../requirements/REQ-0065.md) | WHEN render runs, the checker shall list an acceptance criterion whose text after its ID starts with UNKNOWN among the open questions. | umgesetzt |
| [REQ-0066](../requirements/REQ-0066.md) | WHEN render runs, the checker shall show in the risks region the status of every story next to its link. | umgesetzt |
| [REQ-0068](../requirements/REQ-0068.md) | IF a story that is neither verified, superseded nor retired names a superseded or rejected requirement in requirements or in an acceptance criterion, THEN the checker shall report error 21 and name the requirements in its superseded_by. | umgesetzt |
| [REQ-0069](../requirements/REQ-0069.md) | IF a story is verified and the text of one of its acceptance criteria starts with UNKNOWN after its ID, THEN the checker shall report error 22. | umgesetzt |
| [REQ-0072](../requirements/REQ-0072.md) | IF every test result of a requirement is skipped, THEN the checker shall not count the requirement as passed. | umgesetzt |
| [REQ-0073](../requirements/REQ-0073.md) | The checker shall read every file named req-results.json in the repository outside .git, the skipped folders and folders below the root that hold their own .git (a nested repository or a worktree), whether or not the profile names test_reports, and shall skip those folders when it looks for JUnit reports too. | umgesetzt |
| [REQ-0074](../requirements/REQ-0074.md) | WHEN the name of a test case contains a story ID followed by an acceptance criterion ID, separated only by spaces, a colon or a slash, the checker shall count the result for that acceptance criterion. | umgesetzt |
| [REQ-0075](../requirements/REQ-0075.md) | WHEN a test result names a story that is superseded or retired, the checker shall not report an error for it. | umgesetzt |
| [REQ-0090](../requirements/REQ-0090.md) | IF a risk is closed and no story names it in addresses, THEN the checker shall report error 24. | umgesetzt |
| [REQ-0094](../requirements/REQ-0094.md) | WHERE a spoke manifest in .spine/spokes/ declares prefixes, fields or values for a kind of artifact, the checker shall accept them on artifacts of that kind. | umgesetzt |
| [REQ-0095](../requirements/REQ-0095.md) | IF the front matter of an artifact contains a field or value that neither the model nor a spoke manifest defines for its kind, THEN the checker shall report unknown-field. | umgesetzt |
| [REQ-0100](../requirements/REQ-0100.md) | WHEN called with migrate, the checker shall apply the migration steps of every model version between the recorded one and its own, in order, and record its own version in the profile. | umgesetzt |
| [REQ-0136](../requirements/REQ-0136.md) | The checker shall accept an acceptance criterion that names no requirement. | umgesetzt |
| [REQ-0144](../requirements/REQ-0144.md) | IF a story is verified without requirements, without acceptance criteria and without evidence, THEN the checker shall report error 5. | umgesetzt |
| [REQ-0145](../requirements/REQ-0145.md) | IF an artifact names in superseded_by an ADR that is neither accepted nor superseded, THEN the checker shall report superseded-by-open-decision. | umgesetzt |
| [REQ-0173](../requirements/REQ-0173.md) | WHEN called with next-id and a prefix, the checker shall also treat as used every ID of that prefix whose file lies in another working tree of the repository, committed or not. | umgesetzt |
| [REQ-0177](../requirements/REQ-0177.md) | WHEN render runs, the checker shall write into the status region of docs/01-goals/README.md the epics with their stories, the open questions, the contradictions, the chapters without content and the partly filled chapters, without counts per status and without searching generated regions. | umgesetzt |
| [REQ-0178](../requirements/REQ-0178.md) | WHEN render runs, the checker shall list every decision with status proposed under open decisions in the status region of docs/01-goals/README.md. | umgesetzt |
<!-- /generated -->
