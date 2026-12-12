"""Correcting an accepted ADR while nothing refers to it (US-0046): set back to proposed, corrected
with a note under the consequences, accepted again; errors 37 and 38."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from support import REQUIREMENT, ProjectTest, criterion, replace, req

from docspine import model

STANDARD = Path(__file__).resolve().parent.parent.parent / "standard/en/STANDARD.md"
ADR_PATH = "docs/09-decisions/ADR-0001.md"
REQ_PATH = "docs/01-goals/requirements/REQ-0001.md"
ADR = """\
---
id: ADR-0001
title: Store as JSON
status: {status}
date: 2026-10-12
---

## Context

Text.

## Decision

{decision}

## Consequences

Files stay readable.
{note}
"""
NOTE = "Corrected on 2026-10-13: the format is JSON Lines, not one JSON document.\n"
NOTE_DE = "Korrigiert am 2026-10-13: das Format ist JSON Lines.\n"


def adr(status: str, decision: str = "We store as JSON.", note: str = "", **extra: str) -> str:
    text = ADR.format(status=status, decision=decision, note=note)
    for key, value in extra.items():
        text = text.replace("date:", f"{key}: {value}\ndate:", 1)
    return text


ACCEPTED = adr("accepted")
CORRECTED = adr("proposed", "We store as JSON Lines.", NOTE)
NAMED = replace(REQUIREMENT, "source:", "decisions: [ADR-0001]\nsource:")


class Correction(ProjectTest):
    """ADR-0001 accepted on main; the correction happens on a branch."""

    def setUp(self):
        super().setUp()
        self.commit({ADR_PATH: ACCEPTED})
        self.run_git("switch", "-q", "-c", "spec/correct")

    def found(self, files: dict) -> list:
        return [(f.code, f.message) for f in self.findings(files)]

    def codes_of(self, files: dict) -> list:
        return [code for code, _ in self.found(files)]


@req("REQ-0165")
class ModelPermitsSettingBack(unittest.TestCase):
    def test_accepted_may_go_back_to_proposed(self):
        self.assertIn("proposed", model.transitions("adr")["accepted"])
        self.assertIn("superseded", model.transitions("adr")["accepted"])

    def test_standard_permits_it_only_while_nothing_refers(self):
        text = " ".join(STANDARD.read_text(encoding="utf-8").split())
        self.assertIn("while nothing refers to it, it may be corrected", text)
        self.assertIn("Set the ADR back to `status: proposed`", text)
        self.assertIn("The person accepts it again", text)


@req("REQ-0165")
@criterion("US-0046", "AC-4")
class CorrectionWithoutReferences(Correction):
    def test_set_back_corrected_and_accepted_again(self):
        self.assertEqual(self.found({ADR_PATH: CORRECTED}), [])
        self.commit({ADR_PATH: CORRECTED}, "ADR-0001 corrected")
        self.assertEqual(self.found({ADR_PATH: replace(CORRECTED, "status: proposed", "status: accepted")}), [])

    def test_a_new_proposed_adr_with_a_proposed_requirement_is_no_correction(self):
        proposed_req = replace(NAMED, "status: planned", "status: proposed")
        new = adr("proposed").replace("ADR-0001\ntitle", "ADR-0002\ntitle")
        named = replace(proposed_req, "[ADR-0001]", "[ADR-0002]")
        self.assertEqual(self.found({"docs/09-decisions/ADR-0002.md": new, REQ_PATH: named}), [])


@req("REQ-0168")
@criterion("US-0046", "AC-5")
class NoCorrectionWhenSomethingRefers(Correction):
    def test_requirement_names_it_in_decisions(self):
        proposed = replace(NAMED, "status: planned", "status: proposed")
        self.commit({REQ_PATH: proposed}, "REQ-0001 names it")
        found = self.found({REQ_PATH: proposed, ADR_PATH: CORRECTED})
        self.assertEqual([code for code, _ in found], [37])
        self.assertIn("ADR-0001 was set back from accepted to proposed in the working tree", found[0][1])
        self.assertIn("REQ-0001 (decisions)", found[0][1])

    def test_planned_requirement_is_reported_once_at_the_adr(self):
        # error 18 would report the same cause at the requirement
        self.assertEqual(self.codes_of({REQ_PATH: NAMED, ADR_PATH: CORRECTED}), [37])

    def test_artifact_names_it_in_superseded_by(self):
        old = adr("superseded", superseded_by="ADR-0001").replace("ADR-0001\ntitle", "ADR-0002\ntitle", 1)
        found = self.found({"docs/09-decisions/ADR-0002.md": old, ADR_PATH: CORRECTED})
        self.assertEqual([code for code, _ in found], [37])  # not also error 35
        self.assertIn("ADR-0002 (superseded_by)", found[0][1])

    def test_accepted_adr_names_it_in_supersedes(self):
        newer = adr("accepted", supersedes="ADR-0001").replace("ADR-0001\ntitle", "ADR-0002\ntitle", 1)
        found = self.found({"docs/09-decisions/ADR-0002.md": newer, ADR_PATH: CORRECTED})
        self.assertEqual([code for code, _ in found], [37])  # not also error 19
        self.assertIn("ADR-0002 (supersedes)", found[0][1])

    def test_a_proposed_adr_that_is_to_supersede_it_does_not_count(self):
        other = adr("proposed", supersedes="ADR-0001").replace("ADR-0001\ntitle", "ADR-0002\ntitle")
        self.assertEqual(self.codes_of({ADR_PATH: CORRECTED, "docs/09-decisions/ADR-0002.md": other}), [19])  # not 37; 19 stays: it supersedes an ADR that is proposed

    def test_set_back_in_a_commit(self):
        self.commit({REQ_PATH: NAMED, ADR_PATH: CORRECTED}, "set back")
        found = self.found({REQ_PATH: NAMED, ADR_PATH: CORRECTED})
        self.assertEqual([code for code, _ in found], [37])
        self.assertRegex(found[0][1], r"in commit [0-9a-f]{7}")

    def test_accepted_again_is_not_reported(self):
        self.commit({REQ_PATH: NAMED, ADR_PATH: CORRECTED}, "set back")
        self.assertEqual(self.found({REQ_PATH: NAMED,
                                     ADR_PATH: replace(CORRECTED, "status: proposed", "status: accepted")}), [])

    def test_without_a_reset_the_other_errors_stay(self):
        new = adr("proposed").replace("ADR-0001\ntitle", "ADR-0002\ntitle")
        self.assertEqual(self.codes_of({"docs/09-decisions/ADR-0002.md": new,
                                        REQ_PATH: replace(NAMED, "[ADR-0001]", "[ADR-0002]")}), [18])


@req("REQ-0169")
@criterion("US-0046", "AC-6")
class CorrectionNoted(Correction):
    def test_correction_without_note(self):
        found = self.found({ADR_PATH: adr("proposed", "We store as JSON Lines.")})
        self.assertEqual([code for code, _ in found], [38])
        self.assertIn("'Corrected on YYYY-MM-DD: …'", found[0][1])

    def test_note_without_date(self):
        undated = adr("proposed", "We store as JSON Lines.", "Corrected: JSON Lines.\n")
        self.assertEqual(self.codes_of({ADR_PATH: undated}), [38])

    def test_note_outside_the_consequences(self):
        outside = adr("proposed", "We store as JSON Lines.\n\n" + NOTE)
        self.assertEqual(self.codes_of({ADR_PATH: outside}), [38])

    def test_accepted_again_without_note(self):
        self.commit({ADR_PATH: adr("proposed", "We store as JSON Lines.")}, "set back")
        self.assertEqual(self.codes_of({ADR_PATH: adr("accepted", "We store as JSON Lines.")}), [38])

    def test_set_back_unchanged_needs_no_note(self):
        self.assertEqual(self.found({ADR_PATH: adr("proposed")}), [])

    def test_a_second_correction_needs_a_second_note(self):
        self.commit({ADR_PATH: CORRECTED}, "set back")
        self.commit({ADR_PATH: replace(CORRECTED, "status: proposed", "status: accepted")}, "accepted again")
        second = adr("proposed", "We store as JSON Lines, one file per year.", NOTE)
        self.assertEqual(self.codes_of({ADR_PATH: second}), [38])
        noted = adr("proposed", "We store as JSON Lines, one file per year.",
                    NOTE + "Corrected on 2026-10-14: one file per year.\n")
        self.assertEqual(self.codes_of({ADR_PATH: noted}), [])

    def test_in_the_project_language(self):
        profile = self.root / ".spine/PROFILE.md"
        german = profile.read_text(encoding="utf-8").replace("language: en", "language: de")
        corrected = adr("proposed", "Wir speichern JSON Lines.", NOTE_DE).replace("## Consequences", "## Konsequenzen")
        self.assertEqual(self.codes_of({".spine/PROFILE.md": german, ADR_PATH: corrected}), [])



@req("REQ-0167")
@criterion("US-0046", "AC-6")
class StandardRequiresTheNote(unittest.TestCase):
    def test_standard_requires_the_note(self):
        text = " ".join(STANDARD.read_text(encoding="utf-8").split())
        self.assertIn("add a line under the consequences with the date and content of the correction", text)
        self.assertTrue(re.search(r"`Korrigiert am YYYY-MM-DD: …`", text))


if __name__ == "__main__":
    unittest.main()
