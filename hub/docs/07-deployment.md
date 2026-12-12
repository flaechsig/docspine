# Verteilung

spine läuft nicht als Dienst. Es wird als Dateien in jedes Projekt kopiert und dort
mit Python ausgeführt.

## Was ein Projekt bekommt

| Pfad im Projekt | Quelle im Repo spine |
|---|---|
| `.spine/STANDARD.md` | `hub/standard/en/STANDARD.md` |
| `.spine/README.en.md` | `hub/standard/en/README.md` |
| `.spine/spine.pyz` | gebaut aus `hub/cli/docspine/` |
| `.spine/CHANGELOG.md`, `.spine/LICENSE` | `hub/CHANGELOG.md`, `hub/LICENSE` |
| `.agents/skills/spine-init`, `spine-adopt`, `spine-update` | `hub/skills/` |
| `.claude/skills` | symbolischer Link auf `../.agents/skills` |
| `.spine/specification/METHOD.md` | `specification/standard/en/METHOD.md` |
| `.spine/specification/skills/spine-spec-*` | `specification/skills/` |
| `.spine/implementation/skills/spine-build-*` | `implementation/skills/` |
| `.spine/implementation/skills/spine-build-connect/integrations/` | `implementation/integrations/` |
| `.spine/implementation/spoke.yaml` | `implementation/spoke.yaml` |
| `.spine/security/` (`security.py`, `STANDARD.md`, Vorlage, `skills/spine-sec-*`, `spoke.yaml`, `root/`) | `security/tool/`, `security/skills/` |
| `.spine/acceptance/` (`acceptance.pyz`, `skills/spine-accept-*` mit Integrationen, `spoke.yaml`) | `acceptance/cli/`, `acceptance/skills/`, `acceptance/integrations/` |
| `.spine/MANIFEST`, `.spine/<modul>/MANIFEST` | je Modul die Liste seiner ausgelieferten Dateien, beim Bauen erzeugt |

Das ist die eine Auslieferung: der hub und alle Speichen in einer Version (ADR-0044,
REQ-0159). Eingerichtet für den Agenten sind nur die Skills des hub und der Speichen, die das
Profil unter `modules` nennt: `spine.pyz modules` kopiert ihre Skills nach `.agents/skills/` und
ihr Manifest nach `.spine/spokes/<modul>.yaml` ([Speichen einrichten](05-building-blocks/speichen-einrichten.md)).
Die übrigen liegen ungenutzt unter `.spine/<modul>/`: So liegt alles, was ein Modul liefert,
in seinem eigenen Ordner mit seinem `MANIFEST`, und ein Skill steht nur dann im Kontext des
Agenten, wenn das Projekt die Speiche nutzt. `.spine/PROFILE.md` gehört dem Projekt; keine
Installation ändert es (ADR-0038, REQ-0117).
_(confidence: verified — cli/build.py, cli/docspine/modules.py)_

## Vom Repository zum Projekt

```mermaid
flowchart TD
    main[Zweig main]
    rel[Branch release/X]
    dist[(Zweig dist und Tag spine/vX)]
    pub[(Zweig public)]
    priv[GitHub flaechsig/spine, privat]
    gh[GitHub flaechsig/docspine, öffentlich]
    proj[Projekt]

    main --> rel
    rel -- Version in allen Quellen anheben --> main
    main -- build.py dist, wenn Tests und Evals aller Module grün --> dist
    main -- derselbe Lauf: Quellen ohne Beispielfälle --> pub
    main -- push mit ganzer Geschichte --> priv
    dist -- push --> gh
    pub -- push als main --> gh
    gh -- curl und tar, modules, dann spine-update --> proj
```

1. **Release vorbereiten:** Auf einem Branch `release/X` wird die Version in der ersten
   Zeile von Standard und README, im Prüfwerkzeug, in `cli/pyproject.toml`, in der
   Kopie `.spine/STANDARD.md` und in `docs/README.md` angehoben; der Abschnitt
   „Unreleased“ im Changelog bekommt die Versionsnummer.
2. **Ausliefern:** `python3 cli/build.py dist` lässt zuerst Tests und Beispielfälle aller
   Module laufen, wie ihre AGENTS.md sie nennen; ist eines rot, bricht es ab, bevor ein Commit
   entsteht. Dann schreibt es die Auslieferung von hub und allen Speichen als neuen Commit auf
   `dist`, ohne die Arbeitskopie anzufassen, und setzt den Tag `spine/vX` (ADR-0044). Andere
   Zweige und Tags, auch die früheren `dist-security` und `dist-acceptance`, bleiben
   unberührt. Es verweigert den Commit, wenn sich die Auslieferung geändert hat, die Version
   aber nicht, oder wenn der Tag schon existiert.
3. **Quellen für die Veröffentlichung:** Im selben Lauf schreibt `build.py dist` die
   eingecheckten Quellen auf den Zweig `public`, ohne die Beispielfälle (`evals/` jedes
   Moduls; nur die gespeicherten Ergebnisse `req-results.json` bleiben), die Proben
   (`acceptance/probe/`) und Einstellungen der IDE (`.idea/`). Je Version entsteht ein Commit,
   dessen einziger Vorgänger der vorige Commit von `public` ist; aus der Geschichte des
   Monorepos kommt nichts mit. Vorher laufen die Tests aller Module auch in diesen Quellen; ist
   einer rot, schreibt es nichts (ADR-0049, REQ-0175, REQ-0176). `check` ist nur im Monorepo
   ganz grün: Dort entsteht der Nachweis, den die Beispielfälle liefern.
4. **Veröffentlichen:** `dist`, `public` als `main` und der Tag gehen nach
   `github.com/flaechsig/docspine`, öffentlich:
   `git push docspine dist public:main spine/vX`. Ab dann installieren Projekte die neue
   Version, und `version` meldet sie spätestens einen Tag später. Das Monorepo mit ganzer
   Geschichte geht nach `github.com/flaechsig/spine`, privat:
   `git push origin main dist public --tags`.

Vor der ersten Veröffentlichung stehen die lokalen Zweige `dist` und `public` auf den Ständen
des alten docspine auf GitHub, `dist` auf dem Tag `doc/v0.23`, `public` auf dem Merge von 0.23
auf `main` dort. So setzen beide dessen Geschichte fort, und jeder Push ist ein Fast-Forward.

_(confidence: verified — cli/build.py, Commit „release: Version 0.17“, ADR-0017, ADR-0049)_

Zum Erproben vor einem Release schreibt `python3 cli/build.py install <projekt>` den Stand
der Arbeitskopie direkt in ein Projekt und richtet seine Speichen ein. _(confidence: verified — cli/build.py)_

## Voraussetzungen im Projekt

Git, Python 3.9 oder neuer, für die Installation `curl` und `tar`. Alles Weitere steht in
den [Randbedingungen](02-constraints.md). _(confidence: verified — docs/02-constraints.md)_
