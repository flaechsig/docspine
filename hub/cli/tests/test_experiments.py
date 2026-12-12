"""Experiments: ideas tried and measured, outside the gate (US-0068, ADR-0048)."""

from __future__ import annotations

import json

from support import PROFILE, REQUIREMENT, STORY, ProjectTest, criterion, replace
from test_cli import run_main

from docspine import api, project, render, renumber

EXP_PATH = "docs/01-goals/experiments/EXP-0001.md"
REQ_PATH = "docs/01-goals/requirements/REQ-0001.md"
STORY_PATH = "docs/01-goals/stories/US-0001.md"
EXPERIMENT = """\
---
id: EXP-0001
title: Hint makes the model resend all entries
status: concluded
verdict: refuted
story: US-0001
---

## Hypothesis

If review adds a hint, the model resends all entries.

## Setup

Bench of nine scripted dialogues.

## Measurement

2 of 9 resent all entries.

## Result

Refuted; the hint does not carry.
"""
OPEN = replace(replace(EXPERIMENT, "status: concluded", "status: open"), "verdict: refuted\n", "")
CITING = replace(REQUIREMENT, "status: planned", "status: planned\nexperiments: [EXP-0001]")


@criterion("US-0068", "AC-1")
class ExperimentArtifact(ProjectTest):
    def test_valid_experiment(self):
        self.assertEqual(self.findings({EXP_PATH: EXPERIMENT}), [])

    def test_open_experiment_without_story(self):
        self.assertEqual(self.findings({EXP_PATH: replace(OPEN, "story: US-0001\n", "")}), [])

    def test_every_verdict(self):
        for verdict in ("confirmed", "refuted", "inconclusive"):
            with self.subTest(verdict=verdict):
                self.assertEqual(self.findings({EXP_PATH: replace(EXPERIMENT, "refuted", verdict)}), [])

    def test_loaded_as_experiment(self):
        self.write({EXP_PATH: EXPERIMENT})
        loaded = project.load(self.root)
        self.assertEqual([a.id for a in loaded.of_kind("experiment")], ["EXP-0001"])


@criterion("US-0068", "AC-2")
class ExperimentChecked(ProjectTest):
    def test_id_does_not_match_file_name(self):
        self.assertIn(2, self.codes({"docs/01-goals/experiments/EXP-0002.md": EXPERIMENT}))

    def test_status_not_permitted(self):
        self.assertIn(1, self.codes({EXP_PATH: replace(EXPERIMENT, "status: concluded", "status: running")}))

    def test_verdict_not_permitted(self):
        self.assertIn(23, self.codes({EXP_PATH: replace(EXPERIMENT, "verdict: refuted", "verdict: maybe")}))

    def test_concluded_without_verdict(self):
        findings = self.findings({EXP_PATH: replace(EXPERIMENT, "verdict: refuted\n", "")})
        self.assertEqual([f.code for f in findings], [1])
        self.assertIn("'verdict' is missing", findings[0].message)

    def test_open_with_verdict(self):
        findings = self.findings({EXP_PATH: replace(EXPERIMENT, "status: concluded", "status: open")})
        self.assertEqual([f.code for f in findings], [1])
        self.assertIn("is open, but has the verdict 'refuted'", findings[0].message)

    def test_unknown_story(self):
        findings = self.findings({EXP_PATH: replace(EXPERIMENT, "story: US-0001", "story: US-0009")})
        self.assertEqual([f.code for f in findings], [3])
        self.assertIn("'story' refers to story 'US-0009'", findings[0].message)



@criterion("US-0068", "AC-3")
class OutsideTheGate(ProjectTest):
    def test_a_story_is_checked_as_without_it(self):
        for status in ("open", "in-progress"):
            with self.subTest(status=status):
                story = replace(STORY, "status: open", f"status: {status}")
                without = self.codes({STORY_PATH: story})
                self.assertEqual(self.codes({STORY_PATH: story, EXP_PATH: EXPERIMENT}), without)
                self.assertEqual(self.codes({STORY_PATH: story, EXP_PATH: OPEN}), without)

    def test_render_changes_no_status(self):
        self.write({EXP_PATH: EXPERIMENT})
        loaded = project.load(self.root)
        render.run(loaded)
        self.assertIn("status: open\n", (self.root / STORY_PATH).read_text(encoding="utf-8"))
        self.assertIn("status: planned\n", (self.root / REQ_PATH).read_text(encoding="utf-8"))



@criterion("US-0068", "AC-4")
class ExperimentsShown(ProjectTest):
    def rendered(self, files):
        self.write(files)
        render.run(project.load(self.root))
        return lambda path: (self.root / path).read_text(encoding="utf-8")

    def test_overview_counts_and_lists(self):
        second = replace(replace(OPEN, "EXP-0001", "EXP-0002"), "Hint makes", "Order makes")
        read = self.rendered({EXP_PATH: EXPERIMENT, "docs/01-goals/experiments/EXP-0002.md": second})
        overview = read("docs/01-goals/README.md")
        self.assertIn("| [Experiments](experiments/) | open 1 · concluded 1 |", overview)
        self.assertIn("| [EXP-0001](experiments/EXP-0001.md) | Hint makes the model resend all entries | "
                      "concluded | refuted | [US-0001](stories/US-0001.md) |", overview)
        self.assertIn("| [EXP-0002](experiments/EXP-0002.md) | Order makes the model resend all entries | "
                      "open | — | [US-0001](stories/US-0001.md) |", overview)
        self.assertIn("| [EXP-0001](EXP-0001.md) |", read("docs/01-goals/experiments/README.md"))

    def test_story_shows_its_experiments(self):
        story = self.rendered({EXP_PATH: EXPERIMENT})(STORY_PATH)
        self.assertIn("## Experiments\n\n<!-- generated:experiments -->", story)
        self.assertIn("| [EXP-0001](../experiments/EXP-0001.md) | Hint makes the model resend all entries | "
                      "concluded | refuted |", story)

    def test_german(self):
        read = self.rendered({EXP_PATH: EXPERIMENT, ".spine/PROFILE.md": replace(PROFILE, "language: en", "language: de")})
        self.assertIn("| [Experimente](experiments/) | abgeschlossen 1 |", read("docs/01-goals/README.md"))
        self.assertIn("| abgeschlossen | widerlegt |", read(STORY_PATH))

    def test_without_experiments_nothing_changes(self):
        read = self.rendered({})
        self.assertNotIn("Experiments", read("docs/01-goals/README.md"))
        self.assertNotIn("experiments", read(STORY_PATH))
        self.assertEqual(self.codes({}), [])

    def test_rendered_project_is_current(self):
        self.assertEqual(self.findings({EXP_PATH: EXPERIMENT, REQ_PATH: CITING}), [])


@criterion("US-0068", "AC-5")
class ExperimentsNamed(ProjectTest):
    ADR = """\
---
id: ADR-0001
title: Another approach
status: accepted
date: 2026-10-19
experiments: [EXP-0001]
---

## Context

The hint did not carry.
"""

    def test_requirement_and_adr_name_it(self):
        self.assertEqual(self.findings({EXP_PATH: EXPERIMENT, REQ_PATH: CITING,
                                        "docs/09-decisions/ADR-0001.md": self.ADR}), [])

    def test_unknown_experiment(self):
        findings = self.findings({REQ_PATH: CITING})
        self.assertEqual([f.code for f in findings], [3])
        self.assertIn("'experiments' refers to experiment 'EXP-0001', which does not exist", findings[0].message)
        self.assertIn(3, self.codes({"docs/09-decisions/ADR-0001.md": self.ADR}))

    def test_must_be_a_list(self):
        self.assertIn(1, self.codes({EXP_PATH: EXPERIMENT,
                                     REQ_PATH: replace(CITING, "[EXP-0001]", "EXP-0001")}))

    def test_experiment_shows_who_names_it(self):
        self.write({EXP_PATH: EXPERIMENT, REQ_PATH: CITING, "docs/09-decisions/ADR-0001.md": self.ADR})
        render.run(project.load(self.root))
        text = (self.root / EXP_PATH).read_text(encoding="utf-8")
        self.assertIn("## Named by\n\n<!-- generated:named -->", text)
        self.assertIn("| [REQ-0001](../requirements/REQ-0001.md) | Something | planned |", text)
        self.assertIn("| [ADR-0001](../../09-decisions/ADR-0001.md) | Another approach | accepted |", text)


@criterion("US-0068", "AC-6")
class ExperimentCommands(ProjectTest):
    def test_next_id(self):
        self.write({EXP_PATH: EXPERIMENT})
        self.assertEqual(api.next_id(project.load(self.root), "EXP"), "EXP-0002")
        code, out, _ = run_main("--root", str(self.root), "next-id", "EXP")
        self.assertEqual((code, out.strip()), (0, "EXP-0002"))

    def test_renumber_updates_references(self):
        self.write({EXP_PATH: EXPERIMENT, REQ_PATH: CITING})
        renumber.run(project.load(self.root), "EXP-0001", "EXP-0003")
        self.assertTrue((self.root / "docs/01-goals/experiments/EXP-0003.md").is_file())
        self.assertIn("experiments: [EXP-0003]", (self.root / REQ_PATH).read_text(encoding="utf-8"))

    def test_query(self):
        self.write({EXP_PATH: EXPERIMENT})
        code, out, _ = run_main("--root", str(self.root), "query", "experiment")
        self.assertEqual(code, 0)
        item = json.loads(out)[0]
        self.assertEqual((item["id"], item["status"], item["front_matter"]["verdict"]),
                         ("EXP-0001", "concluded", "refuted"))
