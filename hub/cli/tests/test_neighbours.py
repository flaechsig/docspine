"""References across module borders: <neighbour>:<ID>, resolved in the neighbour the profile names
under neighbours (ADR-0046, US-0053)."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from support import PROFILE, REQUIREMENT, STORY, ProjectTest, criterion, replace, req

from docspine import project, render, renumber

STORY_PATH = "docs/01-goals/stories/US-0001.md"
REQ_PATH = "docs/01-goals/requirements/REQ-0001.md"
PROFILE_PATH = ".spine/PROFILE.md"

NB_EPIC = "---\nid: E-ACC\ntitle: Acceptance\n---\n\n# E-ACC\n"
NB_STORY = "---\nid: US-0012\ntitle: Guided acceptance\nepic: E-ACC\nrequirements: []\nstatus: {status}\n---\n\nText.\n"
NB_REQ = ("---\nid: REQ-{n}\nstatement: The tool shall guide.\nobligation: MUST\nstatus: {status}\n"
          "rationale: Because.\n---\n\n## REQ-{n} — Guide\n")
NB_ADR = "---\nid: ADR-{n}\ntitle: Guided acceptance\nstatus: {status}\ndate: 2026-10-12\n---\n\nText.\n"


class NeighbourTest(ProjectTest):
    """A project with a neighbour 'acc' next to it, in a folder of its own (as in the monorepo)."""

    def setUp(self):
        super().setUp()
        self._nb = tempfile.TemporaryDirectory()
        self.nb = Path(self._nb.name)
        self.path = os.path.relpath(self.nb, self.root)
        files = {
            ".spine/PROFILE.md": PROFILE,
            "docs/01-goals/epics/E-ACC.md": NB_EPIC,
            "docs/01-goals/stories/US-0012.md": NB_STORY.format(status="verified"),
            "docs/01-goals/requirements/REQ-0050.md": NB_REQ.format(n="0050", status="implemented"),
            "docs/01-goals/requirements/REQ-0051.md": NB_REQ.format(n="0051", status="superseded")
            .replace("status: superseded", "status: superseded\nsuperseded_by: REQ-0050"),
            "docs/09-decisions/ADR-0022.md": NB_ADR.format(n="0022", status="accepted"),
            "docs/09-decisions/ADR-0023.md": NB_ADR.format(n="0023", status="proposed"),
            # the neighbour's own test results are not read: this file would be error 10 there
            "req-results.json": "not json",
        }
        for rel, text in files.items():
            target = self.nb / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")

    def tearDown(self):
        self._nb.cleanup()
        super().tearDown()

    def profile(self, neighbours: str = None) -> str:
        neighbours = f"neighbours:\n  acc: {self.path}\n" if neighbours is None else neighbours
        return PROFILE.replace("sources:", neighbours + "sources:", 1)

    def story(self, *fields: tuple, body: str = "") -> str:
        text = STORY
        for old, new in fields:
            text = replace(text, old, new)
        return text + body

    def check(self, files: dict, neighbours: str = None) -> list:
        return self.findings({PROFILE_PATH: self.profile(neighbours), **files})

    def messages(self, files: dict, code: int = 3, neighbours: str = None) -> list:
        return [f.message for f in self.check(files, neighbours) if f.code == code]


@req("REQ-0161")
@criterion("US-0053", "AC-6", "AC-8")
class FrontMatterReferences(NeighbourTest):
    def test_every_field_resolves_in_the_neighbour(self):
        story = self.story(("epic: E-CORE", "epic: acc:E-ACC"),
                           ("requirements: [REQ-0001]", "requirements: [REQ-0001, acc:REQ-0050]"))
        requirement = replace(REQUIREMENT, "source:", "decisions: [acc:ADR-0022]\nsupersedes: acc:REQ-0051\nsource:")
        self.assertEqual(self.check({STORY_PATH: story, REQ_PATH: requirement}), [])

    def test_neighbour_not_named(self):
        story = self.story(("epic: E-CORE", "epic: sec:E-ACC"))
        self.assertEqual(self.messages({STORY_PATH: story}),
                         ["'epic' refers to 'sec:E-ACC', but the profile names no neighbour 'sec' under 'neighbours'"])

    def test_id_missing_in_the_neighbour(self):
        requirement = replace(REQUIREMENT, "source:", "decisions: [acc:ADR-0099]\nsource:")
        self.assertEqual(self.messages({REQ_PATH: requirement}),
                         [f"'decisions' refers to decision 'acc:ADR-0099', which does not exist in neighbour "
                          f"'acc' ({self.path})"])

    def test_id_of_another_kind(self):
        requirement = replace(REQUIREMENT, "source:", "decisions: [acc:US-0012]\nsource:")
        self.assertEqual(len(self.messages({REQ_PATH: requirement})), 1)

    def test_folder_without_spine_project(self):
        (self.nb / ".spine/PROFILE.md").unlink()
        story = self.story(("requirements: [REQ-0001]", "requirements: [REQ-0001, acc:REQ-0050]"))
        findings = self.check({STORY_PATH: story})
        self.assertEqual([(f.code, f.path) for f in findings], [(1, PROFILE_PATH), (3, STORY_PATH)])
        self.assertIn("holds no spine project", findings[1].message)

    def test_project_without_neighbours(self):
        story = self.story(("epic: E-CORE", "epic: acc:E-ACC"))
        self.assertEqual(self.messages({STORY_PATH: story}, neighbours=""),
                         ["'epic' refers to 'acc:E-ACC', but the profile names no neighbours; add 'acc' under "
                          "'neighbours'"])

    def test_only_the_reference_fields(self):
        story = self.story(("status: open", "status: open\naddresses: [acc:R-0001]"))
        self.assertEqual(self.messages({STORY_PATH: story}),
                         ["'addresses' refers to risk 'acc:R-0001', which does not exist"])

    def test_neighbour_loaded_without_its_test_results(self):
        story = self.story(("requirements: [REQ-0001]", "requirements: [REQ-0001, acc:REQ-0050]"))
        self.assertNotIn(10, {f.code for f in self.check({STORY_PATH: story})})

    def test_verified_story_with_planned_requirement_of_a_neighbour(self):
        (self.nb / "docs/01-goals/requirements/REQ-0050.md").write_text(
            NB_REQ.format(n="0050", status="planned"), encoding="utf-8")
        story = self.story(("requirements: [REQ-0001]", "requirements: [acc:REQ-0050]"),
                           ("status: open", "status: verified"))
        self.assertEqual([f.message for f in self.check({STORY_PATH: story}) if f.code == 6],
                         ["story is verified, but acc:REQ-0050 is planned"])

    def test_story_names_superseded_requirement_of_a_neighbour(self):
        story = self.story(("requirements: [REQ-0001]", "requirements: [REQ-0001, acc:REQ-0051]"))
        self.assertIn(21, {f.code for f in self.check({STORY_PATH: story})})

    def test_requirement_follows_from_open_decision_of_a_neighbour(self):
        requirement = replace(REQUIREMENT, "source:", "decisions: [acc:ADR-0023]\nsource:")
        self.assertIn(18, {f.code for f in self.check({REQ_PATH: requirement})})


@req("REQ-0161")
class NeighboursInProfile(NeighbourTest):
    def test_valid(self):
        self.assertEqual(self.check({}), [])

    def test_not_a_map(self):
        self.assertEqual(self.messages({}, code=1, neighbours=f"neighbours: [{self.path}]\n"),
                         ["field 'neighbours' must map the name of a neighbour to its path relative to the project"])

    def test_path_not_a_string(self):
        self.assertEqual(len(self.messages({}, code=1, neighbours="neighbours:\n  acc: [x]\n")), 1)

    def test_folder_without_spine_project(self):
        self.assertEqual(self.messages({}, code=1, neighbours="neighbours:\n  acc: ../nowhere\n"),
                         ["neighbour 'acc' (../nowhere) holds no spine project: .spine/PROFILE.md is missing"])


@req("REQ-0162")
@criterion("US-0053", "AC-8")
class TextReferences(NeighbourTest):
    def text(self, body: str, neighbours: str = None) -> list:
        return [f.message for f in self.check({STORY_PATH: self.story(body="\n" + body + "\n")}, neighbours)
                if f.code == 3]

    def test_resolves(self):
        self.assertEqual(self.text("Answered by acc:US-0012 and acc:ADR-0022, see acc:E-ACC."), [])

    def test_id_missing(self):
        found = self.text("Answered by acc:US-0099.")
        line = (self.root / STORY_PATH).read_text(encoding="utf-8").splitlines().index("Answered by acc:US-0099.") + 1
        self.assertEqual(found,
                         [f"line {line}: the text refers to 'acc:US-0099', which does not exist in neighbour "
                          f"'acc' ({self.path})"])

    def test_neighbour_not_named(self):
        self.assertEqual(len(self.text("Answered by hub:ADR-0043.")), 1)

    def test_free_text_stays_unchecked(self):
        self.assertEqual(self.text("As hub ADR-0043 and acceptance US-0099 say; see https://example.org/x:US-0001."),
                         [])

    def test_code_stays_unchecked(self):
        self.assertEqual(self.text("Write `decisions: [hub:ADR-0043]`.\n\n```\nsuperseded_by: x:US-0099\n```"), [])

    def test_project_without_neighbours(self):
        self.assertEqual(len(self.text("Answered by acc:US-0012.", neighbours="")), 1)

    def test_local_requirement_not_read_from_a_neighbour_reference(self):
        # acc:REQ-0050 in a criterion is not REQ-0050 of the project (which does not exist here)
        body = "## Acceptance criteria\n\n| Criterion | Text | Refined by |\n| --- | --- | --- |\n" \
               "| AC-1 | Guided as in acc:REQ-0050. | — |"
        self.assertEqual(self.text(body), [])

    def test_renumber_keeps_references_to_a_neighbour(self):
        story = self.story(body="\nAs REQ-0001 and acc:REQ-0001 say.\n")
        self.write({PROFILE_PATH: self.profile(), STORY_PATH: story})
        renumber.run(project.load(self.root), "REQ-0001", "REQ-0002")
        self.assertIn("As REQ-0002 and acc:REQ-0001 say.", (self.root / STORY_PATH).read_text(encoding="utf-8"))


@req("REQ-0163")
@criterion("US-0053", "AC-7")
class SupersededByNeighbour(NeighbourTest):
    def superseded(self, successor: str) -> dict:
        story = self.story(("status: open", f"status: superseded\nsuperseded_by: {successor}"))
        return {STORY_PATH: story}

    def test_story_superseded_by_story_of_a_neighbour(self):
        self.assertEqual(self.check(self.superseded("acc:US-0012")), [])

    def test_requirement_superseded_by_requirement_of_a_neighbour(self):
        requirement = replace(REQUIREMENT, "status: planned", "status: superseded\nsuperseded_by: acc:REQ-0050")
        story = self.story(("status: open", "status: superseded\nsuperseded_by: acc:US-0012"))
        self.assertEqual(self.check({REQ_PATH: requirement, STORY_PATH: story}), [])

    def test_successor_missing(self):
        self.assertEqual([f.code for f in self.check(self.superseded("acc:US-0099"))], [3])

    def test_successor_of_unnamed_neighbour(self):
        self.assertEqual([f.code for f in self.check(self.superseded("acc:US-0012"), neighbours="")], [3])

    def test_successor_decision_still_proposed(self):
        self.assertEqual([f.message for f in self.check(self.superseded("acc:ADR-0023")) if f.code == 35],
                         ["superseded by acc:ADR-0023, which is proposed"])

    def test_successor_decision_accepted(self):
        self.assertEqual(self.check(self.superseded("acc:ADR-0022")), [])

    def test_without_successor(self):
        story = self.story(("status: open", "status: superseded"))
        self.assertEqual([f.code for f in self.check({STORY_PATH: story})], [7])


@req("REQ-0164")
@criterion("US-0053", "AC-9")
class LinksToNeighbours(NeighbourTest):
    def rendered(self, files: dict) -> dict:
        self.write({PROFILE_PATH: self.profile(), **files})
        render.run(project.load(self.root))
        return {rel: (self.root / rel).read_text(encoding="utf-8") for rel in files}

    def link(self, rel: str, start: str) -> str:
        return Path(os.path.relpath(self.nb / rel, (self.root / start).parent)).as_posix()

    def test_epic_and_requirements_of_a_story(self):
        story = self.story(("epic: E-CORE", "epic: acc:E-ACC"),
                           ("requirements: [REQ-0001]", "requirements: [REQ-0001, acc:REQ-0050]"))
        text = self.rendered({STORY_PATH: story})[STORY_PATH]
        self.assertIn(f"Epic [acc:E-ACC]({self.link('docs/01-goals/epics/E-ACC.md', STORY_PATH)}) — Acceptance",
                      text)
        self.assertIn(f"| [acc:REQ-0050]({self.link('docs/01-goals/requirements/REQ-0050.md', STORY_PATH)}) | MUST "
                      f"| The tool shall guide. | implemented |", text)
        self.assertIn("| [REQ-0001](../requirements/REQ-0001.md) |", text)

    def test_decisions_in_the_context_of_a_requirement(self):
        requirement = replace(REQUIREMENT, "source:", "decisions: [acc:ADR-0022]\nsource:")
        text = self.rendered({REQ_PATH: requirement})[REQ_PATH]
        self.assertIn(f"follows from: [acc:ADR-0022]({self.link('docs/09-decisions/ADR-0022.md', REQ_PATH)})", text)

    def test_links_resolve_and_regions_are_current(self):
        story = self.story(("epic: E-CORE", "epic: acc:E-ACC"),
                           ("requirements: [REQ-0001]", "requirements: [REQ-0001, acc:REQ-0050]"))
        requirement = replace(REQUIREMENT, "source:", "decisions: [acc:ADR-0022]\nsource:")
        self.assertEqual(self.check({STORY_PATH: story, REQ_PATH: requirement}), [])

    def test_hand_written_text_unchanged(self):
        body = "\nAnswered by acc:US-0012 and [acc:ADR-0022](elsewhere.md); as hub ADR-0043 says.\n"
        story = self.story(body=body)
        text = self.rendered({STORY_PATH: story})[STORY_PATH]
        self.assertIn(body, text)
