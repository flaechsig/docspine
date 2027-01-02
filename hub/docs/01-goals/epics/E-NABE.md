---
id: E-NABE
title: hub für Speichen
---

# E-NABE — hub für Speichen

Der hub der Familie: Modell, Vertrag und Regeln für Veränderungen, mit dem Checker als
Referenzimplementierung (ADR-0034). Speichen lesen und schreiben die Doku nur über sie.

## Stories

<!-- generated:stories -->
- [US-0029](../stories/US-0029.md) — Modell als Schema
- [US-0030](../stories/US-0030.md) — Speichen melden sich an
- [US-0031](../stories/US-0031.md) — Lesen und IDs über den Checker
- [US-0032](../stories/US-0032.md) — Modellversion und Migration
- [US-0033](../stories/US-0033.md) — Standard in hub und Arbeitsweise teilen
- [US-0034](../stories/US-0034.md) — Sprechende Prüfmeldungen
- [US-0035](../stories/US-0035.md) — Eine Familie unter einem Namen
- [US-0036](../stories/US-0036.md) — Downloads an einem Ort
- [US-0037](../stories/US-0037.md) — Ein Name, eine Sprache für die Entwicklung
- [US-0049](../stories/US-0049.md) — Anonymisiertes Protokoll aus echten Projekten zur Verbesserung von spine
- [US-0052](../stories/US-0052.md) — Eine Auslieferung, Speichen je Projekt einschalten
- [US-0055](../stories/US-0055.md) — discovery mit ausliefern
- [US-0056](../stories/US-0056.md) — Stand einer Speiche neben dem Status zeigen
- [US-0057](../stories/US-0057.md) — Journal: wo docspine nicht gereicht hat
- [US-0058](../stories/US-0058.md) — Um Feedback bitten und per Mail schicken
- [US-0059](../stories/US-0059.md) — Aufgaben und Skills in AGENTS.md
- [US-0060](../stories/US-0060.md) — Die Markierung „ohne Systemtest“ erklären
- [US-0061](../stories/US-0061.md) — Das Update committet die erneuerten Bereiche
- [US-0064](../stories/US-0064.md) — Die Branch-Regel in AGENTS.md
- [US-0066](../stories/US-0066.md) — Ein fehlender Bereich skills fällt auf
- [US-0074](../stories/US-0074.md) — Öffentlich unter docspine
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0091](../requirements/REQ-0091.md) | The checker shall read the artifact kinds, their fields and permitted values, statuses, status transitions and relations from model.yaml. | umgesetzt |
| [REQ-0094](../requirements/REQ-0094.md) | WHERE a spoke manifest in .spine/spokes/ declares prefixes, fields or values for a kind of artifact, the checker shall accept them on artifacts of that kind. | umgesetzt |
| [REQ-0095](../requirements/REQ-0095.md) | IF the front matter of an artifact contains a field or value that neither the model nor a spoke manifest defines for its kind, THEN the checker shall report unknown-field. | umgesetzt |
| [REQ-0096](../requirements/REQ-0096.md) | IF a spoke manifest names a range of model versions that excludes the model version of the project, THEN the checker shall report spoke-model-mismatch. | umgesetzt |
| [REQ-0097](../requirements/REQ-0097.md) | WHEN called with query and a kind of artifact, the checker shall print every artifact of that kind with its path, front matter and status as JSON. | umgesetzt |
| [REQ-0098](../requirements/REQ-0098.md) | WHEN called with next-id and a prefix, the checker shall print the next ID of that prefix that is used neither in the working tree nor on any local branch. | umgesetzt |
| [REQ-0099](../requirements/REQ-0099.md) | IF the model version recorded in the profile is newer than the model version of the checker, THEN the checker shall report model-too-new. | umgesetzt |
| [REQ-0100](../requirements/REQ-0100.md) | WHEN called with migrate, the checker shall apply the migration steps of every model version between the recorded one and its own, in order, and record its own version in the profile. | umgesetzt |
| [REQ-0101](../requirements/REQ-0101.md) | The checker shall name the rule of every finding by its name and its number. | umgesetzt |
| [REQ-0102](../requirements/REQ-0102.md) | WHEN called with explain and the name or number of a rule, the checker shall print its long text with meaning, reason, typical cause and remedy. | umgesetzt |
| [REQ-0103](../requirements/REQ-0103.md) | The checker shall read the names, numbers, short texts and long texts of its rules from rules.yaml. | umgesetzt |
| [REQ-0104](../requirements/REQ-0104.md) | IF the project is not inside a Git repository, THEN the checker shall report not-a-git-repository. | umgesetzt |
| [REQ-0105](../requirements/REQ-0105.md) | The checker shall take as the main branch the one named by main_branch in the profile, otherwise the target of origin/HEAD, otherwise main, otherwise master. | umgesetzt |
| [REQ-0106](../requirements/REQ-0106.md) | The checker shall check every status change of a story or requirement since the main branch, commit by commit and then in the working tree, and report status-transition for a change the model does not permit. | umgesetzt |
| [REQ-0107](../requirements/REQ-0107.md) | IF a commit since the main branch carries the trailer Spoke with the name of a spoke, and it creates an artifact, changes a field or sets a status outside the write scope in that spoke's manifest, or no manifest of that name exists, THEN the checker shall report spoke-out-of-scope. | umgesetzt |
| [REQ-0108](../requirements/REQ-0108.md) | IF a commit since the main branch, or the working tree, sets a status that the model reserves for a spoke, and the commit does not carry that spoke's trailer, THEN the checker shall report reserved-status, unless the artifact carries evidence and verification. | umgesetzt |
| [REQ-0109](../requirements/REQ-0109.md) | IF the profile records no model version or one older than the model version of the checker, THEN the checker shall report model-not-migrated and name the command migrate. | umgesetzt |
| [REQ-0110](../requirements/REQ-0110.md) | IF the working tree has uncommitted changes, THEN migrate shall change nothing and say why; migrate shall not commit. | umgesetzt |
| [REQ-0111](../requirements/REQ-0111.md) | WHEN called with migrate --dry-run, the checker shall list every change the migration would make and shall write nothing. | umgesetzt |
| [REQ-0112](../requirements/REQ-0112.md) | WHEN migrating to model 1.0, the checker shall delete the skill folders spine-init, spine-adopt, spine-update, spine-require, spine-impact, spine-decide, spine-build, spine-prove and spine-gate of versions up to 0.19 unless the installation delivers them, as well as docs/STANDARD.md and docs/STATUS.md, move docs/PROFILE.md to .docspine/PROFILE.md if only the old one exists, and remove the field docspine from the profile. | umgesetzt |
| [REQ-0113](../requirements/REQ-0113.md) | WHEN migrating to model 1.0, the checker shall add every ADR that lists requirements in its field requires to decisions of each of these requirements and remove requires from the ADR. | umgesetzt |
| [REQ-0114](../requirements/REQ-0114.md) | WHEN migrating to model 1.0, the checker shall rename a story section Acceptance or Akzeptanz to Acceptance criteria or Akzeptanzkriterien and number its items AC-1, AC-2, and so on in their order. | umgesetzt |
| [REQ-0115](../requirements/REQ-0115.md) | docspine-update shall carry out the mechanical migration only through migrate, showing the result of migrate --dry-run in its proposal. | umgesetzt |
| [REQ-0117](../requirements/REQ-0117.md) | The installation of spine shall write the files of the hub to .spine/ and the files of each spoke to .spine/<module>/, each with a MANIFEST of what it delivered, and shall leave .spine/PROFILE.md as it is. | umgesetzt |
| [REQ-0121](../requirements/REQ-0121.md) | IF a project has .docspine/PROFILE.md but no .spine/PROFILE.md, THEN the checker shall report old-layout and name spine-update. | umgesetzt |
| [REQ-0122](../requirements/REQ-0122.md) | WHEN spine-update finds .docspine/, .secspine/ or .accspine/, it shall move the profile and the manifests to .spine/, remove these folders and the skill folders docspine-*, secspine-* and accspine-*, and commit this as a change of its own before the migration. | umgesetzt |
| [REQ-0123](../requirements/REQ-0123.md) | WHEN spine-update moves a project to .spine/, it shall replace the paths and skill names of docspine, secspine and accspine in the project's AGENTS.md with those of spine, in the commit of the move. | umgesetzt |
| [REQ-0126](../requirements/REQ-0126.md) | The documentation of every module shall call the hub hub, and shall use Nabe only in the picture of the wheel in the README of the repository. | umgesetzt |
| [REQ-0159](../requirements/REQ-0159.md) | WHEN spine is delivered with build.py dist, it shall write hub and all spokes to the branch dist and the tag spine/v<version>. | umgesetzt |
| [REQ-0170](../requirements/REQ-0170.md) | Every skill of the hub shall be named spine-<verb>, and every skill of a spoke spine-<short name> or spine-<short name>-<verb>, with the short names spec, build, sec, accept and discover. | umgesetzt |
| [REQ-0171](../requirements/REQ-0171.md) | WHEN an installation updates a project, it shall remove only skill folders it delivered before and no longer delivers, a spoke only folders named spine-<short name> or beginning with spine-<short name>-, and the hub only its own names. | umgesetzt |
| [REQ-0172](../requirements/REQ-0172.md) | IF the mailto link would exceed 2000 characters, THEN the skill shall not shorten the protocol, but shall open the mail without the protocol text, name the file to attach and say why. | vorgeschlagen |
| [REQ-0174](../requirements/REQ-0174.md) | The address of every download of spine shall come from one constant naming the repository flaechsig/docspine and the branch dist, and nothing spine delivers shall name the repositories flaechsig/spine, flaechsig/secspine or flaechsig/accspine as a source. | umgesetzt |
| [REQ-0175](../requirements/REQ-0175.md) | WHEN spine is delivered with build.py dist, it shall also commit the checked-in sources without the example cases, the trial runs and the settings of an IDE to the branch public, with the previous commit of public as the only parent. | umgesetzt |
| [REQ-0176](../requirements/REQ-0176.md) | WHEN spine is delivered with build.py dist, it shall also run the tests of every module in the sources for the branch public and commit nothing if one of them fails. | umgesetzt |
| [REQ-0179](../requirements/REQ-0179.md) | IF a story is validated without evidence and verification, one of its acceptance criteria has no passing result at level acceptance, and either a criterion is not accepted by its kind of acceptance or no verdict of a person on the whole story exists, THEN the checker shall report validated-without-acceptance. | umgesetzt |
<!-- /generated -->
