---
title: Skills
path: [skills/]
---

# Skills

**Verantwortung.** Die Skills des hub sind der Einstieg in die Familie: Start und
Übernahme (`spine-init`, `spine-adopt`) und das Update (`spine-update`). Den Kreislauf vom
Requirement bis zum Nachweis führen die Skills der Speichen: `spine-spec-*`
(specification) und `spine-build-*` (implementation), dazu `spine-sec-*` und
`spine-accept-*`. Die Skills enthalten keine eigenen Regeln, sondern verweisen auf
Abschnitte des Standards. _(confidence: verified — skills/, ADR-0009, ADR-0026, ADR-0038,
US-0011)_

**Integrationen.** Je Werkzeugkette eine Beschreibung, wie der Vertrag aus Standard 11
erfüllt wird, heute Java mit Maven und JUnit 5. Sie gehören seit ADR-0038 zur Speiche
implementation (`../implementation/integrations/`) und werden mit `spine-build-connect`
ausgeliefert. Im hub bleibt nur der Vertrag. _(confidence: verified — cli/build.py,
ADR-0019, ADR-0038)_

**Schnittstelle.** Agent-Skills-Standard: ein Ordner je Skill mit `SKILL.md`, im
Frontmatter nur Felder des offenen Standards. _(confidence: verified — skills/)_

## Umgesetzte Requirements

<!-- generated:realized -->
- ✅ [REQ-0080](../01-goals/requirements/REQ-0080.md) WHEN docspine-update replaces the skills, it shall remove only the skill folders listed in the manifest of the installed version.
- ✅ [REQ-0081](../01-goals/requirements/REQ-0081.md) WHEN docspine-update skips versions, it shall apply the migrations of every version in between, and the check shall report OK afterwards.
- ✅ [REQ-0082](../01-goals/requirements/REQ-0082.md) WHEN docspine-update meets a risk table in 11-risks.md, it shall move every risk into a file of its own and keep its ID, including SEC IDs.
- ✅ [REQ-0088](../01-goals/requirements/REQ-0088.md) WHEN docspine-adopt moves files, it shall move them in a commit of their own before changing their content.
<!-- /generated -->
