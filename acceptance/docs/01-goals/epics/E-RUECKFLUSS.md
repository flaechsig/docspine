---
id: E-RUECKFLUSS
title: Erkenntnisse zurück in die Doku
---

# E-RUECKFLUSS — Erkenntnisse zurück in die Doku

Eingeordnete Erkenntnisse fließen nach Freigabe in die Doku des Projekts, nach den Regeln von docspine: fehlende Requirements, hohle Tests, dauerhafte Probleme als Risiko oder Schuld.

**Warum.** docspine ist die treibende Feder; was ein Lauf zeigt, muss dort ankommen, sonst lernt das Projekt nichts daraus.

## Stories

<!-- generated:stories -->
- [US-0006](../stories/US-0006.md) — Erkenntnisse nach docspine übertragen
<!-- /generated -->

## Requirements

<!-- generated:requirements -->
| REQ | Statement | Status |
|---|---|---|
| [REQ-0024](../requirements/REQ-0024.md) | WHEN the transfer skill transfers a product defect whose requirement is implemented, it shall hand it to `docspine-prove` as a suspected hollow test; it shall transfer nothing for test defects and green results. | umgesetzt |
| [REQ-0025](../requirements/REQ-0025.md) | WHEN the transfer skill transfers a behaviour that no requirement demands, a combination that breaks although each requirement is met, or a gap found during derivation, it shall hand it to `docspine-require` as a proposal or open question for the story. | umgesetzt |
| [REQ-0026](../requirements/REQ-0026.md) | IF an environment problem or a flaky test persists over five consecutive runs of the same environment, THEN the transfer skill shall propose a risk or debt for chapter 11. | umgesetzt |
| [REQ-0027](../requirements/REQ-0027.md) | The skills of accspine shall change files under `docs/` only through the skills of docspine and only after the person has approved it. | umgesetzt |
| [REQ-0035](../requirements/REQ-0035.md) | WHEN the derivation skill reports a gap, it shall also append it to `acceptance/luecken.md` as a line `US-NNNN AC-n: <kind> – <reason>` with the date, keeping the lines already there. | umgesetzt |
<!-- /generated -->
