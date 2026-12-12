---
title: Installation und Update
stories: [US-0016, US-0052]
---

# Installation und Update

Installation und Update sind derselbe Befehl im Wurzelverzeichnis des Projekts:

```
curl -fsSL https://github.com/flaechsig/docspine/archive/refs/heads/dist.tar.gz | tar -xz --strip-components=1 && python3 .spine/spine.pyz modules
```

```mermaid
sequenceDiagram
    participant P as Projekt
    participant G as GitHub, Repo docspine, Zweig dist
    participant S as spine-update
    P->>G: Archiv abrufen
    G-->>P: .spine/ mit allen Modulen, Skills des hub, .claude/skills
    P->>P: modules: Speichen aus dem Profil einrichten
    P->>S: aufrufen
    S->>P: modules erneut, Installation committen, alte Ordner umziehen
    S->>P: migrate, README neu übersetzen, Reste entfernen
    S->>P: render und check
```

1. Das Archiv überschreibt nur, was spine gehört (Standard 2.2). Was das Projekt
   selbst geschrieben hat, bleibt, auch `.spine/PROFILE.md`. Es bringt den hub und alle
   Speichen in einer Version (ADR-0044).
2. `modules` richtet die Speichen ein, die das Profil unter `modules` nennt (ohne das Feld
   specification, implementation und schon eingerichtete), und entfernt Skills und Manifeste
   der übrigen sowie Skills, die eine Speiche nicht mehr liefert. Eine Speiche räumt nur
   Ordner mit ihrem Präfix ab (REQ-0120). `spine-update` ruft es erneut auf, weil die Zeile
   älterer Versionen nur entpackt; die Auswahl ändert es nicht. Skills des hub, die nicht mehr
   ausgeliefert werden, findet `spine-update` über `.spine/MANIFEST`.
3. Hat sich die englische Quelle der README geändert, übersetzt `spine-update` sie neu.
   Die Prüfung meldet eine veraltete Übersetzung als Fehler 14.
4. Kommt das Projekt noch aus der Zeit von docspine (`.docspine/`, Skills `docspine-*`),
   zieht `spine-update` Profil und Manifeste nach `.spine/` um, entfernt die alten Ordner
   und stellt Aufrufe von `.docspine/docspine.pyz` in Build und CI auf `.spine/spine.pyz`
   um, als eigener Commit (REQ-0122, REQ-0127). Danach führt `migrate` die mechanischen
   Änderungen am Modell aus (ADR-0037).

Eine Speiche dazunehmen oder abschalten: `modules` im Profil ändern und
`python3 .spine/spine.pyz modules` ausführen. Ein Skill schlägt das höchstens vor; geändert
wird erst nach Zustimmung der Person (Standard 2.3).

_(confidence: verified — README.md, cli/build.py, cli/docspine/modules.py,
skills/spine-update/SKILL.md, REQ-0027, ADR-0016, ADR-0038, ADR-0044)_
