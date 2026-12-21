<img src="assets/docspine.svg" alt="" width="96">

# docspine

docspine ist eine Familie von Werkzeugen, mit denen KI-Agenten selbstständig an Software
arbeiten, ohne dass der Mensch die Kontrolle abgibt: Jedes Ergebnis lässt sich nachprüfen und
auf seinen Ursprung zurückführen. Das Rückgrat ist die Dokumentation im Repo, von der Vision
bis zum Nachweis, verbunden über feste IDs und von einem Prüfwerkzeug kontrolliert. Jede KI und
jeder Mensch kann sie allein aus dem Repo aufgreifen; an ein KI-Werkzeug gebunden ist nichts.

Ausgelegt ist docspine für eine Person oder ein kleines Team bis etwa fünf Personen.

Technisch heißt docspine kurz spine: Im Projekt liegt alles unter `.spine/`, das Prüfwerkzeug
ist `.spine/spine.pyz`, die Skills heißen `spine-*`.

## Wie es funktioniert

Ein Rad. In der Mitte sitzt die **Nabe**, englisch und im ganzen Repo **hub** genannt: das
angepasste [arc42](https://arc42.org) mit der Kette aus IDs, Verweisen und Status. Außen laufen die **Speichen**, die Module für einzelne Aufgaben:
spezifizieren, bauen, absichern, abnehmen, Bestehendes beschreiben. Jede Speiche arbeitet
selbstständig und trägt ihre Ergebnisse an einem festen Platz im hub ein.

```mermaid
flowchart LR
    V[Vision] --> E[Epic] --> S[Story<br/>mit Akzeptanzkriterien]
    S --> R[Requirement]
    R --> A[Entscheidung<br/>ADR]
    R --> C[Code]
    A --> C
    C --> N[Nachweis<br/>Test]
    N -. belegt .-> R
```

Der **Checker** (`spine.pyz check`) ist die Prüflehre: Er stellt sicher, dass kein Glied der
Kette reißt, etwa ein Requirement ohne Story, ein Verweis ins Leere oder ein „umgesetzt“
ohne grünen Test. Was als umgesetzt gilt, entscheidet er, nicht ein Modell. Läuft er im Build
mit, ist die Doku so verbindlich wie der Code.

## Module

| Modul | Wofür | Skills | Reifegrad |
|---|---|---|---|
| [hub](hub/README.md) | Standard, Checker, Projekt einrichten, übernehmen, aktualisieren | `spine-init`, `spine-adopt`, `spine-update` | im Einsatz |
| [specification](specification/README.md) | aus einem Bedarf prüfbare Stories und Requirements machen, entscheiden, Ideen erproben | `spine-spec-require`, `spine-spec-decide`, `spine-spec-impact`, `spine-spec-explore` | im Einsatz |
| [implementation](implementation/README.md) | an Build und Tests anbinden, bauen, Nachweis prüfen | `spine-build-connect`, `spine-build-code`, `spine-build-prove` | im Einsatz |
| [security](security/README.md) | Security-Tests eigener, autorisierter Anwendungen als Befund-Kette | `spine-sec-run`, `spine-sec-enum`, `spine-sec-scan`, `spine-sec-verify`, `spine-sec-triage`, `spine-sec-report` | im Ausbau |
| [acceptance](acceptance/README.md) | Akzeptanztests aus den Kriterien ableiten, Läufe einordnen, Benutzerabnahme führen | `spine-accept-derive`, `spine-accept-triage`, `spine-accept-transfer`, `spine-accept-guide` | nutzbar |
| [discovery](discovery/README.md) | ein bestehendes, gewachsenes System nach docspine beschreiben | `spine-discover` | in Erprobung |

- **im Einsatz:** in eigenen Projekten täglich genutzt.
- **nutzbar:** fertig und nachgewiesen, aber noch wenig im Alltag erprobt.
- **im Ausbau:** die Grundlage steht, weitere Stories sind offen.
- **in Erprobung:** wird gerade an einem echten System erprobt und kann sich noch ändern.

## Schnellstart

Im Verzeichnis des Projekts ausführen:

```
curl -fsSL https://github.com/flaechsig/docspine/archive/refs/heads/dist.tar.gz | tar -xz --strip-components=1 && python3 .spine/spine.pyz modules
```

Danach Claude Code (oder einen anderen Agenten) im Projekt starten und aufrufen:

- `/spine-init` für ein neues Projekt,
- `/spine-adopt` für ein Projekt, das schon Code oder Doku hat und nach docspine weitergeführt
  werden soll,
- `/spine-discover` für ein gewachsenes System, das erst beschrieben werden soll (discovery
  einschalten, siehe unten).

`spine-init` und `spine-adopt` fragen, welche Module das Projekt nutzt. Für den ersten
Durchlauf, von der Installation bis zum ersten geprüften Requirement, etwa 30 Minuten
einplanen. Mehr dazu im [README des hub](hub/README.md).

**Module wählen:** Welche Module eingerichtet sind, steht im Profil `.spine/PROFILE.md` unter
`modules`, zum Beispiel `modules: [specification, implementation, security]`. Ohne das Feld
sind es specification und implementation. Nach einer Änderung `python3 .spine/spine.pyz modules`
ausführen; das richtet die Skills der genannten Module ein und entfernt die der übrigen.

**Aktualisieren:** dieselbe `curl`-Zeile erneut ausführen, danach `/spine-update`.

**Voraussetzungen:** Git und Python 3.9 oder neuer; für die Installation `curl` und `tar`
(unter Linux, macOS und Windows 10/11 vorhanden). Einzelne Module brauchen mehr, etwa security
Docker für die Scanner; das steht im README des Moduls.

### Eine Version für alle

docspine wird als Ganzes ausgeliefert: Eine Installation bringt den hub und alle Module in einer
gemeinsamen Version nach `.spine/`. Das Profil wählt nur aus, welche davon für den Agenten
eingerichtet sind. So passen die Module immer zueinander, und ein Projekt hat genau eine
Versionsnummer (`python3 .spine/spine.pyz version`). Ausgeliefert wird nur, wenn vorher die
Tests und Beispielfälle aller Module grün sind.

## Arbeiten mit Branches

So arbeiten wir in diesem Repo, und so schlagen es die Skills in den Projekten vor. Die
Arbeitsweise ist noch in Bewegung; was sich bewährt, wandert in die Regeln der Arbeitsweise
([METHOD.md](specification/standard/en/METHOD.md), im Projekt `.spine/specification/METHOD.md`).

- **Jede Änderung auf einem eigenen Branch:** `spec/…` für Spezifikation, `feat/…` für den Bau,
  `fix/…` für Fehler, `docs/…` für reine Doku, `explore/…` für eine Idee, die erst gemessen wird.
  Nach `main` kommt nur ein Merge mit `--no-ff`, und nur, wenn alles grün ist.
- **Spezifizieren, freigeben und bauen sind getrennte Commits.** Eine Story wird spezifiziert,
  der Mensch gibt sie in einem eigenen Commit frei (Status `planned`), erst dann wird gebaut.
  So ist in der Historie sichtbar, wer was entschieden hat.
- **IDs werden erst auf `main` endgültig.** Vergeben zwei Branches dieselbe Nummer, löst
  `spine.pyz renumber ALT NEU` das auf und zieht alle Verweise mit.
- **Worktrees für parallele Aufgaben.** Wer an mehreren Dingen im selben Repo arbeitet, Mensch
  oder Agent, legt je Aufgabe einen Worktree an: `spine.pyz worktree add feat/…` legt ihn unter
  `.worktree/feat-…` im Repo an, das in `.gitignore` steht. Ein Branch kann nur in einem Worktree
  ausgecheckt sein; nach dem Merge räumt `spine.pyz worktree remove feat/…` ihn samt Branch auf. `next-id` zählt die IDs aller Worktrees mit, so vergeben
  parallele Sitzungen keine Nummer doppelt.

## Mitentwickeln

Jedes Modul ist ein eigenes docspine-Projekt im Unterordner und dokumentiert sich selbst nach
docspine, mit eigener Vision, eigenen Stories und eigenen IDs. Einstieg für Agenten ist die
`AGENTS.md` des Moduls, für Menschen dessen `docs/README.md`. Dort steht auch, welche Prüfungen
vor einem Commit laufen; das Prüfwerkzeug kommt immer aus `hub/cli`, nicht aus einer
installierten Kopie.

Skills sind englisch, die Doku deutsch. Jeder Skill wird über Beispielfälle mit drei Läufen je
Fall nachgewiesen. Die Beispielfälle mit ihren Beispielprojekten liegen nur im privaten Repo, in
dem docspine entwickelt wird; hier stehen ihre Ergebnisse (`evals/req-results.json`).

## Herkunft

docspine, secspine und accspine waren früher eigene Repos. Entwickelt werden sie heute
gemeinsam in einem privaten Monorepo, in das alle drei mit ihrer Historie gezogen sind (hub
ADR-0049). Dieses Repo war das von docspine und führt es fort: `main` zeigt je Version die
Quellen, ohne die Beispielfälle der Skills; `dist` ist die Auslieferung, jede Version mit einem
Tag `spine/v…`. Die Geschichte bis docspine 0.23 steht davor. secspine und accspine sind
eingefroren.

## Lizenz

[0BSD](LICENSE): Jeder darf docspine ohne Bedingungen nutzen, kopieren, ändern und weitergeben.
docspine baut auf fremder Arbeit auf, Dank und Lizenzen in
[ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md).
