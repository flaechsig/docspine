# implementation

implementation ist die Speiche von [docspine](../README.md) für den Weg von einer freigegebenen
Story zu Code mit ehrlichem Nachweis: Sie bindet das Projekt an Build und Tests an, baut, was
freigegeben ist, und prüft, ob die Tests wirklich belegen, was sie belegen sollen.

## Wofür

Ein Requirement gilt in docspine erst als umgesetzt, wenn ein Test mit seiner ID im Build grün
ist und der Checker das sieht. implementation stellt diese Verbindung her und hält sie ehrlich:
Ein Test, der nur Teile prüft oder ins Leere läuft, wird benannt, nicht übergangen.
Spezifiziert wird vorher mit [specification](../specification/README.md).

## Skills

| Skill | Wann |
|---|---|
| `/spine-build-connect` | vor dem ersten Build oder Test, nach `spine-adopt`: erkennt die Werkzeugkette, wendet die passende Integration Schritt für Schritt an und prüft das Ergebnis; ersetzt ein vorhandenes eigenes Gate |
| `/spine-build-code` | für eine freigegebene Story oder ein Requirement: plant zuerst die Tests, schreibt Code und Test, setzt den Status, wenn der Test grün ist; hält an und gibt zurück, wenn das Requirement oder die Architektur eine Lücke hat |
| `/spine-build-prove` | wenn der Check rot ist oder Zweifel am Nachweis bestehen: erklärt die Fehler, und prüft, ob der Test jedes umgesetzten Requirements jede Bedingung seiner Aussage wirklich ausübt (voll, teilweise, hohl) |

`spine-build-code` ändert nie Requirements, Kriterien, Entscheidungen oder Kapitel; findet es
eine Lücke, geht sie an specification zurück. `spine-build-prove` prüft und berichtet, schreibt
aber keine Tests.

## Einschalten

implementation ist eingeschaltet, wenn das Profil es unter `modules` nennt, oder wenn das Feld
fehlt (dann gelten specification und implementation). Installation:
[Schnellstart](../README.md#schnellstart).

## Wie es arbeitet

- **Freigabe zuerst:** Gebaut wird nur, was freigegeben ist (Status `planned`). Die Freigabe
  ist ein eigener Commit vor dem ersten Code.
- **Test trägt die ID:** Jeder Test nennt das Kriterium oder Requirement, das er belegt
  (`US-NNNN AC-n: …`, `REQ-NNNN: …`). Das Build schreibt die Ergebnisse, der Checker liest sie
  und meldet, was ohne grünen Test als umgesetzt gilt.
- **Status setzt der Bau:** Ist der Test grün, wird das Requirement `implemented`, die Story
  `verified`, sobald alle ihre Kriterien nachgewiesen sind.
- **Integrationen:** Wie eine Werkzeugkette den Vertrag erfüllt, steht je Kette in
  [integrations/](integrations/README.md), bisher
  [Maven mit JUnit 5](integrations/maven-junit5.md). Eine Integration kommt erst dazu, wenn sie
  an einem echten Projekt ausprobiert ist.

## Voraussetzungen

Was der hub braucht (Git, Python 3.9 oder neuer), dazu die Werkzeugkette des Projekts, etwa
Maven und ein JDK.

## Weiter

- [docs/README.md](docs/README.md): die Doku von implementation
- [AGENTS.md](AGENTS.md): Einstieg für Agenten und Prüfungen vor dem Commit
- [integrations/](integrations/README.md): die Werkzeugketten und wie man eine ergänzt
