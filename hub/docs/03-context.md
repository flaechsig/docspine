# Kontext

```mermaid
flowchart LR
    dev([Projektverantwortlicher])
    ai([KI-Agenten<br/>Claude Code, Codex, Cursor, …])
    ds[spine: hub<br/>Standard · CLI · Skills]
    sp[Speichen<br/>specification · implementation<br/>security · acceptance · discovery]
    p1[Ursprungsprojekt]
    p2[blocpress]
    p3[3dPacMan]

    ds -- STANDARD.md, Skills als Kopie --> p1 & p2 & p3
    ds -- CLI prüft und erzeugt --> p1 & p2 & p3
    dev -- pflegt Doku --> p1 & p2 & p3
    ai -- lesen AGENTS.md, Skills --> p1 & p2 & p3
    dev -- entwickelt --> ds
    sp -- Skills, Manifeste nach .spine/ --> p1 & p2 & p3
    sp -. nutzen Checker und Modell .-> ds
```

| Nachbar | Beziehung zum hub |
|---|---|
| Ursprungsprojekt | Ursprung der Methodik, nicht öffentlich, Java mit Maven, eigenes Gate |
| blocpress | übernommene Methodik, Java mit Maven, AsciiDoc-Altbestand |
| 3dPacMan | 6502-Assembler, kein Maven, Doku bisher ohne Frontmatter und ohne Gate |
| Speichen | specification, implementation, security, acceptance und discovery kommen mit dem hub in einer Auslieferung und Version; eingerichtet sind die, die das Profil unter `modules` nennt (ADR-0044). Sie liegen im Projekt unter `.spine/<modul>/`; was eine Speiche dem Modell hinzufügt, nennt ihr Manifest unter `.spine/spokes/` |
| KI-Agenten | lesen `AGENTS.md`, `STANDARD.md` und Skills nach dem Agent-Skills-Standard |
| GitHub | Hosting der Projekte, stellt Markdown und Mermaid direkt dar; liefert aus dem öffentlichen Repo `flaechsig/docspine` über den Zweig `dist` Installation, Update und die Angabe der neuesten Version und zeigt dort die Quellen jeder Version; entwickelt wird im privaten Repo `flaechsig/spine` ([Verteilung](07-deployment.md), ADR-0049) |
