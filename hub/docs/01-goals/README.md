# Ziele und Anforderungen

Kapitel 1 des Dokuments: warum es das Projekt gibt ([Vision](vision.md)) und was es
leisten soll, heruntergebrochen in Epics, Stories und Requirements.

<!-- generated:status -->
## [E-GENERATOR](epics/E-GENERATOR.md) — Prüfen und Erzeugen per CLI

Status: 🟡 in Arbeit

| Story | Titel | Status |
|---|---|---|
| [US-0004](stories/US-0004.md) | CLI-Kern mit check und render | ✅ verifiziert |
| [US-0005](stories/US-0005.md) | Neue Prüfungen und generierte Bereiche | ✅ verifiziert |
| [US-0006](stories/US-0006.md) | Testergebnisse anbinden, Beispiel Maven und JUnit 5 | ✅ verifiziert |
| [US-0015](stories/US-0015.md) | Veraltete Diagrammbilder erkennen | ✅ verifiziert |
| [US-0019](stories/US-0019.md) | Bausteine zeigen nur gültige Requirements | ✅ verifiziert |
| [US-0020](stories/US-0020.md) | Risiken und Schulden mit ID | ✅ verifiziert |
| [US-0021](stories/US-0021.md) | Akzeptanz als Vollständigkeitsprobe | 🏁 validiert |
| [US-0022](stories/US-0022.md) | Requirements nennen ihre Entscheidung | 🏁 validiert |
| [US-0023](stories/US-0023.md) | Akzeptanzkriterien mit Kennung | 🏁 validiert |
| [US-0024](stories/US-0024.md) | Fortschritt eines Risikos sichtbar | 🏁 validiert |
| [US-0026](stories/US-0026.md) | Akzeptanzkriterien und Akzeptanztests ohne Rauschen und ohne Verstecke | ⚪ offen |
| [US-0027](stories/US-0027.md) | Gerissene Glieder der Kette melden | 🏁 validiert |
| [US-0044](stories/US-0044.md) | Protokoll der Abnahme in der Spalte „Abnahme“ verlinken | 🏁 validiert |
| [US-0045](stories/US-0045.md) | Neue ID bei geändertem Inhalt durchsetzen | 🏁 validiert |
| [US-0051](stories/US-0051.md) | Durchführung eines Tests als eigenes Feld (automatisiert oder manuell) | 🏁 validiert |
| [US-0062](stories/US-0062.md) | Kriterien-IDs ohne Bindestrich im Testnamen | 🏁 validiert |
| [US-0063](stories/US-0063.md) | Befehle weisen Argumente ab, die sie nicht verarbeiten | 🏁 validiert |
| [US-0065](stories/US-0065.md) | Die erreichte Teststufe in der Übersicht | 🏁 validiert |
| [US-0067](stories/US-0067.md) | Woher ein Nachweis stammt | 🏁 validiert |
| [US-0069](stories/US-0069.md) | Parallel arbeiten ohne Kollisionen | 🏁 validiert |
| [US-0070](stories/US-0070.md) | Testberichte anderer Repositories, auch aus einem Worktree | ⚪ offen · Stufe: ohne Test |
| [US-0071](stories/US-0071.md) | Render hängt nur an eingecheckten Daten | ⚪ offen · Stufe: ohne Test |
| [US-0072](stories/US-0072.md) | Beinahe-Treffer im Nachweis | ⚪ offen · Stufe: ohne Test |
| [US-0073](stories/US-0073.md) | Verweise auf entfernte Kriterien | ⚪ offen · Stufe: ohne Test |
| [US-0076](stories/US-0076.md) | query liest einen committeten Stand | 🏁 validiert |
| [US-0077](stories/US-0077.md) | query zeigt, wo an einer Story gearbeitet wird | 🏁 validiert |
| [US-0078](stories/US-0078.md) | Hinweis auf veraltete Testergebnisse | 🏁 validiert |
| [US-0079](stories/US-0079.md) | Die Meldung zu reserved-status sagt, was eine Abnahme von Hand braucht | 🏁 validiert |
| [US-0080](stories/US-0080.md) | query zeigt einen Bau, bevor er die Story-Datei ändert | 🏁 validiert |
| [US-0081](stories/US-0081.md) | work trennt echte Arbeit von Lieferung, Erzeugtem und Merge und sagt, weshalb | 🏁 validiert |
| [US-0082](stories/US-0082.md) | Eine Story nennt ihre Voraussetzungen | 🏁 validiert |
| [US-0083](stories/US-0083.md) | render lässt Gate und Stufe bei veralteten Ergebnissen stehen | 🏁 validiert |
| [US-0084](stories/US-0084.md) | render schreibt nach einem Teillauf der Tests keine Belege herunter | 🏁 validiert |
| [US-0085](stories/US-0085.md) | check vergleicht den Status eines Commits mit seinen Eltern | 🏁 validiert |
| [US-0086](stories/US-0086.md) | decide schreibt Entscheidungen der Person nach den Regeln | 🏁 validiert |
| [US-0087](stories/US-0087.md) | query zeigt Arbeit auf Branches des Remote, mit Autor und Datum | 🏁 validiert |
| [US-0088](stories/US-0088.md) | ready sagt, ob ein Branch bereit zum Zusammenführen ist, und warum nicht | 🏁 validiert |
| [US-0091](stories/US-0091.md) | Mergen ohne Konflikte in erzeugten Bereichen | 🏁 validiert |
| [US-0092](stories/US-0092.md) | decide lehnt ab, legt still und verwirft | 🏁 validiert |
| [US-0093](stories/US-0093.md) | query nennt den Status eines Epics und die Überschneidungen | 🏁 validiert |
| [US-0094](stories/US-0094.md) | Die Doku als ein Dokument exportieren | 🏁 validiert |
| [US-0095](stories/US-0095.md) | decide schreibt beide Seiten einer Ablösung | 🏁 validiert |
| [US-0096](stories/US-0096.md) | Worktrees einheitlich unter .worktree | 🏁 validiert |
| [US-0097](stories/US-0097.md) | Statussprünge während eines Merges richtig prüfen | 🏁 validiert |
| [US-0098](stories/US-0098.md) | Überschneidungen für jede Datei der Doku, ohne erzeugte Bereiche | 🏁 validiert |
| [US-0099](stories/US-0099.md) | validate ohne Beleg von Hand, wenn jedes Kriterium in der Abnahme belegt ist | 🏁 validiert |
| [US-0100](stories/US-0100.md) | decide retire nimmt eine Entscheidung als Nachfolger einer Story | 🏁 validiert |
| [US-0101](stories/US-0101.md) | Einzelne Akzeptanzkriterien durch eine andere Story ablösen | 🏁 validiert |
| [US-0104](stories/US-0104.md) | Ein Projekt neu aufsetzen und die alte Spezifikation als Nachbar behalten | 🏁 validiert |
| [US-0107](stories/US-0107.md) | Eine Story auf ihrem Branch abnehmen, bevor er in den Hauptzweig kommt | 🏁 validiert |
| [US-0108](stories/US-0108.md) | Eine Story vor dem vollen Build abnehmen, zusammenführen nur nach ihm | 🏁 validiert |
| [US-0109](stories/US-0109.md) | Werkzeuge können sich auf die Felder von query verlassen | ⚪ offen · Stufe: ohne Test |

## [E-MIGRATION](epics/E-MIGRATION.md) — Die bestehenden Projekte umstellen

Status: ✅ verifiziert

| Story | Titel | Status |
|---|---|---|
| [US-0012](stories/US-0012.md) | 3dPacMan migrieren | ✅ verifiziert |
| [US-0013](stories/US-0013.md) | Ursprungsprojekt migrieren | ✅ verifiziert |
| [US-0014](stories/US-0014.md) | blocpress migrieren | ✅ verifiziert |
| [US-0038](stories/US-0038.md) | Update ohne Nacharbeit | 🏁 validiert |
| [US-0039](stories/US-0039.md) | Update mit Speichen | 🏁 validiert |
| [US-0103](stories/US-0103.md) | Stories „Bestand“ durch das Feld epic ersetzen | 🏁 validiert |

## [E-NABE](epics/E-NABE.md) — hub für Speichen

Status: 🟡 in Arbeit

| Story | Titel | Status |
|---|---|---|
| [US-0029](stories/US-0029.md) | Modell als Schema | ✅ verifiziert |
| [US-0030](stories/US-0030.md) | Speichen melden sich an | 🟡 in Arbeit · Stufe: ohne Test, system 5/6 |
| [US-0031](stories/US-0031.md) | Lesen und IDs über den Checker | 🏁 validiert |
| [US-0032](stories/US-0032.md) | Modellversion und Migration | 🏁 validiert |
| [US-0033](stories/US-0033.md) | Standard in hub und Arbeitsweise teilen | ✅ verifiziert |
| [US-0034](stories/US-0034.md) | Sprechende Prüfmeldungen | 🏁 validiert |
| [US-0035](stories/US-0035.md) | Eine Familie unter einem Namen | 🏁 validiert |
| [US-0036](stories/US-0036.md) | Downloads an einem Ort | ⛔ abgelöst |
| [US-0037](stories/US-0037.md) | Ein Name, eine Sprache für die Entwicklung | 🏁 validiert |
| [US-0049](stories/US-0049.md) | Anonymisiertes Protokoll aus echten Projekten zur Verbesserung von spine | ⚪ offen · Stufe: ohne Test |
| [US-0052](stories/US-0052.md) | Eine Auslieferung, Speichen je Projekt einschalten | 🏁 validiert |
| [US-0055](stories/US-0055.md) | discovery mit ausliefern | 🏁 validiert |
| [US-0056](stories/US-0056.md) | Stand einer Speiche neben dem Status zeigen | 🏁 validiert |
| [US-0057](stories/US-0057.md) | Journal: wo docspine nicht gereicht hat | 🏁 validiert |
| [US-0058](stories/US-0058.md) | Um Feedback bitten und per Mail schicken | ⚪ offen · Stufe: ohne Test |
| [US-0059](stories/US-0059.md) | Aufgaben und Skills in AGENTS.md | 🏁 validiert |
| [US-0060](stories/US-0060.md) | Die Markierung „ohne Systemtest“ erklären | 🏁 validiert |
| [US-0061](stories/US-0061.md) | Das Update committet die erneuerten Bereiche | 🏁 validiert |
| [US-0064](stories/US-0064.md) | Die Branch-Regel in AGENTS.md | 🏁 validiert |
| [US-0066](stories/US-0066.md) | Ein fehlender Bereich skills fällt auf | 🏁 validiert |
| [US-0074](stories/US-0074.md) | Öffentlich unter docspine | 🏁 validiert |

## [E-SKILLS](epics/E-SKILLS.md) — Geführte Abläufe als Skills

Status: 🟡 in Arbeit

| Story | Titel | Status |
|---|---|---|
| [US-0007](stories/US-0007.md) | docspine-init | ✅ verifiziert |
| [US-0009](stories/US-0009.md) | docspine-adopt | ✅ verifiziert |
| [US-0010](stories/US-0010.md) | docspine-gate | ✅ verifiziert |
| [US-0011](stories/US-0011.md) | Kaltstart-Test | ✅ verifiziert |
| [US-0016](stories/US-0016.md) | docspine-update | ✅ verifiziert |
| [US-0018](stories/US-0018.md) | Über neue Versionen informiert werden | ✅ verifiziert |
| [US-0025](stories/US-0025.md) | Erkennen, wie alt der Versionshinweis ist | 🏁 validiert |
| [US-0028](stories/US-0028.md) | Verhalten der Skills an Beispielfällen nachweisen | 🏁 validiert |
| [US-0048](stories/US-0048.md) | Reverse-Dokumentation für bestehende Projekte | ⚪ offen · Stufe: ohne Test |
| [US-0050](stories/US-0050.md) | Getrennte Auslieferung der Skills | ⛔ abgelöst |

## [E-STANDARD](epics/E-STANDARD.md) — Der Standard als lesbares Regelwerk

Status: 🟡 in Arbeit

| Story | Titel | Status |
|---|---|---|
| [US-0001](stories/US-0001.md) | STANDARD.md schreiben | ✅ verifiziert |
| [US-0002](stories/US-0002.md) | Regeln aus den Skills in den Standard verlagern | ✅ verifiziert |
| [US-0003](stories/US-0003.md) | Frontmatter als JSON Schema | ⛔ abgelöst |
| [US-0017](stories/US-0017.md) | Arbeiten im kleinen Team | ✅ verifiziert |
| [US-0040](stories/US-0040.md) | Das Akzeptanzkriterium als Einheit | ✅ verifiziert |
| [US-0041](stories/US-0041.md) | Lesbare Übersichten | 🏁 validiert |
| [US-0042](stories/US-0042.md) | Orientierung in der Doku | 🏁 validiert |
| [US-0043](stories/US-0043.md) | Akzeptanzkriterien über die Oberfläche belegt | 🏁 validiert |
| [US-0046](stories/US-0046.md) | ADR nach der Abnahme korrigieren dürfen, solange nichts darauf aufbaut | 🏁 validiert |
| [US-0047](stories/US-0047.md) | Feinarbeit an der Oberfläche ohne eigenes Kriterium | ⚪ offen · Stufe: ohne Test |
| [US-0053](stories/US-0053.md) | Verweise über Modulgrenzen | 🏁 validiert |
| [US-0054](stories/US-0054.md) | Stufen aus dem Profil auch für req-results.json | 🏁 validiert |
| [US-0068](stories/US-0068.md) | Experiment festhalten | 🏁 validiert |
| [US-0075](stories/US-0075.md) | Der Standard sagt, was der Status festhält und ab wann er gilt | 🏁 validiert |
| [US-0089](stories/US-0089.md) | Annahmen im Bau stehen in der Story und warten auf die Person | 🏁 validiert |
| [US-0090](stories/US-0090.md) | Freier Text unter Annahmen bleibt erlaubt | 🏁 validiert |
| [US-0102](stories/US-0102.md) | Requirements gehören zu einem Epic | 🏁 validiert |
| [US-0105](stories/US-0105.md) | Requirements auf Deutsch nach EARS | 🏁 validiert |
| [US-0106](stories/US-0106.md) | Abnahmeart je Kriterium, die Vorgabe ist das Gate | 🏁 validiert |

## Offene Fragen

- [01-goals/stories/US-0030.md](stories/US-0030.md): AC-7: UNKNOWN — offene Frage: Braucht es Verweise über Projektgrenzen (etwa `decisions: [hub:ADR-0033]`), damit eine Speiche Entscheidungen des hub nennen kann? Bisher verweisen secspine (ADR-0010) und die Speiche doc (ADR-0037) nur im Text.
- [01-goals/stories/US-0047.md](stories/US-0047.md): AC-1: UNKNOWN — offene Frage: Sieht der Standard solche Feinarbeit überhaupt vor, oder bleibt sie bewusst außerhalb der Doku?
- [01-goals/stories/US-0047.md](stories/US-0047.md): AC-2: UNKNOWN — offene Frage: Wo wird sie festgehalten, etwa als Abschnitt im Protokoll der Abnahme ohne Kriterium, als eigene Story oder unter einem Epic für Bedienung?
- [01-goals/stories/US-0047.md](stories/US-0047.md): AC-3: UNKNOWN — offene Frage: Wird Feinarbeit getestet, und wenn ja, auf welcher Stufe?
- [01-goals/stories/US-0048.md](stories/US-0048.md): AC-1: UNKNOWN — offene Frage: Welchen Umfang hat die abgeleitete Doku: nur Bausteine und Requirements, auch Stories und Akzeptanzkriterien, auch ADRs?
- [01-goals/stories/US-0048.md](stories/US-0048.md): AC-2: UNKNOWN — offene Frage: Welchen Status bekommt, was aus dem Code abgeleitet ist, und wie wird es als abgeleitet und noch nicht abgestimmt gekennzeichnet?
- [01-goals/stories/US-0048.md](stories/US-0048.md): AC-3: UNKNOWN — offene Frage: Ist es eine Erweiterung von `spine-adopt` oder ein eigener Skill?
- [01-goals/stories/US-0048.md](stories/US-0048.md): AC-4: UNKNOWN — offene Frage: Wie werden bestehende Tests den abgeleiteten Requirements und Kriterien zugeordnet?
- [01-goals/stories/US-0050.md](stories/US-0050.md): AC-1: UNKNOWN — offene Frage: Ist die getrennte Auslieferung der Skills je Speiche sinnvoll, oder genügt eine gemeinsame Auslieferung mit dem hub?
- [01-goals/stories/US-0050.md](stories/US-0050.md): AC-2: UNKNOWN — offene Frage: Was spricht für die Trennung (etwa eigene Versionen und Installation je Speiche), was dagegen (etwa Aufwand bei Einrichtung und Update)?
- [01-goals/stories/US-0058.md](stories/US-0058.md): AC-6: UNKNOWN — offene Frage: An welche Adresse geht die Mail?
- [09-decisions/ADR-0030.md](../09-decisions/ADR-0030.md): UNKNOWN — offene Frage: Darf ein Punkt der Akzeptanz ein Requirement einer anderen Story nennen, oder nur die in `requirements` der eigenen Story? Vorläufig ist jedes vorhandene Requirement erlaubt; die Erfahrung in Projekten soll es klären.
- [09-decisions/ADR-0030.md](../09-decisions/ADR-0030.md): UNKNOWN — offene Frage: Soll eine Story mit einem `UNKNOWN` in der Akzeptanz `verified` sein dürfen? Bisher blockiert `UNKNOWN` nie etwas; vorläufig bleibt es dabei.

## Offene Entscheidungen

_keine_

## Widersprüche

_keine_

## Kapitel ohne Inhalt

_keine_

## Teilweise gefüllte Kapitel

_keine_
<!-- /generated -->
