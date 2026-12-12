# AGENTS.md

Einstieg für KI-Agenten in die Speiche implementation der spine-Familie.

## Was das hier ist

Bauen und Nachweisen nach spine: das Projekt an Build und Tests anbinden (`spine-build-connect`,
mit den Integrationen unter `integrations/`), freigegebene Requirements bauen
(`spine-build-code`) und den Nachweis prüfen (`spine-build-prove`). Spezifizieren gehört zur Speiche
specification (`../specification`), Modell, Vertrag und Prüfwerkzeug zum hub (`../hub`).
Die Arbeitsweise (`METHOD.md`) liegt bis zum Umbau der Auslieferung noch in specification.

## Regeln für Änderungen

- Sprache aller Dokumente: Deutsch. Ordner, Dateinamen und Frontmatter: Englisch.
- Jede Änderung auf einem eigenen Branch, die Freigabe zum Bau als eigener Commit (METHOD 3.4).
- Vor jedem Commit prüfen:
  ```
  python3 tests/run_tests.py                       # Tests, schreibt tests/req-results.json (REQ-0094)
  python3 evals/run_evals.py grade                 # Beispielfälle bewerten, schreibt evals/req-results.json
  PYTHONPATH=../hub/cli python3 -m docspine render
  PYTHONPATH=../hub/cli python3 -m docspine check  # muss "OK" melden
  ```
- Ausgeliefert wird die Speiche zusammen mit dem hub (`../hub/cli/build.py`).
