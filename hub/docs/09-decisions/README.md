# Architekturentscheidungen

<!-- generated:index -->
Architekturentscheidungen (arc42 Kapitel 9): was entschieden wurde, warum und mit welchen Folgen. Eine Entscheidung wird nie umgeschrieben, nur durch eine neue abgelöst.

| ADR | Titel | Status |
|---|---|---|
| [ADR-0001](ADR-0001.md) | Markdown mit Frontmatter als einziges Quellformat | angenommen |
| [ADR-0002](ADR-0002.md) | Diagramme als Textquelle | angenommen |
| [ADR-0003](ADR-0003.md) | Beziehungen nur nach unten, alles andere generiert | angenommen |
| [ADR-0004](ADR-0004.md) | Standard als versioniertes Paket, als Kopie im Projekt | angenommen |
| [ADR-0005](ADR-0005.md) | Ein Status-Vokabular je Artefakt, Prüfstand als eigene Achse | angenommen |
| [ADR-0006](ADR-0006.md) | Schnitt zwischen Kernstandard und Projektprofil | angenommen |
| [ADR-0007](ADR-0007.md) | Ein Dokument nach arc42-Gerüst | angenommen |
| [ADR-0008](ADR-0008.md) | Artefakte verschlanken | angenommen |
| [ADR-0009](ADR-0009.md) | Steuernde Artefakte und die Grenze zu KI-Werkzeugen | angenommen |
| [ADR-0010](ADR-0010.md) | Skill-Familie spine-* | abgelöst |
| [ADR-0011](ADR-0011.md) | Projektsprache und englisches Maschinenvokabular | angenommen |
| [ADR-0012](ADR-0012.md) | Generator-Kern als eigenständige CLI | angenommen |
| [ADR-0013](ADR-0013.md) | Testergebnisse als Schnittstelle, keine Module | angenommen |
| [ADR-0014](ADR-0014.md) | Konfiguration englisch, Dokumentation in der Projektsprache | angenommen |
| [ADR-0015](ADR-0015.md) | Konfiguration unter .docspine/, docs/ nur Dokumentation | angenommen |
| [ADR-0016](ADR-0016.md) | Update mit spine-update, Version nur in den ausgelieferten Dateien | angenommen |
| [ADR-0017](ADR-0017.md) | Versionsregel für das, was docspine ausliefert | angenommen |
| [ADR-0018](ADR-0018.md) | Testergebnisse aus JUnit-XML-Berichten, REQ-ID im Testnamen | angenommen |
| [ADR-0019](ADR-0019.md) | Anbindung an Build und Tests als Vertrag, Integrationen je Werkzeug | angenommen |
| [ADR-0020](ADR-0020.md) | Spezifizieren und Bauen getrennt, Freigabe über den Status | angenommen |
| [ADR-0021](ADR-0021.md) | Kleine Teams über Branches, IDs werden auf dem Hauptzweig endgültig | angenommen |
| [ADR-0022](ADR-0022.md) | Prüfung nach dem Build als eigener Schritt, Testberichte selbst finden | angenommen |
| [ADR-0023](ADR-0023.md) | Kein JSON Schema für das Frontmatter | angenommen |
| [ADR-0024](ADR-0024.md) | Diagrammbilder über einen eigenen Befehl erzeugen und per Prüfwert prüfen | angenommen |
| [ADR-0025](ADR-0025.md) | Nach neuen Versionen über einen Befehl suchen, den die Skills aufrufen | angenommen |
| [ADR-0026](ADR-0026.md) | Skill-Familie docspine-* | angenommen |
| [ADR-0027](ADR-0027.md) | Requirements nennen die Entscheidung, aus der sie folgen | angenommen |
| [ADR-0028](ADR-0028.md) | Fremde Artefakte verweisen auf Stories, docspine zeigt den Verweis | verworfen |
| [ADR-0029](ADR-0029.md) | Risiken, Security-Risiken und technische Schulden als Artefakte mit ID | angenommen |
| [ADR-0030](ADR-0030.md) | Akzeptanz der Story als Vollständigkeitsprobe, Ende-zu-Ende-Tests außerhalb des Gates | abgelöst |
| [ADR-0031](ADR-0031.md) | Akzeptanzkriterien mit Kennung als Vertrag zu Akzeptanztests | angenommen |
| [ADR-0032](ADR-0032.md) | addresses heißt nötig, um das Risiko zu schließen | angenommen |
| [ADR-0033](ADR-0033.md) | Skills über Beispielfälle nachweisen | angenommen |
| [ADR-0034](ADR-0034.md) | Die Nabe besteht aus Modell, Vertrag und Regeln für Veränderungen | angenommen |
| [ADR-0035](ADR-0035.md) | Prüfregeln haben einen Namen, eine Nummer und einen Langtext | angenommen |
| [ADR-0036](ADR-0036.md) | Speichen schreiben nur in ihrem angemeldeten Bereich | angenommen |
| [ADR-0037](ADR-0037.md) | Der Checker migriert, was mechanisch ist | angenommen |
| [ADR-0038](ADR-0038.md) | Schnitt und Namen der spine-Familie | angenommen |
| [ADR-0039](ADR-0039.md) | Downloads aus dem Repo spine | abgelöst |
| [ADR-0040](ADR-0040.md) | Entwicklung auf Englisch, Doku in der Projektsprache, hub als Name | angenommen |
| [ADR-0041](ADR-0041.md) | Das Akzeptanzkriterium als Einheit, Requirements als Verfeinerung | angenommen |
| [ADR-0042](ADR-0042.md) | Ein Akzeptanzkriterium wird auf Stufe System belegt | abgelöst |
| [ADR-0043](ADR-0043.md) | Ein Akzeptanzkriterium wird auf Stufe System belegt, auch über seine Requirements | angenommen |
| [ADR-0044](ADR-0044.md) | Eine Auslieferung für alle Module, eingeschaltet wird je Projekt | angenommen |
| [ADR-0045](ADR-0045.md) | docspine ist der Produktname, die technischen Namen bleiben spine | angenommen |
| [ADR-0046](ADR-0046.md) | Verweise über Modulgrenzen mit der Form Nachbar:ID | angenommen |
| [ADR-0047](ADR-0047.md) | discovery in der Familie, ein Skill ohne Verb | angenommen |
| [ADR-0048](ADR-0048.md) | Experimente als eigene Art von Artefakt | angenommen |
| [ADR-0049](ADR-0049.md) | Entwickelt wird privat in spine, veröffentlicht in docspine | angenommen |
| [ADR-0050](ADR-0050.md) | Der Status hält das Ergebnis fest, nicht die Arbeit daran | angenommen |
| [ADR-0051](ADR-0051.md) | Ein Status gilt mit seinem Commit | angenommen |
| [ADR-0052](ADR-0052.md) | Ein Branch gehört zu einer Story durch seinen Namen oder das, was er hinzufügt | angenommen |
| [ADR-0053](ADR-0053.md) | Eine Story nennt die Stories, ohne die sie nicht baubar ist | angenommen |
| [ADR-0054](ADR-0054.md) | Das Verhalten steht an einer Stelle, die Story ist ein Änderungsauftrag | angenommen |
| [ADR-0055](ADR-0055.md) | Neu aufsetzen als einzige Ausnahme von unveränderlichen IDs | angenommen |
| [ADR-0056](ADR-0056.md) | Jedes Kriterium hat eine Abnahmeart, die Vorgabe ist das Gate | angenommen |
<!-- /generated -->
