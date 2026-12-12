# AGENTS.md

Einstieg für KI-Agenten in dieses Repo.

## Was das hier ist

security, die Speiche für Sicherheit der spine-Familie, ist ein Werkzeugkasten für Security-Tests eigener, autorisierter Anwendungen.
Rückgrat ist die Befund-Kette: vom Verdacht über den Nachweis bis zur Maßnahme, verbunden
über feste IDs.

## Dokumentation (spine)

Dieses Modul dokumentiert sich nach spine.

- `docs/README.md`: wie mit der Doku gearbeitet wird
- `.spine/STANDARD.md`: die Regeln
- `.spine/PROFILE.md`: Projektwerte und Abweichungen
- `docs/01-goals/README.md`: Übersicht aller Epics und Stories mit Status

Das Prüfwerkzeug kommt aus dem hub (`../hub/cli`), nicht als installierte Kopie. Vor jedem
Commit, spätestens vor dem Merge, in dieser Reihenfolge prüfen:

```
python3 tools/run_tests.py                        # Tests, schreibt tools/req-results.json (REQ-0007)
python3 evals/run_evals.py grade                  # Beispielfälle bewerten (ADR-0010)
PYTHONPATH=../hub/cli python3 -m docspine render
PYTHONPATH=../hub/cli python3 -m docspine check   # muss "OK" melden
```

## Das Werkzeug selbst

Die Quellen dessen, was security ausliefert, liegen unter `tool/` (Standard, Prüfwerkzeug
`security.py`, Vorlage, Manifest) und `skills/spine-sec-*` (die Phasen-Skills). Im Projekt landen
sie unter `.spine/security/` und, wenn das Profil security unter `modules` nennt,
`.agents/skills/spine-sec-*` (ADR-0012, hub ADR-0044). security hat keine eigene Auslieferung,
keinen eigenen Zweig und keine eigene Version: `../hub/cli/build.py` liefert es mit spine aus
und ruft dafür `module_tree` in `tools/build.py`. Zum Erproben: `python3 ../hub/cli/build.py
install <projekt>`, dann `security` in `modules` des Profils und `.spine/spine.pyz modules`.
