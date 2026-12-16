# AGENTS.md

Einstieg für KI-Agenten in dieses Repo.

## Was das hier ist

Der hub von spine: ein Dokumentationsstandard mit Prüfwerkzeug und Skills. Das Modul enthält
die Quelle des Standards und dokumentiert sich selbst danach.

## Wo was steht

- `docs/README.md`: Aufbau, Arbeitsweise und zugrunde liegende Standards
- `.spine/PROFILE.md`: Projektwerte und Abweichungen vom Standard
- `docs/01-goals/README.md`: Übersicht aller Epics und Stories mit Status
- `docs/01-goals/`: Vision, Epics, Stories, Requirements
- `.spine/STANDARD.md`: die Regeln, die für diese Doku gelten (englisch)
- `docs/09-decisions/`: Entscheidungen (ADRs), warum die Regeln so sind
- `standard/en/`: die Quellen dessen, was spine ausliefert (`STANDARD.md`,
  `README.md`), nur auf Englisch. `.spine/STANDARD.md` ist eine unveränderte Kopie,
  `docs/README.md` eine deutsche Übersetzung nach der Begriffstabelle in Abschnitt 12.

## Regeln für Änderungen

- Sprache aller Dokumente: Deutsch. Ordner, Dateinamen und Frontmatter: Englisch.
- IDs (`ADR-NNNN`, `US-NNNN`, `REQ-NNNN`, `E-<NAME>`) sind unveränderlich.
- Ein ADR auf `proposed` darf geändert werden, ab `accepted` nur noch abgelöst. Solange nichts
  auf ihn verweist, darf er zur Korrektur auf `proposed` zurück, mit der Zeile
  `Korrigiert am JJJJ-MM-TT: …` unter „Konsequenzen“; erneut annehmen tut die Person
  (STANDARD 3.5).
- Jede Änderung auf einem eigenen Branch (`docs/…`, `feat/…`, `fix/…`), Merge nach
  `main` mit `--no-ff`.
- Vor jedem Commit prüfen:
  ```
  python3 cli/run_tests.py                          # Tests, schreibt cli/req-results.json
  python3 evals/run_evals.py grade                  # Beispielfälle bewerten (evals/README.md)
  PYTHONPATH=cli python3 -m docspine render --complete  # generierte Bereiche erneuern; die Tests liefen alle
  PYTHONPATH=cli python3 -m docspine check          # muss "OK" melden
  ```
- `cli/`: die CLI in Python (nur Standardbibliothek, PyYAML eingepackt unter
  `cli/docspine/_vendor/`). `python3 cli/build.py` baut `cli/dist/spine.pyz`.
- `skills/`: die Quellen der Skills (englisch), die der hub ausliefert.
- `python3 cli/build.py dist` lässt zuerst Tests und Beispielfälle aller Module laufen
  (`CHECKS` in `cli/build.py`, nach den AGENTS.md der Module) und schreibt nur, wenn alles grün
  ist, den Zweig `dist`: hub und alle Speichen in einer Version, nur die Dateien, die ein
  Projekt bekommt, an ihren Zielpfaden (ADR-0044). Projekte installieren und aktualisieren
  daraus; welche Speichen sie nutzen, steht unter `modules` in ihrem Profil. Im selben Lauf
  schreibt es den Zweig `public`: die eingecheckten Quellen ohne Beispielfälle, Proben und
  `.idea/`, deren Tests es vorher dort laufen lässt. `dist` und `public` werden in
  `flaechsig/docspine` veröffentlicht; das Monorepo bleibt privat in `flaechsig/spine`
  (ADR-0049, [Verteilung](docs/07-deployment.md)).
- `python3 cli/build.py install <projekt>` schreibt den Stand der Arbeitskopie in ein
  Projekt und richtet dessen Speichen ein, um ihn dort vor einem Release zu erproben (etwa
  eine Migration).
