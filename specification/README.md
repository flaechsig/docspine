# specification

specification ist die Speiche von [docspine](../README.md), die aus einem Bedarf prüfbare Doku
macht: Stories mit Akzeptanzkriterien, Requirements, wo ein Kriterium eine genauere Regel
braucht, und Entscheidungen mit Begründung. Sie schreibt keinen Code; das Bauen übernimmt
[implementation](../implementation/README.md).

## Wofür

Damit ein Agent selbstständig bauen kann und das Ergebnis trotzdem nachprüfbar bleibt, muss
vorher feststehen, was gebaut wird und woran man sieht, dass es stimmt. specification hilft, das
im Gespräch mit dem Menschen festzuhalten, in der Kette, die der [hub](../hub/README.md) vorgibt.

## Skills

Welcher Skill welches Glied der Kette schreibt:

```mermaid
flowchart LR
    V[Vision] --> E[Epic] --> S[Story<br/>Akzeptanzkriterien] --> R[Requirement]
    R --> A[Entscheidung<br/>ADR]
    R --> C[Code] --> N[Nachweis]
    A --> C

    init([spine-init]):::hub -.-> V
    init -.-> E
    req([spine-spec-require]):::spec -.-> E
    req -.-> S
    req -.-> R
    imp([spine-spec-impact]):::spec -.-> K[Kapitel der Architektur]
    dec([spine-spec-decide]):::spec -.-> A
    code([spine-build-code]):::impl -.-> C
    prove([spine-build-prove]):::impl -.-> N

    classDef hub fill:#eee,stroke:#888
    classDef spec fill:#dbeafe,stroke:#3b82f6
    classDef impl fill:#dcfce7,stroke:#22c55e
```

| Skill | Was er tut |
|---|---|
| `/spine-spec-require` | macht aus einem Bedarf eine Story mit Akzeptanzkriterien, unter einem bestehenden oder neuen Epic; schreibt Requirements (EARS) nur dort, wo sie ein Kriterium verfeinern; gibt eine Story zum Bauen frei |
| `/spine-spec-impact` | prüft, was ein Requirement oder eine Änderung für die Architektur bedeutet, mit genau einem Urteil: schon abgedeckt, betrifft ein Kapitel, Entscheidung fällig, keine Wirkung |
| `/spine-spec-decide` | hält eine Entscheidung als ADR fest: Kontext schärfen, Optionen zeigen, der Mensch entscheidet; korrigiert oder löst ADRs ab |
| `/spine-spec-explore` | erprobt eine Idee, ohne sich festzulegen: Hypothese als Experiment (`EXP-NNNN`), Code auf einem Branch `explore/<thema>`, Messung und Urteil; nach `main` kommt nur das Experiment, eine bestätigte Idee wird eine Story |

Alle vier arbeiten im Dialog: Sie schlagen vor, der Mensch entscheidet, erst dann wird geschrieben.

**Keine Reihenfolge vorgegeben.** Man kann erst die ganze Spezifikation durcharbeiten und dann
in Schüben bauen, oder jede Story gleich nach ihrer Freigabe umsetzen. Ein Requirement kann eine
Entscheidung auslösen, eine Entscheidung neue Requirements. Fest ist nur, dass die Kette am Ende
hält; das prüft der Checker.

**Wo implementation andockt:** an der Freigabe. Eine Story wird mit `spine-spec-require`
freigegeben (Status `planned`, ihre Requirements mit), in einem eigenen Commit; erst dann baut
`spine-build-code` sie.

## Einschalten

specification ist eingeschaltet, wenn das Profil es unter `modules` nennt, oder wenn das Feld
fehlt (dann gelten specification und implementation). Installation:
[Schnellstart](../README.md#schnellstart).

## Wie es arbeitet

- **Story und Kriterium:** Das Akzeptanzkriterium ist die Einheit, die getestet wird.
- **Requirement nur zur Verfeinerung:** Es ergänzt eine Testbedingung, eine Regel, eine Zahl
  oder eine Grenze, die das Kriterium nicht nennt. Ein Kriterium, das so schon prüfbar ist,
  bekommt kein Requirement; eine bloße Wiederholung wird nicht geschrieben.
- **Status:** Eine Story geht von `open` über `planned` (freigegeben) und `in-progress` nach
  `verified`, wenn alle Kriterien im Build nachgewiesen sind; acceptance setzt sie nach der
  Abnahme auf `validated`. Requirements gehen von `proposed` über `planned` nach
  `implemented`.
- **Entscheidungen werden nie umgeschrieben**, nur abgelöst; der Checker zeigt, was auf eine
  abgelöste verweist.

Die Regeln der Arbeitsweise stehen im Projekt unter `.spine/specification/METHOD.md`
(englisch).

## Voraussetzungen

Nur, was der hub braucht: Git und Python 3.9 oder neuer.

## Weiter

- [docs/README.md](docs/README.md): die Doku von specification
- [AGENTS.md](AGENTS.md): Einstieg für Agenten und Prüfungen vor dem Commit
- [standard/en/METHOD.md](standard/en/METHOD.md): die Quelle der Arbeitsweise
