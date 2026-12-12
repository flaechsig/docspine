# Ziele und Anforderungen

<!-- generated:status -->
| | Anzahl |
|---|---|
| Stories | ⚪ offen 7 · 🟡 in Arbeit 5 · ✅ verifiziert 10 |
| Requirements | umgesetzt 12 · abgelöst 3 |
| [Entscheidungen](../09-decisions/) | vorgeschlagen 4 · angenommen 8 |

## [E-BACKBONE](epics/E-BACKBONE.md) — Befund-Kette und Prüfwerkzeug

Status: ✅ verifiziert

| Story | Titel | Status |
|---|---|---|
| [US-0001](stories/US-0001.md) | Befund mit fester ID und Lebenszyklus | ✅ verifiziert |
| [US-0002](stories/US-0002.md) | Prüfwerkzeug prüft und erzeugt den Bericht | ✅ verifiziert |
| [US-0019](stories/US-0019.md) | security spricht Englisch, schreibt in der Projektsprache | ✅ verifiziert |
| [US-0020](stories/US-0020.md) | Kommandozeile, die nichts Unerwartetes tut | ✅ verifiziert |
| [US-0022](stories/US-0022.md) | Befundnummern über alle Arbeitskopien | ✅ verifiziert |

## [E-BERICHT](epics/E-BERICHT.md) — Bericht und Risiko

Status: 🟡 in Arbeit

| Story | Titel | Status |
|---|---|---|
| [US-0008](stories/US-0008.md) | Bericht mit Risiko-Einordnung erzeugen | ✅ verifiziert |
| [US-0009](stories/US-0009.md) | Bericht exportieren und teilen | ⚪ offen |
| [US-0016](stories/US-0016.md) | Übertragen der Funde nach Kapitel 11 nachweisen | ✅ verifiziert |
| [US-0017](stories/US-0017.md) | Am hub angemeldet schreiben | ✅ verifiziert |

## [E-FLOTTE](epics/E-FLOTTE.md) — Scanner-Flotte dirigieren

Status: 🟡 in Arbeit

| Story | Titel | Status |
|---|---|---|
| [US-0003](stories/US-0003.md) | Scanner passend zum Stack wählen | 🟡 in Arbeit |
| [US-0004](stories/US-0004.md) | Fehlende Scanner als Container fahren | ⚪ offen |
| [US-0013](stories/US-0013.md) | Ports permissiv scannen (naabu) | ⚪ offen |
| [US-0021](stories/US-0021.md) | Nur erfundene Daten in Tests und Historie | ⚪ offen |

## [E-INSTALL](epics/E-INSTALL.md) — Installation und Anbindung

Status: 🟡 in Arbeit

| Story | Titel | Status |
|---|---|---|
| [US-0006](stories/US-0006.md) | secspine in eine Anwendung installieren | ⚪ offen |
| [US-0007](stories/US-0007.md) | secspine aktualisieren | 🟡 in Arbeit |
| [US-0012](stories/US-0012.md) | Eigenständig, mit optionaler Doku-Anbindung | 🟡 in Arbeit |
| [US-0018](stories/US-0018.md) | Nachweise im eigenen Modul | ✅ verifiziert |

## [E-NACHTLAUF](epics/E-NACHTLAUF.md) — Automatisierte Läufe

Status: ⚪ offen

| Story | Titel | Status |
|---|---|---|
| [US-0010](stories/US-0010.md) | Nächtlicher Scan-Lauf | ⚪ offen |
| [US-0011](stories/US-0011.md) | Anbindung an eine CI | ⚪ offen |

## [E-PHASEN](epics/E-PHASEN.md) — Phasen-Skills

Status: 🟡 in Arbeit

| Story | Titel | Status |
|---|---|---|
| [US-0005](stories/US-0005.md) | Phasen-Skills von Enumeration bis Bericht | 🟡 in Arbeit |
| [US-0014](stories/US-0014.md) | Standardlauf bis zur Dokumentations-Frage | 🟡 in Arbeit |
| [US-0015](stories/US-0015.md) | Offene Lücken nicht veröffentlichen | ✅ verifiziert |

## Offene Fragen

- [01-goals/stories/US-0021.md](stories/US-0021.md): AC-2: UNKNOWN — offene Frage: Woran erkennt eine Prüfung echte Daten, ohne sie zu kennen, etwa an Mustern wie einer IBAN mit gültiger Prüfziffer, und wie unterscheidet sie erfundene Testdaten, die ebenfalls gültig sein müssen?
- [01-goals/stories/US-0021.md](stories/US-0021.md): AC-3: UNKNOWN — offene Frage: Welche Stellen werden geprüft: Testdaten und Tests im Arbeitsstand, die Umgebung der Abnahme, die ganze Git-Historie?
- [01-goals/stories/US-0021.md](stories/US-0021.md): AC-4: UNKNOWN — offene Frage: Wer räumt die Historie auf, wenn echte Daten gefunden werden, und was meldet secspine dann, etwa einen Befund mit Maßnahme?
- [01-goals/stories/US-0021.md](stories/US-0021.md): AC-5: UNKNOWN — offene Frage: Gehört die Erkennung zur Scanner-Flotte (etwa als Ebene neben Secrets) oder in ein anderes Epic?

## Offene Entscheidungen

- [ADR-0001](../09-decisions/ADR-0001.md) — Arbeitsweise — Branch je Testrunde, feste IDs, erzeugter Bericht
- [ADR-0002](../09-decisions/ADR-0002.md) — Prüfwerkzeug nur mit der Python-Standardbibliothek
- [ADR-0003](../09-decisions/ADR-0003.md) — Scanner dirigieren statt selbst bauen
- [ADR-0004](../09-decisions/ADR-0004.md) — Eigenständig, Doku-Anbindung optional

## Widersprüche

_keine_

## Kapitel ohne Inhalt

- 03-context
- 04-strategy
- 05-building-blocks
- 06-runtime
- 07-deployment
- 08-concepts
- 10-quality
- 11-risks
- 12-glossary

## Teilweise gefüllte Kapitel

_keine_
<!-- /generated -->
