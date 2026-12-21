"""Single acceptance criteria superseded by another story (US-0101): `supersedes_criteria` at the
new story frees the criteria it names from their proof, once the new story is released."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path

from support import REQUIREMENT, STORY, ProjectTest, criterion, replace

from docspine import check, project, render
from docspine.__main__ import main

ROOT = Path(__file__).resolve().parents[3]
OLD_PATH = "docs/01-goals/stories/US-0001.md"
NEW_PATH = "docs/01-goals/stories/US-0002.md"
REQ_PATH = "docs/01-goals/requirements/REQ-0001.md"


def story(ident: str, status: str, rows, extra: str = "") -> str:
    text = replace(replace(STORY, "id: US-0001", f"id: {ident}"), "requirements: [REQ-0001]", "requirements: []")
    text = replace(text, "status: open", f"status: {status}{extra}")
    return (text + "\n## Acceptance criteria\n\n| Criterion | Text | Refined by |\n|---|---|---|\n"
            + "\n".join(f"| {ac} | {t} | — |" for ac, t in rows) + "\n")


OLD_ROWS = [("AC-1", "Shows up."), ("AC-2", "Is sorted by date.")]


def results(*criteria_: str) -> str:
    return json.dumps({"results": [{"story": "US-0001", "criterion": c, "result": "passed", "level": "system"}
                                   for c in criteria_]})


class Superseded(ProjectTest):
    """US-0001 is verified; its AC-2 lost its test, because US-0002 removes sorting by date."""

    def files(self, new_status: str = "planned", refs: str = "[US-0001 AC-2]", old_status: str = "verified",
              old_rows=OLD_ROWS) -> dict:
        return {REQ_PATH: None, OLD_PATH: story("US-0001", old_status, old_rows),
                NEW_PATH: story("US-0002", new_status, [("AC-1", "Sorted by name.")],
                                f"\nsupersedes_criteria: {refs}" if refs else ""),
                "req-results.json": results("AC-1")}

    def setUp(self):
        super().setUp()
        (self.root / REQ_PATH).parent.mkdir(parents=True, exist_ok=True)

    def write(self, files, base=True):
        out = super().write(files, base)
        for rel, text in files.items():   # None removes the file of the base project
            if text is None and (self.root / rel).exists():
                (self.root / rel).unlink()
        return out

    def found(self, files: dict):
        return self.findings(files)

    def loaded(self, files: dict):
        self.write(files)
        render.run(project.load(self.root))
        return project.load(self.root)

    @criterion("US-0101", "AC-1", "AC-2")
    def test_released_story_frees_the_criterion_from_its_proof(self):
        self.assertIn(34, self.codes(self.files(refs="")))
        for status in ("planned", "in-progress", "verified", "validated"):
            with self.subTest(status=status):
                found = self.found(self.files(new_status=status))
                self.assertFalse([f for f in found if f.path == OLD_PATH and f.code in (22, 26, 34)], found)

    @criterion("US-0101", "AC-2")
    def test_render_writes_superseded_into_the_cells(self):
        self.loaded(self.files())
        text = (self.root / OLD_PATH).read_text(encoding="utf-8")
        self.assertIn("| AC-2 | Is sorted by date. | — | ↪ superseded by US-0002 |", text)
        self.assertIn("| AC-1 | Shows up. | — | ✅ proven |", text)

    @criterion("US-0101", "AC-2")
    def test_validated_story_needs_no_acceptance_for_it(self):
        files = self.files(old_status="validated")
        files["acceptance/runs/req-results.json"] = json.dumps({"results": [
            {"story": "US-0001", "criterion": "AC-1", "result": "passed", "level": "acceptance",
             "execution": "manual", "test": "local: acceptance/protocols/p.md"}]})
        codes = {f.code for f in self.found(files) if f.path == OLD_PATH}
        self.assertNotIn(26, codes)
        self.assertNotIn(34, codes)

    @criterion("US-0101", "AC-2")
    def test_open_question_superseded_is_no_error(self):
        rows = [("AC-1", "Shows up."), ("AC-2", "UNKNOWN — open question: sorted?")]
        self.assertIn(22, self.codes(self.files(refs="", old_rows=rows)))
        self.assertNotIn(22, self.codes(self.files(old_rows=rows)))

    @criterion("US-0101", "AC-4")
    def test_withdrawn_or_gone_story_frees_nothing(self):
        for status in ("open", "superseded"):
            with self.subTest(status=status):
                self.assertIn(34, {f.code for f in self.found(self.files(new_status=status)) if f.path == OLD_PATH})

    @criterion("US-0101", "AC-3")
    def test_unknown_entries_are_reported(self):
        for refs, why in (("[US-0001 AC-9]", "names AC-9, which US-0001 does not have"),
                          ("[US-0009 AC-1]", "names US-0009, which does not exist"),
                          ("[US-0002 AC-1]", "names a criterion of the story itself"),
                          ("[US-0001/AC-2]", "is not of the form 'US-NNNN AC-n'")):
            with self.subTest(refs=refs):
                found = [f for f in self.found(self.files(refs=refs)) if f.code == 43]
                self.assertEqual([f.path for f in found], [NEW_PATH])
                self.assertIn(why, found[0].message)

    @criterion("US-0101", "AC-5")
    def test_query_story_names_the_superseding_story(self):
        self.write(self.files())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(["--root", str(self.root), "query", "story"])
        old = next(s for s in json.loads(out.getvalue()) if s["id"] == "US-0001")
        self.assertEqual([(c["id"], c["superseded_by"]) for c in old["criteria"]],
                         [("AC-1", None), ("AC-2", "US-0002")])

    @criterion("US-0101", "AC-6")
    def test_hint_when_every_criterion_is_superseded(self):
        loaded = self.loaded(self.files(refs="[US-0001 AC-1, US-0001 AC-2]"))
        check.run(loaded)
        self.assertIn("criteria-superseded: docs/01-goals/stories/US-0001.md: every criterion of US-0001 is "
                      "superseded (by US-0002); retire it: decide retire US-0001 --by US-0002", loaded.warnings)
        loaded = self.loaded(self.files())
        check.run(loaded)
        self.assertFalse([w for w in loaded.warnings if w.startswith("criteria-superseded")])


class Release(ProjectTest):
    """decide release refuses a story whose supersedes_criteria names no criterion (US-0101 AC-3)."""

    def cli(self, *argv: str):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--root", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()

    def prepare(self, refs: str) -> None:
        self.commit({REQ_PATH: replace(REQUIREMENT, "status: planned", "status: proposed"),
                     OLD_PATH: story("US-0001", "open", OLD_ROWS),
                     NEW_PATH: story("US-0002", "open", [("AC-1", "Sorted by name.")], f"\nsupersedes_criteria: {refs}")})
        self.cli("render")
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", "rendered")

    @criterion("US-0101", "AC-3")
    def test_release_refused_for_an_unknown_criterion(self):
        self.prepare("[US-0001 AC-9]")
        before = (self.root / NEW_PATH).read_text(encoding="utf-8")
        code, _, err = self.cli("decide", "release", "US-0002")
        self.assertEqual(code, 2)
        self.assertIn("names AC-9, which US-0001 does not have", err)
        self.assertIn("nothing written", err)
        self.assertEqual((self.root / NEW_PATH).read_text(encoding="utf-8"), before)

    @criterion("US-0101", "AC-1")
    def test_release_with_known_criteria(self):
        self.prepare("[US-0001 AC-2]")
        code, out, err = self.cli("decide", "release", "US-0002")
        self.assertNotEqual(code, 2, err)
        self.assertIn("commit message: spec: US-0002 released for building", out)

    @criterion("US-0101", "AC-8")
    def test_standard_method_and_changelog(self):
        flat = lambda rel: " ".join((ROOT / rel).read_text(encoding="utf-8").split())
        standard = flat("hub/standard/en/STANDARD.md")
        self.assertIn("supersedes_criteria: [US-NNNN AC-n]", standard)
        self.assertIn("A superseded criterion needs no proof", standard)
        self.assertIn("`superseded-criterion-unknown`", standard)
        self.assertIn("supersedes_criteria", flat("specification/standard/en/METHOD.md"))
        changelog = (ROOT / "hub/CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("hub US-0101", changelog[:changelog.index("## 0.61")])
