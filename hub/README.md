# hub

Der hub ist die Mitte von [docspine](../README.md): der Standard, nach dem ein Projekt seine
Doku führt, das Prüfwerkzeug, das ihn durchsetzt, und die Skills, die ein Projekt einrichten,
übernehmen und aktualisieren. Alle anderen Module schreiben in den hub nach seinem Vertrag.

## Wofür

Die Doku eines Projekts bildet die Kette von der Vision über Epics, Stories und Requirements bis
zu Entscheidungen, Code und Nachweis, gegliedert in Anlehnung an [arc42](https://arc42.org)
unter `docs/`. Der hub legt fest, wie diese Kette aussieht (IDs, Frontmatter, Status, Verweise),
und prüft, dass sie hält. Er ist immer dabei; die anderen Module wählt das Profil.

## Skills

| Skill | Wann |
|---|---|
| `/spine-init` | ein neues Projekt: Sprache, Vision, Module, erste Stories, `README.md` und `AGENTS.md` |
| `/spine-adopt` | ein Projekt mit Code oder Doku: Bestand aufnehmen, ein Ziel je Teil vorschlagen, auf einem Branch umziehen |
| `/spine-update` | nach einer neuen Version: übersetzte Teile nachziehen, Überholtes entfernen, prüfen |

Wer ein gewachsenes System erst beschreiben will, bevor es weiterentwickelt wird, nimmt
statt `spine-adopt` die Speiche [discovery](../discovery/README.md).

## Einschalten

Der hub kommt mit jeder Installation (siehe [Schnellstart](../README.md#schnellstart)) und muss
nicht unter `modules` stehen.

`spine-init` fragt nach der Sprache der Dokumentation und nach einer kurzen Beschreibung des
Projekts, zum Beispiel:

```
Ich möchte ein Programm (Java) erstellen,
das die Nachricht "Hello World!" ausgibt.
Damit möchte ich Nutzern von docspine zeigen,
wie es verwendet wird.
```

Daraus schlägt der Skill Vision, Themen und erste Stories vor und legt nach deiner Freigabe die
Dokumentation unter `docs/` an.

**Bestehendes Projekt:** Nach der Installation `/spine-adopt` statt `/spine-init` aufrufen; danach
bindet `/spine-build-connect` (Speiche [implementation](../implementation/README.md)) Build und
Tests an. Liegen schon eigene Skills unter `.claude/skills/`, vor der Installation
`git mv .claude/skills .agents/skills` ausführen, damit die Installation dort ihren Verweis
anlegen kann.

**Aktualisieren:** die `curl`-Zeile erneut ausführen, danach `/spine-update`. Der Skill entfernt
auch Skill-Ordner, die frühere Versionen unter anderem Namen ausgeliefert haben. Ob es eine
neuere Version gibt, zeigt `python3 .spine/spine.pyz version`; die Skills sehen damit höchstens
einmal am Tag von selbst nach.

## Wie es arbeitet

Das Prüfwerkzeug `.spine/spine.pyz` ist der einzige Zugang zum hub. Die wichtigsten Befehle:

| Befehl | Was er tut |
|---|---|
| `check` | prüft die ganze Kette und meldet jeden Bruch mit Regel und Fundstelle; gehört ins Build |
| `render` | erneuert die generierten Bereiche (Übersichten, Verweislisten) |
| `proof` | zeigt je Kriterium einer Story die Tests, die im Gate zählen, mit Ergebnis, Stufe und Bericht |
| `explain` | erklärt eine Prüfregel |
| `query`, `next-id` | lesen die Doku und vergeben die nächste freie ID, für Skills und Speichen |
| `renumber ALT NEU` | vergibt eine ID neu und zieht alle Verweise mit, etwa nach einer Kollision zweier Branches |
| `diagram` | erzeugt Bilder aus DOT- oder PlantUML-Quellen |
| `modules` | richtet die Skills der Module ein, die das Profil nennt |
| `journal` | hält fest, wo ein Agent in spine nachlesen musste oder eine Anweisung bekam, als Stoff für Rückmeldungen |
| `migrate`, `version` | ziehen ältere Projekte nach und zeigen die Version |

Die Regeln stehen in `.spine/STANDARD.md` (englisch), Projektwerte und Abweichungen in
`.spine/PROFILE.md`. Die Skills liegen nach der Installation unter `.agents/skills/` und folgen
dem offenen Agent-Skills-Standard, auch für andere KI-Werkzeuge.

**Lesen:** Die Doku ist Markdown mit Mermaid-Diagrammen. Gut lesen lässt sie sich auf GitHub, in
der Markdown-Vorschau einer IDE oder in einem Markdown-Leser wie
[Obsidian](https://obsidian.md): dort den Ordner `docs/` als Vault öffnen und
`docs/.obsidian/` in die `.gitignore` eintragen.

## Voraussetzungen

Git und Python 3.9 oder neuer, für die Installation `curl` und `tar`. Wer DOT- oder
PlantUML-Diagramme ändert, braucht zusätzlich Graphviz bzw. PlantUML. Alle Abhängigkeiten:
[docs/02-constraints.md](docs/02-constraints.md). `spine-init` legt das Git-Repository an, falls
es noch keins gibt.

## Weiter

- [docs/README.md](docs/README.md): die Doku des hub, Aufbau und Arbeitsweise
- [AGENTS.md](AGENTS.md): Einstieg für Agenten, Prüfungen vor dem Commit, Auslieferung
- [CHANGELOG.md](CHANGELOG.md): was sich je Version für Projekte ändert
