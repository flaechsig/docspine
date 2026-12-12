# AGENTS.md

Einstieg für KI-Agenten in die Speiche specification der spine-Familie.

## Was das hier ist

Die Arbeitsweise mit der Doku nach spine: spezifizieren (`spine-spec-require`), entscheiden
(`spine-spec-decide`) und die Wirkung auf die Architektur prüfen (`spine-spec-impact`). Die Regeln
der Arbeitsweise stehen in `standard/en/METHOD.md`; Modell, Vertrag und Prüfwerkzeug gehören
zum hub (`../hub`), Bauen und Nachweisen zur Speiche implementation (`../implementation`).

## Regeln für Änderungen

- Sprache aller Dokumente: Deutsch. Ordner, Dateinamen und Frontmatter: Englisch.
- Jede Änderung auf einem eigenen Branch, die Freigabe zum Bau als eigener Commit (METHOD 3.4).
- Vor jedem Commit prüfen:
  ```
  python3 evals/run_evals.py grade                 # Beispielfälle bewerten, schreibt evals/req-results.json
  PYTHONPATH=../hub/cli python3 -m docspine render
  PYTHONPATH=../hub/cli python3 -m docspine check  # muss "OK" melden
  ```
- Ausgeliefert wird die Speiche zusammen mit dem hub (`../hub/cli/build.py`).
