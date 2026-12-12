# Glossar

Begriffe, die nicht jeder kennt, kurz erklärt. Die Regeln dazu stehen im Standard; welche
englischen Begriffe welchen deutschen entsprechen, regelt Standard 12.

| Begriff | Bedeutung |
|---|---|
| `AGENTS.md` | werkzeugübergreifender Einstieg für KI-Agenten im Wurzelverzeichnis eines Repos |
| ADR | Architecture Decision Record: eine Entscheidung mit Kontext, Alternativen und Begründung, eine Datei je Entscheidung (Standard 3.5) |
| Agent Skills | offener Standard für Anleitungen an KI-Agenten, ein Ordner mit `SKILL.md` je Skill; von vielen KI-Werkzeugen gelesen |
| Akzeptanzkriterien | Aufzählung in einer Story, was der Anforderungssteller beobachtet, wenn sie fertig ist; jedes Akzeptanzkriterium trägt eine Kennung `AC-n`, ist die Einheit, die getestet wird, und nennt die Requirements, die es verfeinern, oder ist eine offene Frage (Standard 3.3, ADR-0041) |
| Akzeptanztest | Testfall der Teststufe `acceptance`, gegen eine Umgebung; belegt ein Akzeptanzkriterium für `validated`, nie im Gate (Standard 8.1) |
| Altbestand | übernommene alte Doku unter `docs/legacy/`, bis sie überführt ist (Standard 10) |
| arc42 | verbreitete Gliederung für Architekturdoku in zwölf Kapiteln; docspine folgt ihr (ADR-0007) |
| Beleg | Pfad, der zeigt, wo etwas umgesetzt oder nachgewiesen ist (Feld `evidence`) |
| Benutzerabnahmetest | Abnahmetest, in dem die Person urteilt, die das System nutzen wird; manuell, mit Protokoll, das die Spalte „Abnahme“ verlinkt (acceptance ADR-0022, US-0044) |
| Durchführung | nach ISTQB, unabhängig von der Teststufe: wie ein Testergebnis zustande kam, automatisiert oder manuell; Feld `execution` am Testergebnis, manuell nur auf Stufe `acceptance` (Standard 8.1, US-0051) |
| EARS | Easy Approach to Requirements Syntax: wenige Satzmuster (WHEN, WHILE, IF … THEN, WHERE), mit denen ein Requirement eindeutig und prüfbar wird (Standard 3.4) |
| Epic, Story, Requirement | die Beschreibungshierarchie: Thema, Bedürfnis eines Nutzers, prüfbare Einzelaussage (Standard 3.2 bis 3.4) |
| Fingerabdruck | Prüfsumme über den Text eines Akzeptanzkriteriums (`criterion_hash`); ein Urteil der Abnahme gilt nur für den Text, dessen Fingerabdruck es trägt (Standard 3.3, US-0045) |
| Frontmatter | YAML-Block zwischen `---` am Anfang einer Markdown-Datei mit ID, Status und Beziehungen |
| Generierter Bereich | markierter Abschnitt in einer Datei, den `render` schreibt und `check` vergleicht; nie von Hand ändern ([Konzept](08-concepts/generierte-bereiche.md)) |
| Hohler Test | Test, der die Requirement-ID im Namen trägt, aber nicht prüft, was das Requirement fordert (Verdikt „hohl“, Standard 8.3) |
| hub | der Kern der Familie spine: Modell, Vertrag und Checker, an dem die Speichen angemeldet sind; ein Name, auch im deutschen Text nicht übersetzt (ADR-0040) |
| JUnit-XML | Format für Testberichte, das fast jedes Test-Framework schreiben kann; daraus liest die Prüfung die Testergebnisse ([Konzept](08-concepts/nachweis.md)) |
| Kaltstart | Ein Agent ohne Skills und Vorwissen bekommt nur Repo und Aufgabe; belegt, dass die Regeln in normalen Dateien stehen (US-0011) |
| Konfidenz | wie sicher eine Aussage über den Ist-Stand ist: `verified`, `unverified`, `aspirational`, `contradicted` (Standard 7) |
| Nachweis | Beleg, dass ein Requirement erfüllt ist: ein bestandener Test oder ein Beleg von Hand (Standard 8) |
| Profil | `.docspine/PROFILE.md`: die Werte eines Projekts und seine begründeten Abweichungen vom Standard (Standard 2.3) |
| Prüfwerkzeug | `docspine.pyz`: prüft die Doku (`check`), erzeugt generierte Bereiche (`render`) und mehr ([Bausteine](05-building-blocks/kommandozeile.md)) |
| Risiko, Security-Risiko, technische Schuld | Einträge in Kapitel 11 mit ID `R-`, `SEC-` oder `TD-`, eine Datei je Eintrag; Stories nennen sie in `addresses` (Standard 3.8) |
| Speiche | Modul der Familie, das selbstständig arbeitet und nach seinem Manifest in den hub schreibt: specification, implementation, security, acceptance, discovery (ADR-0038, ADR-0047) |
| Testbedingung | nach ISTQB: ein prüfbarer Aspekt der Testbasis; das, was ein Requirement einem Akzeptanzkriterium hinzufügt ([Konzept](08-concepts/nachweis.md)) |
| Teststrategie | Konzept in Kapitel 8 eines Projekts: welche Teststufen es gibt, womit sie laufen und welche im Gate zählen (Standard 8.1) |
| Teststufe | nach ISTQB: Komponente, Integration, System, Abnahme; Feld `level` am Testergebnis, hängt vom Testobjekt ab, nicht vom Werkzeug ([Konzept](08-concepts/nachweis.md)) |
| Verbindlichkeit | wie bindend ein Requirement ist: `MUST` (bindend), `SHOULD` (empfohlen), `WILL` (erklärte Absicht) (Standard 3.4) |
| Verfeinern | ein Requirement verfeinert ein Akzeptanzkriterium, wenn es eine Regel, eine Zahl oder eine Grenze hinzufügt; das Kriterium nennt es (ADR-0041) |
| Zweig `dist` | Git-Zweig, der nur die ausgelieferten Dateien enthält; daraus installieren Projekte ([Verteilung](07-deployment.md)) |
