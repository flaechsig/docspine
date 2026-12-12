# AGENTS.md

Einstieg für KI-Agenten in dieses Repo.

## Was das hier ist

acceptance, die Speiche für Abnahme der spine-Familie, prüft, ob ein Produkt hält, was seine Stories versprechen: Es leitet
aus den Akzeptanzkriterien der Stories stabile Akzeptanztests ab, führt sie gegen eine Umgebung aus
und ordnet rote Läufe ein. Fehler im Produkt werden im Projekt behoben, Lücken in der
Spezifikation nach Freigabe in der Doku geschlossen (Speiche specification). Bis 0.5 hieß sie
accspine (ADR-0021).

Stand: Prüfwerkzeug (`cli/`), Skills zum Ableiten, Einordnen, Übertragen und für den geführten
Benutzerabnahmetest (`skills/spine-accept-guide/`, ADR-0022) mit der Vorlage des Protokolls
(`templates/protocol.docx`). Die Vorlage wird in Word oder LibreOffice bearbeitet, nicht im Code;
ihre Platzhalter beschreibt `cli/accspine/docx.py`.

## Dokumentation (spine)

Dieses Modul dokumentiert sich nach spine.

- `docs/README.md`: wie mit der Doku gearbeitet wird
- `.spine/STANDARD.md`: die Regeln
- `.spine/PROFILE.md`: Projektwerte und Abweichungen
- `docs/01-goals/README.md`: Übersicht aller Epics und Stories mit Status
- `docs/09-decisions/`: Entscheidungen (ADRs)

Sprache aller Dokumente: Deutsch. Ordner, Dateinamen und Frontmatter: Englisch. Jede Änderung
auf einem eigenen Branch (`spec/…`, `feat/…`, `fix/…`, `docs/…`), Merge nach `main` mit
`--no-ff`.

Vor jedem Commit, spätestens vor dem Merge, in dieser Reihenfolge prüfen:

```
python3 cli/run_tests.py                          # Tests, schreibt cli/ und evals/req-results.json
PYTHONPATH=../hub/cli python3 -m docspine render
PYTHONPATH=../hub/cli python3 -m docspine check   # muss "OK" melden
```

Das Prüfwerkzeug kommt aus dem hub (`../hub/cli`), nicht als installierte Kopie.

Das Prüfwerkzeug liegt unter `cli/accspine/` (Python, nur Standardbibliothek, ADR-0008) und wird
mit `PYTHONPATH=cli python3 -m accspine <befehl>` aufgerufen.

Auslieferung (hub ADR-0044): acceptance hat keine eigene Auslieferung, keinen eigenen Zweig und
keine eigene Version; `../hub/cli/build.py` liefert es mit spine aus und ruft dafür `module_tree`
in `cli/build.py` (`.spine/acceptance/` mit Prüfwerkzeug, Skills und `spoke.yaml`). Im Projekt
eingerichtet wird acceptance, wenn das Profil es unter `modules` nennt. Zum Erproben: `python3
../hub/cli/build.py install <projekt>`, dann `acceptance` in `modules` und `.spine/spine.pyz
modules`. Wer Ausgeliefertes ändert, ergänzt das `CHANGELOG.md` des hub.

Die Skills liegen unter `skills/` und werden nach ADR-0013 über Beispielfälle unter `evals/`
nachgewiesen. Wie ein Nachweislauf geht (vorbereiten, Subagenten in der Sitzung, bewerten),
steht in `evals/README.md`. Wer einen Skill oder einen Fall ändert, lässt den Nachweis neu laufen.
