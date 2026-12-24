"""Fixed texts in the project language, and helpers for reading Markdown."""

from __future__ import annotations

import re
from typing import Dict

TEXTS: Dict[str, Dict[str, str]] = {
    "en": {
        "story.open": "⚪ open", "story.planned": "🔵 planned", "story.in-progress": "🟡 in progress", "story.verified": "✅ verified", "story.validated": "🏁 validated",
        "story.superseded": "⛔ superseded", "story.retired": "⚰️ retired",
        "req.proposed": "proposed", "req.planned": "planned", "req.implemented": "implemented",
        "req.rejected": "rejected", "req.superseded": "superseded",
        "adr.proposed": "proposed", "adr.accepted": "accepted", "adr.rejected": "rejected",
        "adr.superseded": "superseded",
        "obligation.MUST": "MUST", "obligation.SHOULD": "SHOULD", "obligation.WILL": "WILL",
        "stories": "Stories", "title": "Title", "status": "Status", "obligation": "Obligation",
        "chapter.01": "Introduction and goals", "chapter.02": "Constraints", "chapter.03": "Context and scope", "chapter.04": "Solution strategy", "chapter.05": "Building block view", "chapter.06": "Runtime view", "chapter.07": "Deployment view", "chapter.08": "Cross-cutting concepts", "chapter.09": "Architecture decisions", "chapter.10": "Quality requirements", "chapter.11": "Risks and technical debt", "chapter.12": "Glossary",
        "goals": "Goals and requirements", "context": "Context", "decided_by": "follows from", "named_in": "named in",
        "scenarios": "Scenarios", "realized": "Realized requirements", "none": "none",
        "status_title": "Status", "count": "Count", "decisions": "Decisions",
        "missing_chapters": "Chapters without content", "partial_chapters": "Partly filled chapters",
        "contradictions": "Contradictions", "open_questions": "Open questions",
        "open_decisions": "Open decisions",
        "quality_title": "Quality requirements", "verification": "Verification",
        "risk.open": "open", "risk.accepted": "accepted", "risk.closed": "closed",
        "risk.superseded": "superseded",
        "severity.low": "low", "severity.medium": "medium", "severity.high": "high",
        "severity.critical": "critical", "severity": "Severity",
        "risks_title": "Risks and technical debt", "group.R": "Architecture risks",
        "group.SEC": "Security risks", "group.TD": "Technical debt", "acceptance": "Acceptance criteria",
        "criteria_title": "Proof of the acceptance criteria", "criterion": "Criterion",
        "refined_by": "Refined by", "gate": "Gate", "acceptance_level": "Acceptance",
        "crit.proven": "✅ proven", "crit.failed": "❌ failed", "crit.none": "— no test", "crit.gate": "— gate suffices",
        "crit.low.system": "⚠️ no system test", "crit.low.integration": "⚠️ no integration test",
        "crit.low.component": "⚠️ no component test",
        "waiting": "waits for", "reached": "level", "reached.none": "no test", "reached.unleveled": "no level",
        "crit.low.note": "a passing test proves the criterion, but not at the level it requires. The level of a "
                         "test is set by `test_levels` in `.spine/PROFILE.md`, the level a criterion requires by "
                         "`criterion_level`.", "crit.changed": "⚠️ text changed", "crit.superseded": "↪ superseded by {by}",
        "exec.manual": "manual", "exec.automated": "automated", "exec.both": "manual + automated",
        "text_column": "Text", "open_question": "open question",
        "index.adr": "Architecture decisions", "index.requirement": "Requirements",
        "index.block": "Building block view", "index.scenario": "Runtime view",
        "index.concept": "Cross-cutting concepts", "story": "Story",
        "intro.adr": "Architecture decisions (arc42 chapter 9): what was decided, why, and with which consequences. A decision is never rewritten, only superseded by a new one.",
        "intro.requirement": "The requirements: testable rules in EARS that refine an acceptance criterion of a story, or state a quality that no criterion states. Each is proven by a test that carries its ID.",
        "intro.block": "Building block view (arc42 chapter 5): the static decomposition of the system into building blocks, each with its responsibility and the requirements it realizes.",
        "intro.scenario": "Runtime view (arc42 chapter 6): how the building blocks work together in important scenarios.",
        "intro.concept": "Cross-cutting concepts (arc42 chapter 8): rules and solutions that apply to several building blocks, such as domain terms, persistence or the test strategy.",
        "epic": "Epic", "icon.proposed": "⚪", "icon.planned": "🔵", "icon.implemented": "✅",
        "adr.consequences": "Consequences", "adr.corrected": "Corrected on",
        "assumptions": "Assumptions", "assumption.build": "build", "assumption.open": "open", "experiments": "Experiments", "exp.open": "open", "exp.concluded": "concluded", "verdict": "Verdict",
        "verdict.confirmed": "confirmed", "verdict.refuted": "refuted", "verdict.inconclusive": "inconclusive",
        "named_by": "Named by", "index.experiment": "Experiments",
        "intro.experiment": "Experiments (ADR-0048 of spine): ideas that were tried and measured, with hypothesis, setup, measurement, result and verdict. An experiment is no commitment: it counts for no gate and changes no status. A requirement or decision names in `experiments` the experiments it rests on.",
    },
    "de": {
        "story.open": "⚪ offen", "story.planned": "🔵 freigegeben", "story.in-progress": "🟡 in Arbeit", "story.verified": "✅ verifiziert", "story.validated": "🏁 validiert",
        "story.superseded": "⛔ abgelöst", "story.retired": "⚰️ stillgelegt",
        "req.proposed": "vorgeschlagen", "req.planned": "geplant", "req.implemented": "umgesetzt",
        "req.rejected": "verworfen", "req.superseded": "abgelöst",
        "adr.proposed": "vorgeschlagen", "adr.accepted": "angenommen", "adr.rejected": "verworfen",
        "adr.superseded": "abgelöst",
        "obligation.MUST": "MUSS", "obligation.SHOULD": "SOLLTE", "obligation.WILL": "WIRD",
        "stories": "Stories", "title": "Titel", "status": "Status", "obligation": "Verbindlichkeit",
        "chapter.01": "Einführung und Ziele", "chapter.02": "Randbedingungen", "chapter.03": "Kontextabgrenzung", "chapter.04": "Lösungsstrategie", "chapter.05": "Bausteinsicht", "chapter.06": "Laufzeitsicht", "chapter.07": "Verteilungssicht", "chapter.08": "Querschnittliche Konzepte", "chapter.09": "Architekturentscheidungen", "chapter.10": "Qualitätsanforderungen", "chapter.11": "Risiken und technische Schulden", "chapter.12": "Glossar",
        "goals": "Ziele und Anforderungen", "context": "Kontext", "decided_by": "folgt aus", "named_in": "genannt in",
        "scenarios": "Szenarien", "realized": "Umgesetzte Requirements", "none": "keine",
        "status_title": "Status", "count": "Anzahl", "decisions": "Entscheidungen",
        "missing_chapters": "Kapitel ohne Inhalt", "partial_chapters": "Teilweise gefüllte Kapitel",
        "contradictions": "Widersprüche", "open_questions": "Offene Fragen",
        "open_decisions": "Offene Entscheidungen",
        "quality_title": "Qualitätsanforderungen", "verification": "Prüfung",
        "risk.open": "offen", "risk.accepted": "hingenommen", "risk.closed": "behoben",
        "risk.superseded": "abgelöst",
        "severity.low": "niedrig", "severity.medium": "mittel", "severity.high": "hoch",
        "severity.critical": "kritisch", "severity": "Schwere",
        "risks_title": "Risiken und technische Schulden", "group.R": "Architekturrisiken",
        "group.SEC": "Security-Risiken", "group.TD": "Technische Schulden", "acceptance": "Akzeptanzkriterien",
        "criteria_title": "Nachweis der Akzeptanzkriterien", "criterion": "Kriterium",
        "refined_by": "Verfeinert durch", "gate": "Gate", "acceptance_level": "Abnahme",
        "crit.proven": "✅ belegt", "crit.failed": "❌ rot", "crit.none": "— ohne Test", "crit.gate": "— Gate genügt",
        "crit.low.system": "⚠️ ohne Systemtest", "crit.low.integration": "⚠️ ohne Integrationstest",
        "crit.low.component": "⚠️ ohne Komponententest",
        "waiting": "wartet auf", "reached": "Stufe", "reached.none": "ohne Test", "reached.unleveled": "ohne Stufe",
        "crit.low.note": "Ein bestandener Test belegt das Kriterium, aber nicht auf der verlangten Stufe. Die Stufe "
                         "eines Tests legt `test_levels` in `.spine/PROFILE.md` fest, die verlangte Stufe "
                         "`criterion_level`.", "crit.changed": "⚠️ Text geändert", "crit.superseded": "↪ abgelöst durch {by}",
        "exec.manual": "manuell", "exec.automated": "automatisiert", "exec.both": "manuell + automatisiert",
        "text_column": "Text", "open_question": "offene Frage",
        "index.adr": "Architekturentscheidungen", "index.requirement": "Requirements",
        "index.block": "Bausteinsicht", "index.scenario": "Laufzeitsicht",
        "index.concept": "Querschnittliche Konzepte", "story": "Story",
        "intro.adr": "Architekturentscheidungen (arc42 Kapitel 9): was entschieden wurde, warum und mit welchen Folgen. Eine Entscheidung wird nie umgeschrieben, nur durch eine neue abgelöst.",
        "intro.requirement": "Die Requirements: prüfbare Regeln in EARS, die ein Akzeptanzkriterium einer Story verfeinern oder eine Qualität festlegen, die kein Kriterium nennt. Jedes wird durch einen Test belegt, der seine ID trägt.",
        "intro.block": "Bausteinsicht (arc42 Kapitel 5): die statische Zerlegung des Systems in Bausteine, jeder mit seiner Verantwortung und den Requirements, die er umsetzt.",
        "intro.scenario": "Laufzeitsicht (arc42 Kapitel 6): wie die Bausteine in wichtigen Abläufen zusammenwirken.",
        "intro.concept": "Querschnittliche Konzepte (arc42 Kapitel 8): Regeln und Lösungen, die für mehrere Bausteine gelten, etwa Fachbegriffe, Persistenz oder die Teststrategie.",
        "epic": "Epic", "icon.proposed": "⚪", "icon.planned": "🔵", "icon.implemented": "✅",
        "adr.consequences": "Konsequenzen", "adr.corrected": "Korrigiert am",
        "assumptions": "Annahmen", "assumption.build": "Bau", "assumption.open": "offen", "experiments": "Experimente", "exp.open": "offen", "exp.concluded": "abgeschlossen", "verdict": "Urteil",
        "verdict.confirmed": "bestätigt", "verdict.refuted": "widerlegt", "verdict.inconclusive": "ohne Ergebnis",
        "named_by": "Genannt von", "index.experiment": "Experimente",
        "intro.experiment": "Experimente (ADR-0048 von spine): Ideen, die ausprobiert und gemessen wurden, mit Hypothese, Aufbau, Messung, Ergebnis und Urteil. Ein Experiment ist keine Zusage: Es zählt für kein Gate und ändert keinen Status. Ein Requirement oder eine Entscheidung nennt in `experiments` die Experimente, auf denen es beruht.",
    },
}

# in front of a local ID: not the name of a neighbour with its colon, so that "hub:REQ-0001" is
# not read as REQ-0001 of the project itself (ADR-0046)
NOT_FOREIGN = r"(?<![a-z0-9_-]:)"

_FENCE = re.compile(r"^[ \t]*(```|~~~).*?^[ \t]*\1[^\n]*$", re.M | re.S)
_CODE_SPAN = re.compile(r"`[^`\n]*`")


def strip_code(text: str) -> str:
    """Remove fenced code blocks and code spans; examples there are not content."""
    return _CODE_SPAN.sub("", _FENCE.sub("", text))


def blank(text: str, pattern: re.Pattern) -> str:
    """Replace what `pattern` matches with spaces, keeping lines and positions."""
    return pattern.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)


def blank_fences(text: str) -> str:
    """Blank fenced code blocks only, keeping lines; code spans stay, IDs in them count."""
    return blank(text, _FENCE)


def blank_code(text: str) -> str:
    """Like `strip_code`, but keeps lines and positions, so a hit maps back to the text."""
    return blank(blank(text, _FENCE), _CODE_SPAN)
