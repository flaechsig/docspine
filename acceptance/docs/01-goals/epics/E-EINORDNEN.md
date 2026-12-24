---
id: E-EINORDNEN
title: Rote Läufe einordnen
---

# E-EINORDNEN — Rote Läufe einordnen

Jeder rote Lauf wird eingeordnet: Produktfehler, Testfehler, Umgebung oder wackelig; dazu fehlende Abdeckung und unklare Akzeptanzkriterien.

**Warum.** Erst die Einordnung macht aus einem roten Lauf eine Erkenntnis; ohne sie stumpft das Rot ab.

## Stories

<!-- generated:stories -->
- [US-0004](../stories/US-0004.md) — Roten Lauf einordnen
- [US-0005](../stories/US-0005.md) — Wackelige Tests erkennen
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0009](../requirements/REQ-0009.md) | WHEN a test case failed and then passed on a repetition within the same run, the checker shall report its acceptance criterion as flaky and mark the test case as repeated in the run protocol. | umgesetzt |
| [REQ-0010](../requirements/REQ-0010.md) | IF a test case failed in its first attempt and in every repetition of the run, THEN the checker shall report its acceptance criterion as an error. | umgesetzt |
| [REQ-0011](../requirements/REQ-0011.md) | WHILE a test case is flaky, the checker shall keep reporting it as flaky until it passed without repetition in five consecutive run protocols of the same environment. | umgesetzt |
| [REQ-0012](../requirements/REQ-0012.md) | The Robot Framework integration shall repeat a failed test case up to twice within the same run. | umgesetzt |
| [REQ-0021](../requirements/REQ-0021.md) | WHEN the triage skill classifies a red result, it shall propose exactly one of product defect, test defect or environment, together with the evidence it is based on. | umgesetzt |
| [REQ-0022](../requirements/REQ-0022.md) | IF the version under test is older than the change that implements the acceptance criterion, THEN the triage skill shall propose environment. | umgesetzt |
| [REQ-0023](../requirements/REQ-0023.md) | The triage skill shall write a classification into the run protocol only after the person has approved it. | umgesetzt |
| [REQ-0038](../requirements/REQ-0038.md) | IF a criterion is marked flaky and its failed attempts failed with an error of the environment, THEN the triage skill shall propose environment for it. | umgesetzt |
<!-- /generated -->
