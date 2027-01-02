---
id: E-STANDARD
title: Der Standard als lesbares Regelwerk
---

# E-STANDARD — Der Standard als lesbares Regelwerk

Die Regeln des Standards stehen in einer Datei, die jede KI und jeder Mensch ohne docspine-Werkzeuge lesen kann, und als Schema, das Werkzeuge prüfen können.

## Stories

<!-- generated:stories -->
- [US-0001](../stories/US-0001.md) — STANDARD.md schreiben
- [US-0002](../stories/US-0002.md) — Regeln aus den Skills in den Standard verlagern
- [US-0003](../stories/US-0003.md) — Frontmatter als JSON Schema
- [US-0017](../stories/US-0017.md) — Arbeiten im kleinen Team
- [US-0040](../stories/US-0040.md) — Das Akzeptanzkriterium als Einheit
- [US-0041](../stories/US-0041.md) — Lesbare Übersichten
- [US-0042](../stories/US-0042.md) — Orientierung in der Doku
- [US-0043](../stories/US-0043.md) — Akzeptanzkriterien über die Oberfläche belegt
- [US-0046](../stories/US-0046.md) — ADR nach der Abnahme korrigieren dürfen, solange nichts darauf aufbaut
- [US-0047](../stories/US-0047.md) — Feinarbeit an der Oberfläche ohne eigenes Kriterium
- [US-0053](../stories/US-0053.md) — Verweise über Modulgrenzen
- [US-0054](../stories/US-0054.md) — Stufen aus dem Profil auch für req-results.json
- [US-0068](../stories/US-0068.md) — Experiment festhalten
- [US-0075](../stories/US-0075.md) — Der Standard sagt, was der Status festhält und ab wann er gilt
- [US-0089](../stories/US-0089.md) — Annahmen im Bau stehen in der Story und warten auf die Person
- [US-0090](../stories/US-0090.md) — Freier Text unter Annahmen bleibt erlaubt
- [US-0102](../stories/US-0102.md) — Requirements gehören zu einem Epic
- [US-0105](../stories/US-0105.md) — Requirements auf Deutsch nach EARS
- [US-0106](../stories/US-0106.md) — Abnahmeart je Kriterium, die Vorgabe ist das Gate
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0034](../requirements/REQ-0034.md) | WHEN renumber runs with an existing ID and a free ID of the same kind, the checker shall rename the artifact's file and replace the old ID by the new one in every file under docs/. | umgesetzt |
| [REQ-0035](../requirements/REQ-0035.md) | IF renumber is given an ID that does not exist, a new ID that already exists, or two IDs of different kinds, THEN the checker shall change nothing and exit with a non-zero status. | umgesetzt |
| [REQ-0036](../requirements/REQ-0036.md) | WHEN renumber has run, the checker shall list the files outside docs/ that still contain the old ID, without changing them. | umgesetzt |
| [REQ-0135](../requirements/REQ-0135.md) | The model shall permit the story status planned, which a story may take from open and leave for open, in-progress, verified or superseded. | umgesetzt |
| [REQ-0136](../requirements/REQ-0136.md) | The checker shall accept an acceptance criterion that names no requirement. | umgesetzt |
| [REQ-0137](../requirements/REQ-0137.md) | The checker shall read the field level of a result in req-results.json with the values component, integration, system and acceptance, and report any other value as unknown-test-result. | umgesetzt |
| [REQ-0138](../requirements/REQ-0138.md) | IF a test result has no level, THEN the checker shall count it as a result in the gate, unless it comes from a req-results.json below acceptance/runs/, which it shall count as acceptance. | umgesetzt |
| [REQ-0139](../requirements/REQ-0139.md) | WHEN a result in the gate names a story and one of its acceptance criteria, the checker shall count it for that criterion in the gate. | umgesetzt |
| [REQ-0140](../requirements/REQ-0140.md) | The checker shall consider an acceptance criterion proven in the gate if it has a result in the gate or names a requirement, none of its results in the gate failed, and every requirement it names is implemented and passed. | umgesetzt |
| [REQ-0141](../requirements/REQ-0141.md) | IF a story is verified or validated and one of its acceptance criteria that is not an open question is not proven in the gate, THEN the checker shall report criterion-not-proven. | umgesetzt |
| [REQ-0144](../requirements/REQ-0144.md) | IF a story is verified without requirements, without acceptance criteria and without evidence, THEN the checker shall report error 5. | umgesetzt |
| [REQ-0146](../requirements/REQ-0146.md) | The checker shall read the acceptance criteria of a story from a table under the acceptance criteria heading whose rows start with the criterion ID, with the columns criterion, text and refined by, and shall still read them from a list. | umgesetzt |
| [REQ-0147](../requirements/REQ-0147.md) | WHEN render runs with test results, the checker shall write into the table of acceptance criteria of every story the status of each criterion in the gate and, WHERE the project has acceptance installed or a result at level acceptance, in acceptance, and change no other cell. | umgesetzt |
| [REQ-0148](../requirements/REQ-0148.md) | WHEN migrate runs on a project whose stories list their acceptance criteria, it shall turn each list into the table, keeping ID, text and the requirements each criterion names. | umgesetzt |
| [REQ-0149](../requirements/REQ-0149.md) | WHEN render runs, the checker shall write into README.md of docs/09-decisions/, docs/01-goals/requirements/, docs/05-building-blocks/, docs/06-runtime/ and docs/08-concepts/ an index of the artifacts in that folder with title and, where they have one, status, and shall keep text above the generated region. | umgesetzt |
| [REQ-0150](../requirements/REQ-0150.md) | The README that spine delivers shall show the status transitions of a story and of a requirement as diagrams, explain how an acceptance criterion is proven in the gate and in acceptance, and point to the test strategy in chapter 8. | umgesetzt |
| [REQ-0151](../requirements/REQ-0151.md) | WHEN render runs, the checker shall write at the top of every story a heading with its ID and title and a line with the link to its epic, the title of the epic and the status of the story. | umgesetzt |
| [REQ-0152](../requirements/REQ-0152.md) | WHEN render writes the index of a folder, it shall begin it with two or three sentences in the project language that say, after arc42, what the chapter holds. | umgesetzt |
| [REQ-0153](../requirements/REQ-0153.md) | WHEN render lists the requirements a building block realizes, it shall put an icon for the status of each requirement in front of it. | umgesetzt |
| [REQ-0155](../requirements/REQ-0155.md) | The checker shall consider an acceptance criterion proven in the gate only if, in addition to REQ-0140, it or a requirement it names has a passing result in the gate at the level of the profile field criterion_level or above, system if the field is absent; a proof by hand counts at no level, WHERE the project has test results. | umgesetzt |
| [REQ-0156](../requirements/REQ-0156.md) | IF an acceptance criterion has passing results in the gate but none at the required level, THEN render shall write a value of its own into its gate cell that names the missing level, and the checker shall give that reason in criterion-not-proven. | umgesetzt |
| [REQ-0157](../requirements/REQ-0157.md) | IF test_levels or criterion_level in the profile names a level other than component, integration or system, THEN the checker shall report the profile as invalid. | umgesetzt |
| [REQ-0158](../requirements/REQ-0158.md) | The standard that spine delivers shall describe the profile fields test_levels and criterion_level and the rule that an acceptance criterion needs a passing result at system level, its own or at a requirement it names. | umgesetzt |
| [REQ-0160](../requirements/REQ-0160.md) | The checker shall read the profile field test_levels, a map from a level to patterns on the name of a test, and give each JUnit result the level of the first pattern that matches its class name and each result without a level of its own in a req-results.json outside acceptance/runs/ the level of the first pattern that matches its field test. | umgesetzt |
| [REQ-0161](../requirements/REQ-0161.md) | The checker shall resolve a reference of the form <neighbour>:<ID> in the frontmatter fields epic, requirements, decisions, supersedes and superseded_by in the project that the profile field neighbours names for that neighbour, and report an error if the profile does not name the neighbour, its folder holds no spine project or the ID does not exist there. | umgesetzt |
| [REQ-0162](../requirements/REQ-0162.md) | The checker shall report a reference of the form <neighbour>:<ID> in the text of a document if the profile does not name the neighbour or the ID does not exist there, and leave other text unchecked. | umgesetzt |
| [REQ-0163](../requirements/REQ-0163.md) | The checker shall accept as superseded_by of a story or requirement an artifact of a neighbour and apply the same rules to it as to a successor within the project. | umgesetzt |
| [REQ-0164](../requirements/REQ-0164.md) | WHEN render runs, it shall write a reference to an artifact of a neighbour in a generated region as a link to that artifact's file and change no text outside generated regions. | umgesetzt |
| [REQ-0165](../requirements/REQ-0165.md) | The model shall permit an ADR to change from accepted back to proposed, and the standard shall permit this only while no artifact refers to the ADR. | umgesetzt |
| [REQ-0167](../requirements/REQ-0167.md) | The standard shall require that an ADR corrected after acceptance names the date and content of the correction under its consequences. | umgesetzt |
| [REQ-0168](../requirements/REQ-0168.md) | The checker shall report an error if an ADR was set back from accepted to proposed since the main branch and is still proposed, while a requirement names it in decisions, an artifact names it in superseded_by, or an artifact other than a proposed ADR names it in supersedes. | umgesetzt |
| [REQ-0169](../requirements/REQ-0169.md) | The checker shall report an error if an ADR was set back from accepted to proposed since the main branch and its text changed, but its consequences name no new correction with its date. | umgesetzt |
| [REQ-0179](../requirements/REQ-0179.md) | IF a story is validated without evidence and verification, one of its acceptance criteria has no passing result at level acceptance, and either a criterion is not accepted by its kind of acceptance or no verdict of a person on the whole story exists, THEN the checker shall report validated-without-acceptance. | umgesetzt |
<!-- /generated -->
