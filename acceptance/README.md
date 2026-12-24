# acceptance

acceptance ist die Speiche von [docspine](../README.md) für die Abnahme: Sie prüft, ob ein
Produkt hält, was seine Stories versprechen. Aus den Akzeptanzkriterien leitet sie stabile
Akzeptanztests ab, führt sie gegen eine Umgebung aus, ordnet rote Läufe ein und führt durch
eine Benutzerabnahme. Bis Version 0.5 hieß sie accspine.

## Wofür

acceptance schließt den Kreis von der Spezifikation über das Produkt zurück zur Spezifikation.
Schon beim Ableiten eines Tests zeigt sich, ob ein Kriterium abnehmbar ist: Fehlt eine
Vorbedingung, ist die Rolle unklar, ist nur der Gutfall beschrieben, lässt sich das Ergebnis von
außen nicht beobachten? Jeder rote Lauf wird so eingeordnet, dass er entweder einen Fehler im
Produkt benennt oder eine Lücke in der Spezifikation.

Unit- und Integrationstests ersetzt acceptance nicht; Requirements werden weiter dort
nachgewiesen (Speiche [implementation](../implementation/README.md)), und Akzeptanztests setzen
oder entziehen kein `verified`.

## Skills

| Skill | Wann |
|---|---|
| `/spine-accept-derive` | Akzeptanztests für eine Story ableiten: ein Testfall je Kriterium, fachliche Schlüsselwörter, Technik nur im Adapter; ein Kriterium, das sich nicht übersetzen lässt, wird als Lücke gemeldet statt geraten |
| `/spine-accept-triage` | ein Lauf ist rot: je rotem Kriterium genau eine Einordnung vorschlagen (Fehler im Produkt, im Test oder in der Umgebung), mit Beleg; geschrieben wird erst nach Zustimmung |
| `/spine-accept-transfer` | eingeordnete Läufe in die Doku übertragen: bereitet Aufrufe von `spine-build-prove` oder `spine-spec-require` vor, dauerhafte Probleme werden ein vorgeschlagenes Risiko |
| `/spine-accept-guide` | eine Benutzerabnahme führen: Umgebung nach Checkliste prüfen, Protokoll aus der Vorlage erzeugen, das ausgefüllte Protokoll einlesen, Befunde einordnen und Stories nach Zustimmung auf `validated` setzen |

```mermaid
flowchart LR
    S[Story<br/>Kriterien] --> D[derive<br/>Testfälle]
    D -- Lücke --> S
    D --> L[Lauf gegen<br/>Umgebung]
    L -- rot --> T[triage<br/>einordnen]
    T --> X[transfer]
    X -- Fehler im Produkt --> P[im Projekt beheben]
    X -- Lücke in der Spezifikation --> S
    S --> G[guide<br/>Benutzerabnahme] --> V[Story validated]
```

## Einschalten

`acceptance` im Profil unter `modules` eintragen, zum Beispiel
`modules: [specification, implementation, acceptance]`, dann `python3 .spine/spine.pyz modules`.
Installation: [Schnellstart](../README.md#schnellstart).

## Wie es arbeitet

- **Ein Testfall je Kriterium**, benannt `US-NNNN AC-n: …`, einmal abgeleitet und versioniert im
  Repo. Er ändert sich nur, wenn sich sein Kriterium ändert.
- **Schichten:** Der Testfall spricht fachlich; URLs, Selektoren und Treiberaufrufe stehen nur im
  Adapter. Ändert sich die Technik, ändert sich der Adapter, nicht der Testfall.
- **Jeder Lauf nennt Version und Umgebung**, die er geprüft hat.
- **Nichts ändert die Doku ohne Zustimmung:** Einordnung und Übertragung schlagen vor, der
  Mensch entscheidet.
- **Integrationen:** je Testwerkzeug in [integrations/](integrations/README.md), bisher
  [Robot Framework mit Browser](integrations/robot-browser.md); dazu die Checkliste für die
  Umgebung einer Benutzerabnahme. Das Protokoll der Benutzerabnahme ist ein Word-Dokument aus
  `templates/protocol.docx`.
- **Urteile ohne Word-Dokument:** Ein Werkzeug, das der Person die Kriterien zeigt und je
  Kriterium ein Urteil sammelt (etwa ein Board), übergibt die Urteile als JSON an
  `python3 .spine/acceptance/acceptance.pyz uat-record --input <datei|->`. acceptance schreibt
  daraus ein Protokoll in Markdown unter `acceptance/protocols/` und überträgt die Urteile nach
  denselben Regeln wie beim Word-Protokoll. Jedes Urteil trägt den Fingerabdruck des Textes, den
  die Person sah (aus `query story`); hat sich der Text seitdem geändert, wird nichts geschrieben.
  Das Urteil aus dem Rundgang über die ganze Story steht im Feld `story_verdict` (Urteil und
  Notiz); dann darf die Liste der Kriterien leer sein.
  `uat-record` setzt keinen Status und committet nicht; `validated` setzt danach
  `python3 .spine/spine.pyz decide validate US-NNNN`, wenn die Story nach den Abnahmearten ihrer
  Kriterien abgenommen ist. Was dafür noch fehlt, nennt `query story` in `validation_missing`.

## Voraussetzungen

Was der hub braucht (Git, Python 3.9 oder neuer), dazu das Testwerkzeug der Integration, etwa
Robot Framework mit Browser und Node.js, und eine Umgebung, gegen die getestet wird.

## Weiter

- [docs/README.md](docs/README.md): die Doku von acceptance
- [AGENTS.md](AGENTS.md): Einstieg für Agenten und Prüfungen vor dem Commit
- [integrations/](integrations/README.md): Testwerkzeuge und Checklisten
