---
id: E-BAUEN
title: Bauen und nachweisen
---

# E-BAUEN — Bauen und nachweisen

Die Skills der Speiche implementation, ihre Integrationen und ihre Arbeitsweise, nachgewiesen an
Beispielfällen. Herausgelöst aus der Speiche doc nach hub ADR-0038 (2026-10-11).

## Stories

<!-- generated:stories -->
- [US-0036](../stories/US-0036.md) — Bauen nach der Architektur
- [US-0037](../stories/US-0037.md) — Skills von implementation an Beispielfällen nachweisen
- [US-0038](../stories/US-0038.md) — Nachweise im eigenen Modul
- [US-0039](../stories/US-0039.md) — Kriterien bauen und belegen
- [US-0040](../stories/US-0040.md) — Akzeptanzkriterien auf Stufe System bauen
- [US-0041](../stories/US-0041.md) — Systemtests mit echten Eingabefolgen und Fehlerwegen
- [US-0042](../stories/US-0042.md) — Bauende Agenten ändern die Spezifikation nicht
- [US-0043](../stories/US-0043.md) — Nicht bauen, während abgenommen wird
- [US-0044](../stories/US-0044.md) — Die Maven-Anleitung für ältere Surefire-Versionen
- [US-0045](../stories/US-0045.md) — Nach dem Bauplan bauen
- [US-0046](../stories/US-0046.md) — Jeder Teil eines Kriteriums belegt
- [US-0047](../stories/US-0047.md) — Kriterien nachziehen, wenn sich der Umfang ändert
- [US-0048](../stories/US-0048.md) — Ein neues Repository anbinden
- [US-0049](../stories/US-0049.md) — Der Bau-Skill sagt, wann sein Statuswechsel gilt
- [US-0050](../stories/US-0050.md) — Der Bau-Skill nennt seinen Branch nach der Story
- [US-0051](../stories/US-0051.md) — Der Bau-Skill sieht nach den Voraussetzungen einer Story
- [US-0052](../stories/US-0052.md) — Bauen mit Annahmen, wenn das Profil es erlaubt
- [US-0053](../stories/US-0053.md) — Eine entdeckte Abhängigkeit melden, nicht selbst eintragen
- [US-0054](../stories/US-0054.md) — Messen statt raten bei einem langsamen oder wackeligen Test
- [US-0055](../stories/US-0055.md) — Ein voller Testlauf nach der letzten Änderung am Code
- [US-0056](../stories/US-0056.md) — Vor der Abnahme nur die Tests der Kriterien und der Nachbarn laufen lassen
- [US-0057](../stories/US-0057.md) — Mit Annahmen baut der Agent nach dem Plan weiter
- [US-0058](../stories/US-0058.md) — JavaFX-Fenster ohne Bildschirm testen
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0076](../requirements/REQ-0076.md) | IF the requirement to build is not planned or names a decision that is proposed, THEN docspine-build shall stop and write no code. | umgesetzt |
| [REQ-0077](../requirements/REQ-0077.md) | WHEN docspine-build sets a requirement to implemented, it shall in the same change set its story to in-progress, or to verified once all requirements of the story are implemented. | umgesetzt |
| [REQ-0078](../requirements/REQ-0078.md) | IF the only passing test of a requirement whose statement names something the user sees does not exercise that view, THEN docspine-build shall not set the requirement to implemented and shall propose a test of the view or a proof by hand. | umgesetzt |
| [REQ-0079](../requirements/REQ-0079.md) | WHERE a project has no test results, docspine-build shall set a requirement to implemented only with evidence and verification, and shall not write test results. | umgesetzt |
| [REQ-0083](../requirements/REQ-0083.md) | WHEN a test of a requirement asserts nothing or only the example values it put in, docspine-prove shall judge the test hollow and change no status. | umgesetzt |
| [REQ-0087](../requirements/REQ-0087.md) | IF a requirement is released while docspine-build runs, THEN docspine-build shall have the release committed as a change of its own before it changes code. | umgesetzt |
| [REQ-0088](../requirements/REQ-0088.md) | Every integration shall name language, build_tool and test_framework in its front matter and describe test framework, build tool and language each in a section of its own. | umgesetzt |
| [REQ-0089](../requirements/REQ-0089.md) | WHEN spine-build-connect connects a project, it shall propose an ADR naming the language, build tool and test framework of the integration together with the constraint in chapter 2, and shall apply the integration only after the ADR is accepted. | umgesetzt |
| [REQ-0090](../requirements/REQ-0090.md) | IF an accepted ADR names an integration, THEN spine-build-connect shall apply that integration and report a build file that does not fit it, instead of choosing by detection. | umgesetzt |
| [REQ-0091](../requirements/REQ-0091.md) | IF the architecture does not document the language, framework, style or building block that the code of a requirement needs, THEN spine-build-code shall write no code and hand over to spine-spec-impact or spine-spec-decide. | umgesetzt |
| [REQ-0092](../requirements/REQ-0092.md) | IF the existing code deviates from the documented architecture, THEN spine-build-code shall report the deviation and either build according to the architecture or ask. | umgesetzt |
| [REQ-0093](../requirements/REQ-0093.md) | WHEN implementation is installed, it shall deliver the manifest .spine/spokes/implementation.yaml whose write scope covers status and evidence of requirements, the status of stories up to verified, and ADRs. | umgesetzt |
| [REQ-0094](../requirements/REQ-0094.md) | implementation shall prove each of its requirements by its own tests or example cases, whose results it writes to a req-results.json of its own, and no requirement of implementation shall rest on a verification written by hand that names tests of another module. | umgesetzt |
| [REQ-0095](../requirements/REQ-0095.md) | WHEN spine-build-code builds a story, it shall give every acceptance criterion that names no requirement a test whose name starts with the story ID and the criterion ID. | umgesetzt |
| [REQ-0096](../requirements/REQ-0096.md) | IF a story is neither planned nor in-progress, THEN spine-build-code shall not build it and shall say that the story needs to be released first. | umgesetzt |
| [REQ-0097](../requirements/REQ-0097.md) | IF the requirements an acceptance criterion names do not cover the criterion completely and the criterion has no test of its own, THEN spine-build-prove shall report the criterion as partly proven. | umgesetzt |
| [REQ-0098](../requirements/REQ-0098.md) | spine-build-connect shall write the test strategy of the project into chapter 8: its test levels, the tool that runs each, and which levels count in the gate. | umgesetzt |
| [REQ-0099](../requirements/REQ-0099.md) | spine-build-connect shall write the profile field test_levels so that it assigns the tests of the project to the levels of the test strategy in chapter 8. | umgesetzt |
| [REQ-0100](../requirements/REQ-0100.md) | WHEN spine-build-code builds an acceptance criterion, it shall write a test at system level for it unless a requirement that refines it has one, and IF the project has no harness for system tests, THEN it shall build one first. | umgesetzt |
| [REQ-0101](../requirements/REQ-0101.md) | spine-build-prove shall report a test at system level that does not drive the system through its boundary as the test strategy names it, for example one that calls a service behind the user interface. | umgesetzt |
<!-- /generated -->
