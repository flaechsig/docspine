# Nachweis über Testergebnisse

**Problem.** Ob ein Requirement umgesetzt ist, soll nicht von einer Behauptung abhängen,
sondern von einem Test, der läuft (ADR-0005, Standard 8).

**Lösung.** Testergebnisse sind die einzige Schnittstelle zwischen Projekt und
Prüfwerkzeug (ADR-0013). spine bindet keine Test-Frameworks ein, sondern liest
Ergebnisse in zwei Formen:

| Form | Woher | Wie die ID zugeordnet wird |
|---|---|---|
| JUnit-XML-Bericht | fast jedes Test-Framework schreibt ihn | `REQ-NNNN` im Namen des Testfalls (ADR-0018) |
| `req-results.json` | eigenes Skript, wenn es keine JUnit-Berichte gibt | ein Eintrag je Requirement und Test |

_(confidence: verified — cli/docspine/project.py, REQ-0029, REQ-0030, REQ-0038)_

**Der hub selbst** nutzt die zweite Form: Die Tests in `cli/tests/` tragen ihre
Requirements mit dem Dekorator `@req`, und `cli/run_tests.py` schreibt daraus
`cli/req-results.json`. _(confidence: verified — cli/run_tests.py, cli/tests/support.py)_

**Ohne Tests.** Ein Requirement, das sich nicht automatisch testen lässt, belegt man von
Hand mit `evidence` und `verification` (Standard 8.1). Wer nur die Doku prüfen will,
lässt mit `--without-tests` die Fehler 8 bis 10 weg. _(confidence: verified —
cli/docspine/check.py, REQ-0032, REQ-0033)_

## Kriterien, Requirements und Teststufen (ADR-0041)

**Problem.** Ein Akzeptanzkriterium, das schon prüfbar ist, brauchte bisher ein Requirement,
das es nur wiederholt; im Haushaltsbuch 44 Stück. Außerdem sah die Prüfung einem Test nicht an,
ob er im Build lief oder gegen eine Umgebung.

**Lösung.** Das Akzeptanzkriterium ist die Einheit, die getestet wird; ein Requirement
verfeinert es um eine Testbedingung. Jedes Ergebnis trägt seine Teststufe. Die Begriffe kommen
aus ISTQB (CTFL 4.0), als Vokabular, nicht als Prozess:

| ISTQB | spine |
|---|---|
| Testbasis | Story mit Akzeptanzkriterien, Requirements, ADRs |
| Testbedingung | was ein Requirement dem Kriterium hinzufügt: Regel, Zahl, Grenze |
| Testfall mit Rückverfolgung | Testname mit `US-NNNN AC-n` oder `REQ-NNNN` |
| Teststufe | `level` am Ergebnis: `component`, `integration`, `system`, `acceptance` |
| Teststrategie | ein Konzept in Kapitel 8 des Projekts: Stufen, Werkzeuge, was im Gate zählt |
| Endekriterium | das Gate: `check` meldet OK |
| Verifizierung | Story `verified`: jedes Kriterium im Gate belegt |
| Validierung | Story `validated`: jedes Kriterium in der Abnahme belegt |
| Statisches Testen | `check` und die Freigabe der Spezifikation als Review |

Für den Checker zählen zwei Grenzen: `acceptance` gegen alle anderen Stufen, und ob ein
Kriterium mindestens einmal auf Stufe `system` belegt ist (siehe unten). Die feineren
Stufen beschreiben, was getestet wird, nicht wo: Ein Test, der die ganze Anwendung über ihre
Oberfläche bedient, ist ein Systemtest, auch wenn er im Build läuft. Den abgeleiteten Status je
Kriterium schreibt `render` in die Story; ohne Testergebnisse lässt es diese Übersicht stehen,
damit `check --without-tests` sie nicht als veraltet meldet. _(confidence: verified —
cli/docspine/check.py, cli/docspine/render.py, REQ-0137 bis REQ-0143)_

## Akzeptanzkriterien auf Stufe System (ADR-0043)

**Problem.** In der Abnahme des Haushaltsbuchs fehlten Funktionen in der Oberfläche, obwohl das
Gate grün war: Die Tests belegten die Dienste dahinter, nicht das, was die Person bedient.

**Lösung.** Ein Kriterium ist im Gate nur belegt, wenn es selbst oder ein Requirement, das es
verfeinert, einen grünen Test auf Stufe `system` hat. JUnit-Berichte tragen keine Stufe; das
Profil ordnet Tests mit `test_levels` per Muster zu: bei JUnit auf den Klassennamen, in einer
`req-results.json` auf das Feld `test`, wenn das Ergebnis keine eigene Stufe nennt (US-0054;
unter `acceptance/runs/` gilt das nicht). `criterion_level` senkt die Stufe,
wo ein Systemtest keinen Sinn hat, mit Begründung unter den Abweichungen. Fehlt der Systemtest,
zeigt die Story ⚠️ ohne Systemtest, und die Prüfung meldet Fehler 34 mit diesem Grund.
_(confidence: verified — cli/docspine/check.py, cli/docspine/project.py, REQ-0155 bis REQ-0157, REQ-0160)_

**Teststufen im hub.** `cli/run_tests.py` schreibt die Stufe an jedes Ergebnis. Ein Test, der
ein ganzes Projekt in einem temporären Ordner aufbaut und den Checker darauf laufen lässt
(`support.ProjectTest`), ist ein Systemtest; ebenso ein Test, der die Kommandozeile aufruft
oder die Auslieferung baut und liest (`support.level`). Alle übrigen sind Komponententests.
Die Beispielfälle unter `evals/` spielen einen Skill an einem ganzen Projekt durch und sind
Systemtests. _(confidence: verified — cli/run_tests.py, evals/run_evals.py)_

## Durchführung und Protokoll der Abnahme (US-0051, US-0044)

**Problem.** Bei der manuellen Abnahme des Haushaltsbuchs trugen die Urteile die Stufe
`acceptance`; dass sie manuell waren, ließ sich nur am Pfad im Feld `test` erraten, und den Weg
zum Protokoll musste man selbst finden. Kommen automatisierte Abnahmetests hinzu, hat ein
Kriterium auf derselben Stufe Ergebnisse beider Arten.

**Lösung.** Stufe (was getestet wird) und Durchführung (wie) sind nach ISTQB unabhängig und
bekommen je ein Feld: `execution` ist `automated` (ohne Feld) oder `manual`, in
`req-results.json` als Feld, in JUnit-Berichten als Property des Testfalls oder seiner Suite.
Manuell ist nur auf Stufe `acceptance` erlaubt; sonst meldet die Prüfung
`manual-below-acceptance` (Fehler 36), denn im Gate zählen nur Tests, die im Build laufen
(ADR-0043). Die Zelle „Abnahme“ nennt die Durchführung als Wort (`✅ belegt · manuell`, `·
automatisiert`, `· manuell + automatisiert`; bei Rot die Art, die rot ist) und verlinkt das
Protokoll des Ergebnisses, das sie bestimmt: ein rotes, sonst das neueste manuelle Urteil, sonst
den neuesten automatisierten Lauf. Steht die Umgebung vor dem Pfad (`<Umgebung>: <Pfad>`,
acceptance ADR-0022), wird nur der Pfad verlinkt. Nennt `test` keine Datei im Projekt, bleibt
die Zelle ohne Link.

**Was „neuest“ heißt.** Das Datum (`JJJJ-MM-TT`) im Dateinamen des Protokolls, bei gleichem oder
fehlendem Datum das später gelesene Ergebnis. Die Reihenfolge in der Datei allein trägt nicht:
acceptance sortiert `acceptance/runs/req-results.json` nach Umgebung, Story und Kriterium, nicht
nach Zeit, und ersetzt je Kriterium und Umgebung ältere Urteile. Ein Datum vorn im Namen
entspricht der Ablage, die acceptance ADR-0022 als Beispiel zeigt (`2026-10-12-retest-3.docx`); die
Änderungszeit einer Datei taugt nicht, weil Git sie beim Auschecken neu setzt.
_(confidence: verified — cli/docspine/project.py, cli/docspine/check.py, cli/docspine/render.py)_

## Urteil und Text des Kriteriums (US-0045)

**Problem.** Im Haushaltsbuch wurden nach einem Nachtest zwei Akzeptanzkriterien unter ihrer
alten ID inhaltlich geändert. Die Urteile der Abnahme galten danach scheinbar für den neuen Text;
erst ein Abgleich von Hand fand es. Der Standard verlangt für einen neuen Inhalt eine neue ID
(Standard 3.3), die Prüfung sah den Verstoß aber nicht.

**Lösung.** Jedes Urteil trägt den Fingerabdruck des Textes, für den es gegeben wurde
(`criterion_hash`). Der hub legt fest, wie er entsteht, und gibt ihn mit `query story` je
Kriterium aus; acceptance schreibt ihn beim Übertragen an jedes Urteil und rechnet nicht selbst.
Fingerabdruck: die ersten 16 Hex-Ziffern von SHA-256 über den Text als UTF-8, ohne ID, ohne
„Verfeinert durch“ und ohne die Zellen, die `render` schreibt, `\|` als `|`, Unicode NFC, jede
Folge von Leerraum ein Leerzeichen, keins an den Enden. Passt der Fingerabdruck eines Ergebnisses
auf Stufe `acceptance` nicht zum heutigen Text, belegt es nichts: Die Zelle „Abnahme“ zeigt
`⚠️ Text geändert`, außer ein gültiges Ergebnis ist rot. Ein neuer Fehler entsteht nicht; ist die
Story `validated`, meldet `validated-without-acceptance` (Fehler 26) den Rückfall. Ergebnisse ohne
Fingerabdruck zählen wie bisher. Ist nur die Formulierung korrigiert, schreibt acceptance nach
Zustimmung der Person den neuen Fingerabdruck an die Urteile (`uat-rehash`).

**Nur manuelle Urteile.** Automatisierte Abnahmeläufe schreiben keinen Fingerabdruck. Ein Lauf
weiß nicht, aus welchem Text sein Testfall abgeleitet wurde; nähme er den heutigen, bestätigte
jeder neue Lauf einen geänderten Text, ohne dass ihn jemand gelesen hat. Richtig wäre der
Fingerabdruck beim Ableiten im Testfall (`spine-accept-derive`); das ist offen.
_(confidence: verified — cli/docspine/criteria.py, cli/docspine/check.py, ../acceptance/cli/accspine/uat.py)_
