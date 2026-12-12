---
title: Speichen einrichten
path: [cli/docspine/modules.py]
---

# Speichen einrichten

**Verantwortung.** Richtet in einem Projekt die Speichen ein, die das Profil unter `modules`
nennt: kopiert ihre Skills aus `.spine/<modul>/skills/` nach `.agents/skills/` und ihr Manifest
aus `.spine/<modul>/spoke.yaml` nach `.spine/spokes/<modul>.yaml`, legt Dateien aus
`.spine/<modul>/root/` ins Projekt, wo sie fehlen (bei security die `.gitignore` von `logs/`
und `certs/`), und entfernt Skills und Manifest jeder anderen Speiche (ADR-0044).
_(confidence: verified — cli/docspine/modules.py, US-0052)_

**Schnittstelle.** `python3 .spine/spine.pyz modules`. Die Installationszeile ruft es nach dem
Entpacken auf, `spine-update` noch einmal; `spine-init` und `spine-adopt` rufen es, nachdem sie
`modules` ins Profil geschrieben haben. Ein unbekannter Name in `modules` ändert nichts und
endet mit Exit-Code 2; der Checker meldet ihn als Fehler 1. _(confidence: verified —
cli/docspine/__main__.py, cli/docspine/check.py)_

**Innen.**

- **Ohne `modules` im Profil** gelten specification und implementation, dazu jede Speiche,
  deren Manifest schon unter `.spine/spokes/` liegt. So nimmt ein Update einem Projekt
  nichts weg, das security oder acceptance bis 0.25 aus einem eigenen Download installiert
  hatte (US-0052 AC-3).
- **Wem ein Skill-Ordner gehört**, folgt ADR-0038 und ADR-0047: Eine Speiche entfernt nur Ordner
  mit ihrem Präfix (`spine-spec-`, `spine-build-`, `spine-sec-`, `spine-accept-`,
  `spine-discover-`) oder genau ihrem Kurznamen (`spine-discover`), die sie nicht liefert
  oder die zu einer abgeschalteten Speiche gehören. Die Skills des hub liefert das Archiv
  selbst nach `.agents/skills/`; sie sind immer eingerichtet. Projekt-Skills bleiben.
- **Kopien statt Verweise:** Die eingerichteten Skills sind Kopien, damit sie wie bisher mit
  dem Projekt committet werden und kein Werkzeug symbolischen Verweisen folgen muss.

_(confidence: verified — cli/docspine/modules.py, cli/tests/test_modules.py)_

## Umgesetzte Requirements

<!-- generated:realized -->
_keine_
<!-- /generated -->
