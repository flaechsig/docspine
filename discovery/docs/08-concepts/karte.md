# Die Karte

**Problem.** discovery läuft über viele Sitzungen mit Pausen und wechselnden Personen. Der Stand
darf nicht im Gedächtnis eines Agenten oder einer Person liegen (E-KARTE), und ein Werkzeug soll
ihn später auswerten können, etwa für den Fortschritt oder die Zuordnung von Code.

**Lösung.** Der Stand liegt in einer Datei im beschriebenen Projekt: `discovery/map.md`, im
Ordner `discovery/` neben `docs/` (US-0022, REQ-0001). Sie gehört nicht zur Doku nach docspine;
die Prüfung von docspine liest sie nicht, und der Abschluss (E-ABSCHLUSS) entfernt sie wieder.
Angelegt und fortgeschrieben wird sie mit dem Skill `spine-discover`.

Die Karte ist Markdown mit einem YAML-Kopf für Werkzeuge; darunter steht ein kurzer Text für
Menschen in der Projektsprache. Die Felder des Kopfs sind englisch:

| Feld | Inhalt |
|---|---|
| `created` | Datum der Anlage (ISO) |
| `occasion` | leer, bis die Person den Anlass nennt; dann `kind` (einer von `takeover` Übernahme, `modernisation` Modernisierung, `replacement` Ablösung, `knowledge` Wissenssicherung, `other` eigener Anlass) und `words`, ein Satz in den Worten der Person (US-0001, REQ-0002) |
| `epics` | die Epics des beschriebenen Systems, je Eintrag `id` und `state`; anfangs leer. Die Werte von `state` kommen mit den Stories von E-BESCHREIBEN und E-BOHREN |
| `questions` | gesammelte offene Fragen: `text`, `group` (eine Rolle), `step` (Schritt des Grundrisses); erst ab der ersten Frage |
| `outline_done` | die erledigten Schritte des Grundrisses, in fester Reihenfolge: `occasion`, `existing-documentation`, `vision`, `constraints`, `context`, `building-blocks`, `glossary`, `quality-requirements` |
| `last_step` | `date` und `description` der letzten Änderung der Karte (REQ-0003) |
| `documents` | erst nach der Sichtung der vorhandenen Doku: je gesichtetem Dokument `path`, `topic` (Thema in der Projektsprache) und `currency` (`current` aktuell, `partly-outdated` teils veraltet, `outdated` veraltet, `unclear` unklar) (US-0002, REQ-0005) |
| `excluded` | erst nach der Sichtung: die Pfade, die die Person von der Sichtung ausgenommen hat, Ordner mit `/` am Ende; sie werden auch später nicht gelesen (REQ-0005) |
| `code` | je Epic-Eintrag, erst nach der Zuordnung: die bestätigten Pfadmuster seines Codes (US-0023, REQ-0013) |
| `unassigned` | erst, wenn Code als ohne Epic festgehalten ist: je Eintrag `path` (Pfadmuster) und `reason` (Grund in den Worten der Person) (REQ-0014) |

Beispiel nach der ersten Sitzung (erfundenes System):

```yaml
---
created: 2026-10-13
occasion:
  kind: takeover
  words: "Wir übernehmen den Werkstattplaner vom bisherigen Dienstleister und betreiben ihn ab Januar selbst."
epics: []
outline_done: [occasion]
last_step:
  date: 2026-10-13
  description: Karte angelegt, Anlass festgehalten
---
```

**Ablauf einer Sitzung.** Ist das Projekt noch nicht nach spine eingerichtet (kein Profil),
richtet `spine-discover` es zuerst selbst ein: Gefragt wird nur nach der Sprache; angelegt werden
das Profil, die übersetzte README unter `docs/` und `docs/01-goals/vision.md` als Platzhalter mit
einer offenen Frage, damit die Prüfung OK meldet. Liefert spine die README schon in der
Projektsprache (`.spine/README.de.md`), kopiert er sie, statt zu übersetzen. Das Profil schreibt
er zuletzt und eine zu übersetzende README in Teilen: Bricht die Einrichtung ab, fehlt das Profil, und die nächste Sitzung richtet
erneut ein; eine abgeschnittene README mit der Kopfzeile von spine schreibt sie dabei neu. Eine Vision wird dabei nicht entworfen; sie ist
ein späterer Schritt des Grundrisses (US-0030). Fehlt die Karte, legt `spine-discover` sie an, leer bis auf das Datum.
Gibt es sie, wird sie nie überschrieben; zuerst zeigt der Skill ihren Stand: Anlass, Epics mit
Stand, erledigte Schritte und wann zuletzt woran gearbeitet wurde (US-0026). Fehlt der Anlass,
fragt er danach, bevor etwas anderes geschieht. Dann schlägt er einen nächsten Schritt mit kurzer
Begründung vor; solange es keine Epics gibt, den ersten nicht erledigten Schritt des Grundrisses
(REQ-0004). Die Person kann einen anderen wählen. Jede Änderung der Karte schreibt `last_step`
fort; eine Sitzung ohne Änderung lässt die Karte unverändert.

**Vorhandene Doku sichten** (US-0002). Nimmt die Person diesen Schritt an, listet der Skill die
Dokumente im Repo nur nach Namen und Pfad (ohne Javadoc und Kommentare im Code, ohne Code, Build
und die Dateien von spine) und fragt, was ausgenommen werden soll, bevor er etwas öffnet. Dann
liest er den Rest, ordnet jedes Dokument nach Aktualität ein und nennt, woran er das festmacht:
Datum der letzten Änderung in Git, Datum oder Version im Text, vor allem der Abgleich mit dem
Code. Erst wenn die Person die Einordnung bestätigt oder korrigiert hat, steht sie in der Karte;
danach schlägt er den nächsten Schritt vor.

**Vision, Randbedingungen, Kontext** (US-0003 bis US-0005). Diese drei Schritte gehen gleich:
Der Skill entwirft das Ergebnis zuerst selbst aus den gesichteten Dokumenten (nie aus
ausgeschlossenen), dem Code, dem Build und der Konfiguration und nennt zu jeder Aussage die
Quelle. Mit dem Entwurf stellt er in einer Runde wenige gezielte Fragen zu dem, was sich nicht
ableiten lässt; was offen bleibt, wird als offene Frage geschrieben. Erst nach Bestätigung schreibt
er `docs/01-goals/vision.md`, `docs/02-constraints.md` oder `docs/03-context.md`. Gibt es die
Datei schon (außer dem Platzhalter der Vision), zeigt er sie und ändert sie nur mit Zustimmung.
Die Vision beschreibt, wofür das System heute da ist, nicht was es werden soll. Bei den
Randbedingungen gilt der Build, wo die Doku ihm widerspricht; der Widerspruch wird gezeigt. Im
Kontext erscheinen Nachbarn, die nur die Doku nennt, als „im Code nicht gefunden“ und nur auf
Bestätigung. Zugangsdaten aus der Konfiguration stehen nie in einer Datei oder Nachricht
(REQ-0006); Hostnamen dürfen stehen.

**Konfidenz** (US-0031). Im Entwurf trägt jede Aussage ihre Quelle und ihre Konfidenz: geprüft am
Code, nur übernommen (aus Doku oder von der Person) oder widersprüchlich. In den Kapiteln 2, 3 und
5 stehen sie in der Datei nach STANDARD 7 (`_(confidence: verified — <Datei>)_`), in Tabellen in
einer Spalte Konfidenz.

**Bausteine, Glossar, Qualitätsanforderungen** (US-0006 bis US-0008) gehen denselben Weg. Bausteine
nur auf oberster Ebene, je Baustein eine Datei; Code ohne Baustein wird gezeigt. Das Glossar
schlägt höchstens 30 Begriffe vor, die Person legt bei mehreren Namen den gültigen fest, schon
korrigierte Namen werden übernommen. Qualitätsanforderungen werden Requirements mit
`category: quality` (höchstens 10 im Entwurf), `proposed` und `unverified`, außer die Person hat
einen Nachweis; ein Wert aus der Konfiguration ist eine Einstellung, keine Anforderung, bis die
Person es anders sagt.

**Gesammelte Fragen** (US-0025, REQ-0007). Was ein Schritt offen lässt, steht als offene Frage im
Dokument und zusätzlich in der Karte unter `questions`, mit Gruppe (eine Rolle) und Schritt. Auf
Wunsch listet der Skill die Fragen einer Gruppe; Antworten arbeitet er nach Bestätigung ins
Dokument ein und streicht die Frage aus der Sammlung.

**Fortschritt** (US-0024). Auf Nachfrage zeigt der Skill in jedem Schritt, was erreicht ist und
was fehlt: erledigte Schritte des Grundrisses, Epics und Stories je Stand, Einschätzungen, je Epic
Gruppe, Stories und offene Fragen; Widersprüche zwischen Karte und Dateien nennt er, ohne sie zu
beheben. Zu Beginn jeder Sitzung steht im Stand der Karte eine Zeile mit den Stories je Stand. Die
Zahlen rechnet das Werkzeug aus der Karte und den Dateien, nicht der Agent; die Karte bleibt dabei
unverändert.

**Code zuordnen** (US-0023). Auf Wunsch schlägt der Skill je Epic Pfadmuster vor, aus den
Fundstellen seiner Stories und den Bausteinen. Nach Bestätigung stehen sie als `code` beim Epic,
und das Werkzeug berechnet über die Dateien in Git, ohne Doku, Karte, die Dateien von spine und
ausgeschlossene Pfade, welcher Code zu keinem Epic gehört (nach Ordnern gezählt) und welches Epic
keinen Code findet. Code ohne Epic hält die Person einem Epic zu oder mit Grund unter
`unassigned` fest; so unterscheidet der Abschluss Unangesehenes von bewusst Ausgelassenem.

**Abschluss** (E-ABSCHLUSS). Auf Wunsch zeigt der Skill, was nur die Karte kennt, und überträgt
es nach Bestätigung in die Doku: Epics ohne Stories bekommen eine offene Frage mit ihrer Gruppe,
Code ohne Epic kommt in den Baustein, dessen Pfad ihn umfasst, sonst in den Baustein „Ohne Epic“
(REQ-0015), gesammelte Fragen stehen mit ihrer Gruppe in ihrem Dokument, der Anlass als
Abschnitt in der Vision. Das Hinterfragte übergibt er mit den Aufrufen für specification, ohne zu
schreiben. Erst mit ausdrücklicher Zustimmung entfernt er den Ordner `discovery/`; die Felder von
discovery an Epics und Stories bleiben, und ein späterer Start erkennt daran den Abschluss und
legt eine neue Karte nur auf Wunsch an.

**Werkzeug.** `.spine/discovery/discovery.py` mit den Befehlen `progress`, `assign` und `close` liest nur
und gibt JSON aus; es braucht nur die Standardbibliothek und liest YAML mit dem Leser von spine
(`.spine/spine.pyz`). Gerechnet wird auf Pfaden, nie auf Sprachelementen des Codes. Eine Story, ein Epic
oder ein Baustein, dessen Kopf sich nicht lesen lässt, hält es nicht an: `progress` und `close`
nennen die Datei mit dem Fehler unter `unreadable` und zählen den Rest (US-0037).

**Ausbaustufe.** Der Skill richtet bei Bedarf ein, legt die Karte an, hält den Anlass fest, zeigt
den Stand, schlägt vor, sichtet die vorhandene Doku, erhebt den ganzen Grundriss und sammelt
offene Fragen, beschreibt Epics und Stories, bohrt Stories an bis zu ihrer Übergabe, zeigt den
Fortschritt, ordnet Code den Epics zu und schließt discovery ab. Er ändert kein vorhandenes
Dokument ohne Zustimmung und nichts an Code, Tests, Build oder Konfiguration, und er committet
nicht: Karte, Einrichtung und Ergebnisse prüft und committet die Person.

**Nachweis.** Die Beispielfälle unter `evals/spine-discover/` spielen den Skill an einem
erfundenen Werkstattplaner durch, je Fall drei Läufe; `evals/run_evals.py grade` schreibt
`evals/req-results.json` (Teststufe `system`).
