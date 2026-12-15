"""A story names the stories it cannot be built without: depends_on (hub ADR-0053, US-0082)."""

from __future__ import annotations

import contextlib
import io
import json

from support import STORY, ProjectTest, criterion, replace
from test_neighbours import NeighbourTest

from docspine import project, render
from docspine.__main__ import main


def story(n: int, status: str = "open", depends_on: str = None, extra: str = "") -> str:
    text = STORY.replace("US-0001", f"US-{n:04d}").replace("First story", f"Story {n}")
    text = replace(text, "status: open", f"status: {status}")
    if depends_on is not None:
        text = replace(text, "requirements: [REQ-0001]", f"requirements: [REQ-0001]\ndepends_on: {depends_on}")
    return text.replace("---\n\nAs", f"{extra}---\n\nAs", 1) if extra else text


def path(n: int) -> str:
    return f"docs/01-goals/stories/US-{n:04d}.md"


class PrerequisiteTest(ProjectTest):
    def cli(self, *argv: str):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--root", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()

    def checked(self, files: dict):
        """(exit code, warning lines, output) of render and check on the project."""
        self.write(files)
        render.run(project.load(self.root))
        code, out, err = self.cli("check")
        return code, [l[len("warning: "):] for l in out.splitlines() if l.startswith("warning: ")], out + err


class Field(PrerequisiteTest):
    @criterion("US-0082", "AC-1")
    def test_known_story_is_no_error(self):
        self.assertEqual(self.codes({path(2): story(2, depends_on="[US-0001]")}), [])

    @criterion("US-0082", "AC-1")
    def test_unknown_story_is_error_3(self):
        findings = self.findings({path(2): story(2, depends_on="[US-0009]")})
        self.assertEqual([(f.code, f.message) for f in findings],
                         [(3, "'depends_on' refers to story 'US-0009', which does not exist")])

    @criterion("US-0082", "AC-1")
    def test_not_a_story_is_error_3(self):
        self.assertEqual(self.codes({path(2): story(2, depends_on="[REQ-0001]")}), [3])


class NeighbourField(NeighbourTest):
    @criterion("US-0082", "AC-1")
    def test_story_of_a_neighbour(self):
        self.assertEqual(self.codes({".spine/PROFILE.md": self.profile(),
                                     path(2): story(2, depends_on="[acc:US-0012]")}), [])

    @criterion("US-0082", "AC-1")
    def test_unknown_story_of_a_neighbour(self):
        self.assertEqual(self.codes({".spine/PROFILE.md": self.profile(),
                                     path(2): story(2, depends_on="[acc:US-0013]")}), [3])


class Cycles(PrerequisiteTest):
    @criterion("US-0082", "AC-2")
    def test_story_names_itself(self):
        findings = self.findings({STORY_PATH_1: story(1, depends_on="[US-0001]")})
        self.assertEqual([(f.code, f.path, f.message) for f in findings],
                         [(39, STORY_PATH_1, "depends_on forms a cycle: US-0001 → US-0001")])

    @criterion("US-0082", "AC-2")
    def test_cycle_named_in_its_order_once(self):
        findings = self.findings({STORY_PATH_1: story(1, depends_on="[US-0003]"),
                                  path(2): story(2, depends_on="[US-0001]"),
                                  path(3): story(3, depends_on="[US-0002]"),
                                  path(4): story(4, depends_on="[US-0002]")})
        self.assertEqual([(f.code, f.message) for f in findings],
                         [(39, "depends_on forms a cycle: US-0001 → US-0003 → US-0002 → US-0001")])

    @criterion("US-0082", "AC-2")
    def test_chain_without_cycle(self):
        self.assertEqual(self.codes({path(2): story(2, depends_on="[US-0001]"),
                                     path(3): story(3, depends_on="[US-0001, US-0002]")}), [])

    @criterion("US-0082", "AC-2")
    def test_rule_explained(self):
        code, out, _ = self.cli("explain", "dependency-cycle")
        self.assertEqual(code, 0)
        self.assertIn("cycle", out)


STORY_PATH_1 = path(1)


class Hints(PrerequisiteTest):
    @criterion("US-0082", "AC-3")
    def test_planned_story_waits_on_open_one(self):
        code, warnings, out = self.checked({path(2): story(2, "planned", "[US-0001]")})
        self.assertEqual(code, 0, out)
        self.assertEqual(warnings, [f"prerequisite-open: {path(2)}: US-0002 is planned, but its prerequisite US-0001 is open"])

    @criterion("US-0082", "AC-3")
    def test_open_story_gets_no_hint(self):
        code, warnings, out = self.checked({path(2): story(2, "open", "[US-0001]")})
        self.assertEqual((code, warnings), (0, []), out)

    @criterion("US-0082", "AC-3")
    def test_planned_on_planned_prerequisite(self):
        code, warnings, out = self.checked({STORY_PATH_1: story(1, "planned"),
                                            path(2): story(2, "in-progress", "[US-0001]")})
        self.assertEqual(code, 0, out)
        self.assertEqual([w.split(":")[0] for w in warnings], ["prerequisite-open"])

    @criterion("US-0082", "AC-4")
    def test_superseded_prerequisite(self):
        code, warnings, out = self.checked({STORY_PATH_1: story(1, "superseded", extra="superseded_by: US-0003\n"),
                                            path(2): story(2, "open", "[US-0001]"),
                                            path(3): story(3)})
        self.assertEqual(code, 0, out)
        self.assertEqual(warnings, [f"prerequisite-gone: {path(2)}: US-0002 depends on US-0001, "
                                    "which is superseded; update depends_on"])


class Query(PrerequisiteTest):
    def query(self, *argv: str) -> dict:
        code, out, err = self.cli("query", "story", *argv)
        self.assertEqual(code, 0, err)
        return {i["id"]: (i["depends_on"], i["waiting"]) for i in json.loads(out)}

    @criterion("US-0082", "AC-5")
    def test_prerequisites_with_status_and_waiting(self):
        self.write({path(2): story(2, "planned", "[US-0001]"), path(3): story(3)})
        self.assertEqual(self.query(), {"US-0001": ([], False),
                                        "US-0002": ([{"id": "US-0001", "status": "open"}], True),
                                        "US-0003": ([], False)})

    @criterion("US-0082", "AC-5")
    def test_unreadable_prerequisite_waits(self):
        self.write({path(2): story(2, "planned", "[US-0009]")})
        self.assertEqual(self.query()["US-0002"], ([{"id": "US-0009", "status": None}], True))

    @criterion("US-0082", "AC-5")
    def test_verified_prerequisite_does_not_wait(self):
        import docspine.api as api
        from docspine.project import load
        self.write({path(2): story(2, "planned", "[US-0001]")})
        proj = load(self.root)
        proj.by_id("story")["US-0001"].fm["status"] = "validated"
        item = [i for i in json.loads(api.query(proj, "story")) if i["id"] == "US-0002"][0]
        self.assertEqual((item["depends_on"], item["waiting"]), ([{"id": "US-0001", "status": "validated"}], False))

    @criterion("US-0082", "AC-6")
    def test_at_a_ref_reads_the_prerequisite_there(self):
        self.commit({path(2): story(2, "planned", "[US-0001]")})
        self.run_git("tag", "before")
        self.commit({STORY_PATH_1: story(1, "planned")})
        self.write({STORY_PATH_1: story(1, "in-progress")})
        self.assertEqual(self.query("--at", "before")["US-0002"], ([{"id": "US-0001", "status": "open"}], True))
        self.assertEqual(self.query("--at", "HEAD")["US-0002"], ([{"id": "US-0001", "status": "planned"}], True))
        self.assertEqual(self.query()["US-0002"], ([{"id": "US-0001", "status": "in-progress"}], True))


class Overview(PrerequisiteTest):
    @criterion("US-0082", "AC-7")
    def test_waits_for_in_head_and_overview(self):
        self.write({path(2): story(2, "planned", "[US-0001]"), path(3): story(3, "open", "[US-0002]")})
        render.run(project.load(self.root))
        head = (self.root / path(3)).read_text(encoding="utf-8")
        self.assertIn("Status: ⚪ open · waits for: US-0002", head)
        overview = (self.root / "docs/01-goals/README.md").read_text(encoding="utf-8")
        self.assertIn("waits for: US-0001", overview)
        self.assertIn("waits for: US-0002", overview)

    @criterion("US-0082", "AC-7")
    def test_no_wait_once_built(self):
        self.write({path(2): story(2, "open", "[US-0001]")})
        proj = project.load(self.root)
        proj.by_id("story")["US-0001"].fm["status"] = "verified"
        self.assertNotIn("waits for", render.story_status(proj, proj.by_id("story")["US-0002"]))
