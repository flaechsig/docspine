# discovery

discovery ist die Speiche von [docspine](../README.md) für bestehende, gewachsene Systeme: Sie
beschreibt den heutigen Stand eines Systems nach docspine, von oben nach unten, Epic für Epic,
über viele Sitzungen. Am Code ändert sie nichts.

discovery ist **in Erprobung**: Sie wird gerade an einem echten System erprobt und kann sich
noch ändern.

## Wofür

Wer ein System übernimmt, modernisiert, ablösen will oder das Wissen darüber sichern muss,
braucht zuerst eine Beschreibung dessen, was da ist. discovery leitet sie aus Code und
vorhandener Doku ab und lässt sie von den Menschen bestätigen, die das System kennen: Fachbereich,
Betrieb, Entwicklung. Am Ende liegt eine Doku nach docspine vor, in der sich nach und nach jede
Story bis auf Akzeptanzkriterien, Requirements und vorhandene Tests herunterbrechen lässt, und
das Projekt kann mit [specification](../specification/README.md) und
[implementation](../implementation/README.md) weiterarbeiten.

Gegenüber `spine-adopt` (im [hub](../hub/README.md)): adopt zieht vorhandene Doku in die Form von
docspine um; discovery beschreibt ein System, dessen Wissen vor allem im Code und in Köpfen steckt.

## Skills

| Skill | Wann |
|---|---|
| `/spine-discover` | ein bestehendes System beschreiben oder die Beschreibung fortsetzen; jede Sitzung beginnt mit dem Stand und einem Vorschlag für den nächsten Schritt |

Ein Skill führt durch den ganzen Ablauf. Den Stand hält die **Karte** `discovery/map.md` im
beschriebenen Projekt; das Werkzeug `.spine/discovery/discovery.py` rechnet daraus den
Fortschritt, die Zuordnung von Code zu Epics und was der Abschluss überträgt. „Fortschritt“
lässt sich jederzeit abfragen.

## Ablauf

Die Schritte, wie der Skill sie zählt. Grün markiert sind die Stellen, an denen eine Gruppe
bestätigt, die das System kennt (eine Rolle wie Fachbereich oder Betrieb, nie ein Name).

```mermaid
flowchart TD
    A["0 Einrichten (falls nötig)<br/>1 Karte anlegen oder öffnen"] --> B[2 Anlass festhalten]
    B --> C[3 nächsten Schritt vorschlagen]
    C --> D[4 vorhandene Doku sichten]
    D --> G["5–10 Grundriss<br/>Vision, Randbedingungen, Kontext,<br/>Bausteine, Glossar, Qualität"]
    G --> Q[11 gesammelte Fragen<br/>je Gruppe]:::gruppe
    Q --> E1[12 Epics vorschlagen] --> E2[13 Epic bestätigen]:::gruppe
    E2 --> S1[14 Stories beschreiben] --> S2[15 Stories bestätigen]:::gruppe
    S2 --> S3[16 einschätzen<br/>bewährt / hinterfragt]
    S3 --> T1[17 Tiefenbohrung<br/>Kriterien, Requirements,<br/>Tests, Lücken] --> T2[18 Bohrung bestätigen]:::gruppe
    T2 --> T3[19 Übergabe<br/>an implementation]
    T3 -- nächste Bohrung --> T1
    T3 -- nächstes Epic --> S1
    E2 -. auf Wunsch .-> K[20 Code zuordnen]
    K -. auf Wunsch .-> Z[21 Abschluss<br/>Karte auflösen]

    classDef gruppe fill:#dcfce7,stroke:#22c55e
```

- **Einrichten bis Anlass (0–2):** Hat das Projekt noch kein docspine, richtet discovery es ein
  (nur die Sprache, keine Vision). Der Anlass sagt, warum das System beschrieben wird:
  Übernahme, Modernisierung, Ablösung, Wissenssicherung.
- **Doku sichten und Grundriss (4–10):** Aus vorhandener Doku und Code leitet discovery die Außensicht und den
  inneren Aufbau ab, je Abschnitt als Entwurf mit Fundstellen. Was der Code nicht verrät, wird
  als Frage für die zuständige Gruppe gesammelt (11), statt geraten.
- **Epics und Stories (12–16):** Epics werden vorgeschlagen und von ihrer Gruppe bestätigt,
  dann ihre Stories beschrieben, bestätigt und eingeschätzt. Eine beschriebene Story bleibt
  `open` und hat noch keine Kriterien.
- **Tiefenbohrung (17–19):** Eine Story nach der anderen wird bis auf Akzeptanzkriterien und
  Requirements heruntergebrochen; vorhandene Tests werden zugeordnet, Lücken benannt. Nach der
  Bestätigung bereitet discovery die Übergabe an implementation vor, schreibt aber keinen Code
  und keinen Test. Freigeben tut der Mensch mit `spine-spec-require`.
- **Code zuordnen und Abschluss (20–21), auf Wunsch:** Der Code wird den Epics zugeordnet; was keinem gehört,
  wird mit Grund festgehalten. Der Abschluss überträgt, was nur die Karte weiß, in die Doku und
  entfernt die Karte.

Die Reihenfolge ist ein Vorschlag: Der Skill schlägt jeweils den nächsten Schritt vor, die
Person kann ein anderes Epic oder eine andere Story wählen.

## Zustände einer Story

```mermaid
stateDiagram-v2
    [*] --> observed: 14 beschrieben
    observed --> confirmed: 15 von der Gruppe bestätigt
    confirmed --> drilled: 17 gebohrt
    drilled --> accepted: 18 Bohrung bestätigt
    accepted --> [*]: 19 Übergabe, Freigabe durch den Menschen
```

Das Feld heißt `discovery` und steht neben dem Status der Story, den discovery nie ändert.
Dazu kommt die Einschätzung `assessment: proven | questioned` (bewährt, hinterfragt) mit Grund.

**Funde unterwegs:** Zugangsdaten im Klartext und technische Schuld hält discovery als Risiko
unter `docs/11-risks/` fest, aber nur, wenn die Person zustimmt, und nie mit dem Wert eines
Geheimnisses. Behoben wird nichts.

## Einschalten

`discovery` im Profil unter `modules` eintragen, zum Beispiel
`modules: [specification, implementation, discovery]`, dann `python3 .spine/spine.pyz modules`.
Installation: [Schnellstart](../README.md#schnellstart). Danach `/spine-discover` aufrufen; in
einem Projekt ohne docspine richtet der Skill es selbst ein.

## Erprobung

Neben den Beispielfällen wird discovery an einem echten, nicht öffentlichen System erprobt; zurück kommt nur eine anonymisierte Rückmeldung je Sitzung. Erprobt wird an
Gates: nach der Außensicht, am Ende des Grundrisses und nach dem Beschreiben der Epics.

## Voraussetzungen

Was der hub braucht (Git, Python 3.9 oder neuer). Das Werkzeug nutzt nur die
Standardbibliothek.

## Weiter

- [docs/README.md](docs/README.md): die Doku von discovery
- [docs/08-concepts/karte.md](docs/08-concepts/karte.md): die Karte und ihr Format
- [AGENTS.md](AGENTS.md): Einstieg für Agenten, Prüfungen vor dem Commit, Erprobung
