# AGENTS.md

Einstieg für KI-Agenten in dieses Repo.

## Was das hier ist

discovery, die Speiche der spine-Familie für die Beschreibung bestehender Systeme: Sie
beschreibt den heutigen Stand eines gewachsenen Systems nach docspine, von oben nach unten,
Epic für Epic, in schmalen Tiefenbohrungen.

Stand: sechste Ausbaustufe. Der Skill `spine-discover` (`skills/spine-discover/`) richtet ein
Projekt ohne spine bei Bedarf ein, legt die Karte `discovery/map.md` im beschriebenen Projekt an,
hält den Anlass fest, zeigt den Stand, schlägt den nächsten Schritt vor, sichtet die
vorhandene Doku, erhebt den ganzen Grundriss (Vision bis Qualitätsanforderungen), sammelt
offene Fragen je Gruppe, schlägt Epics vor, lässt sie bestätigen, beschreibt ihre Stories,
schätzt sie ein und hält Zugangsdaten im Klartext und technische Schuld als Risiko fest
(Konzept: `docs/08-concepts/karte.md`). Das Werkzeug `tool/discovery.py` berechnet aus
Karte und Dateien den Fortschritt, die Zuordnung von Code zu Epics und was der Abschluss überträgt.

## Aufbau

- `skills/`: die Skills (englisch), nachgewiesen über Beispielfälle unter `evals/`
- `evals/`: Fälle, Basisprojekt `basen/werkstatt/` und `run_evals.py`, das den Runner der Nabe
  (`../hub/evals/`) auf diese Fälle richtet; wie ein Nachweislauf geht, steht in
  `evals/README.md`
- `tool/discovery.py`: das Werkzeug (nur Standardbibliothek, liest die Karte mit dem
  YAML-Leser von spine); `tools/build.py` legt es mit dem Skill aus, wie die Auslieferung es soll
- `spoke.yaml`: was discovery dem hub hinzufügt und wo es schreibt (hub ADR-0034, ADR-0036)
- `docs/`: die Doku dieses Moduls nach spine

Auslieferung: discovery kommt mit der einen Auslieferung von docspine (`../hub/cli/build.py`,
hub ADR-0047) und ist eingerichtet, wo das Profil `discovery` unter `modules` nennt. Die
Beispielfälle richten den Skill selbst in jeder Arbeitskopie ein.

## Dokumentation (spine)

Dieses Modul dokumentiert sich nach spine.

- `docs/README.md`: wie mit der Doku gearbeitet wird
- `.spine/STANDARD.md`: die Regeln
- `.spine/PROFILE.md`: Projektwerte und Abweichungen
- `docs/01-goals/vision.md`: die Vision
- `docs/08-concepts/karte.md`: die Karte und ihr Format

Sprache aller Dokumente: Deutsch. Ordner, Dateinamen und Frontmatter: Englisch. Jede Änderung
auf einem eigenen Branch (`spec/…`, `feat/…`, `fix/…`, `docs/…`), Merge nach `main` mit
`--no-ff`.

Vor jedem Commit prüfen:

```
python3 evals/run_evals.py grade                  # Beispielfälle bewerten, schreibt evals/req-results.json
PYTHONPATH=../hub/cli python3 -m docspine render
PYTHONPATH=../hub/cli python3 -m docspine check   # muss "OK" melden
```

Das Prüfwerkzeug kommt aus dem hub (`../hub/cli`), nicht als installierte Kopie.

Wer einen Skill oder einen Fall ändert, lässt den Nachweis neu laufen (drei Läufe je Fall).

## Erprobung

Neben den Beispielfällen wird discovery an einem echten bestehenden System erprobt; zurück kommt
nur eine anonymisierte Rückmeldung. Erprobt wird an Gates, nicht nach jeder Story:

- Gate 1 nach US-0005 (Anlass, Doku, Vision, Randbedingungen, Kontext: die Außensicht)
- Gate 2 am Ende des Grundrisses (Bausteine, Glossar, Qualitätsanforderungen)
- Gate 3 nach E-BESCHREIBEN (Epics vorschlagen und bestätigen, Stories beschreiben, bestätigen
  und einschätzen)

Bis zum Gate bekommt jede Story ihren Beispielfall. Ab Gate 3 laufen am Gate nur die Fälle neu,
die die Änderungen berühren, mit mindestens einem gelungenen Lauf je Fall; dann folgen Paket,
Erprobung und Rückmeldung. Stories bleiben dabei `in-progress`, ihre Requirements `planned`.
Vor dem Abschluss von discovery laufen alle Fälle mit drei Läufen je Fall; erst dieser
Gesamtlauf schreibt `evals/req-results.json`, danach stehen die Stories auf `verified` und ihre
Requirements auf `implemented`.
