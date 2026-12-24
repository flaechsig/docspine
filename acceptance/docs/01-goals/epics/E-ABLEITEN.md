---
id: E-ABLEITEN
title: Testfälle aus den Akzeptanzkriterien ableiten
---

# E-ABLEITEN — Testfälle aus den Akzeptanzkriterien ableiten

Aus den Akzeptanzkriterien einer Story (Aufzählung in Fachsprache, je Kriterium eine Kennung und ein Requirement) entstehen formalisierte Testfälle, Schlüsselwörter und Adapter, die stabil im Repo des Projekts liegen.

**Warum.** Ohne Ableitung bleiben die Akzeptanzkriterien Prosa; ohne Stabilität bricht jeder Test beim nächsten Wechsel der Technik.

## Stories

<!-- generated:stories -->
- [US-0001](../stories/US-0001.md) — Testfall aus einem Akzeptanzkriterium ableiten
- [US-0002](../stories/US-0002.md) — Testfälle überstehen einen Wechsel der Technik
- [US-0008](../stories/US-0008.md) — Fehlende Abdeckung erkennen
- [US-0015](../stories/US-0015.md) — Eine Integration des Projekts statt einer des Skills
- [US-0016](../stories/US-0016.md) — Abdeckung und Schichten für jedes Testwerkzeug
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0001](../requirements/REQ-0001.md) | The checker shall report every acceptance criterion that no test case under `acceptance/tests/` names by story ID and criterion ID, without needing test results. | umgesetzt |
| [REQ-0002](../requirements/REQ-0002.md) | IF a test case under `acceptance/tests/` names a story or acceptance criterion that does not exist in `docs/`, THEN the checker shall report it. | umgesetzt |
| [REQ-0003](../requirements/REQ-0003.md) | The checker shall report an acceptance criterion that is an open question as unclear, not as missing coverage. | umgesetzt |
| [REQ-0013](../requirements/REQ-0013.md) | WHEN the derivation skill derives a test case from an acceptance criterion, it shall name the test case by story ID and criterion ID followed by a short title, in the format of the project's integration. | umgesetzt |
| [REQ-0015](../requirements/REQ-0015.md) | IF an acceptance criterion cannot be translated into a test case, THEN the derivation skill shall write no test case and report the gap as missing precondition, unclear role, not observable or ambiguous term. | umgesetzt |
| [REQ-0016](../requirements/REQ-0016.md) | WHERE an interface description of the product exists, the derivation skill shall base the adapter on it instead of assumptions. | umgesetzt |
| [REQ-0017](../requirements/REQ-0017.md) | WHEN the derivation skill needs a keyword, it shall reuse an existing keyword with the same meaning instead of writing a new one. | umgesetzt |
| [REQ-0018](../requirements/REQ-0018.md) | IF a test case under `acceptance/tests/` contains a URL, a selector or a direct call of the test driver, THEN the checker shall report it as a layer violation. | umgesetzt |
| [REQ-0029](../requirements/REQ-0029.md) | The derivation skill shall put URLs, selectors, calls of the test driver, status codes and the structure of responses only into the adapter layer and use only business keywords in test cases. | umgesetzt |
| [REQ-0036](../requirements/REQ-0036.md) | IF a keyword under `acceptance/keywords/` contains a URL, a path, a selector, a driver call, a status code or a field of a response, THEN the checker shall report it as a layer violation. | umgesetzt |
| [REQ-0037](../requirements/REQ-0037.md) | WHERE no interface description of the product exists, the derivation skill shall base the adapter on the interface as implemented in the version to be tested and name that version in the adapter. | umgesetzt |
<!-- /generated -->
