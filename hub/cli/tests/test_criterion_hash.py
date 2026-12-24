"""A verdict of the acceptance does not hold silently for a changed text of its criterion (US-0045,
STANDARD 3.3): the fingerprint of the criterion's text at the verdict (`criterion_hash`), compared
with today's text.

The tests build a project and drive the command lines a person and the skills use: the checker
(`query`, `render`, `check`) and, for the transfer and the renewal, the command line of acceptance,
which is delivered with spine (system level, ADR-0043).
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from support import PROFILE, STORY, ProjectTest, criterion, replace

from docspine import criteria
from docspine.__main__ import main

HUB_CLI = Path(__file__).resolve().parents[1]
ACCEPTANCE_CLI = HUB_CLI.parents[1] / "acceptance" / "cli"
STORY_PATH = "docs/01-goals/stories/US-0001.md"
RUNS = "acceptance/runs/req-results.json"
PROTOCOL = "acceptance/protocols/2026-10-12-acceptance.docx"
ENVIRONMENT = "pc"
TEXT = "The order shows up in the list."
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def story(text: str = TEXT, status: str = "verified", language: str = "en", refined: str = "—") -> str:
    heading, columns = (("## Akzeptanzkriterien", "| Kriterium | Text | Verfeinert durch |") if language == "de"
                        else ("## Acceptance criteria", "| Criterion | Text | Refined by |"))
    head = replace(STORY, "requirements: [REQ-0001]", "requirements: []")
    head = replace(head, "status: open", f"status: {status}")
    return f"{head}\n{heading}\n\n{columns}\n| --- | --- | --- |\n| AC-1 | {text} | {refined} |\n"


def verdict(result: str = "passed", text: str = None, execution: str = "manual") -> dict:
    """A verdict of the acceptance on AC-1, with the fingerprint of `text` (None: without one)."""
    out = {"story": "US-0001", "criterion": "AC-1", "result": result, "test": f"{ENVIRONMENT}: {PROTOCOL}",
           "level": "acceptance", "execution": execution}
    if text is not None:
        out["criterion_hash"] = criteria.fingerprint(text)
    return out


def gate_result() -> dict:
    return {"story": "US-0001", "criterion": "AC-1", "result": "passed", "test": "ui.OrderWindowTest", "level": "system"}


class HashTest(ProjectTest):
    def write_project(self, *verdicts: dict, text: str = TEXT, status: str = "verified", language: str = "en") -> None:
        profile = PROFILE if language == "en" else PROFILE.replace("language: en", "language: de")
        self.files = {".spine/PROFILE.md": profile, STORY_PATH: story(text, status, language),
                      "req-results.json": json.dumps({"results": [gate_result()]})}
        if verdicts:  # the protocol behind the verdicts, linked in the cell
            self.files.update({RUNS: json.dumps({"results": list(verdicts)}), PROTOCOL: "the filled protocol"})
        self.write(self.files)

    def checked(self) -> list:
        return self.findings(self.files)

    def rechecked(self) -> list:
        """render and check on the project as it is now, without writing it again."""
        from docspine import check, project, render
        render.run(project.load(self.root))
        return check.run(project.load(self.root))

    def row(self) -> str:
        return next(line for line in (self.root / STORY_PATH).read_text(encoding="utf-8").splitlines()
                    if line.startswith("| AC-1 "))

    def cell(self) -> str:
        return self.row().rstrip(" |").rsplit(" | ", 1)[1]

    def cli(self, *argv: str):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--root", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()

    # ---- the command line of acceptance, as the skill spine-accept-guide calls it ------------

    def acc(self, *args: str) -> subprocess.CompletedProcess:
        env = dict(os.environ, PYTHONPATH=str(ACCEPTANCE_CLI), ACCSPINE_DOCSPINE_CLI=str(HUB_CLI))
        run = subprocess.run([sys.executable, "-m", "accspine", "--root", str(self.root), *args],
                             capture_output=True, text=True, env=env, cwd=self.root)
        self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
        return run

    def stored(self) -> list:
        return json.loads((self.root / RUNS).read_text(encoding="utf-8"))["results"]

    def filled_protocol(self, result: str = "ok") -> str:
        """A protocol from the template of acceptance, filled in as a person does: `result` in AC-1."""
        out = self.acc("uat-protocol", "--story", "US-0001", "--commit", "abc1234", "--date", "2026-10-12",
                       "--tester", "Erika", "--environment", ENVIRONMENT)
        rel = out.stdout.split("written: ", 1)[1].splitlines()[0].strip()
        path = self.root / rel
        with zipfile.ZipFile(path) as z:
            parts = {n: z.read(n) for n in z.namelist()}
        for prefix, uri in (("w", W[1:-1]), ("r", "http://schemas.openxmlformats.org/officeDocument/2006/relationships")):
            ET.register_namespace(prefix, uri)
        root = ET.fromstring(parts["word/document.xml"])
        for tr in root.iter(f"{W}tr"):
            tcs = tr.findall(f"{W}tc")
            first = "".join(t.text or "" for t in tcs[0].iter(f"{W}t")) if tcs else ""
            if len(tcs) >= 4 and first.startswith("US-0001 AC-1"):
                paragraph = tcs[2].find(f"{W}p")
                run = ET.SubElement(paragraph, f"{W}r")
                ET.SubElement(run, f"{W}t").text = result
        parts["word/document.xml"] = ET.tostring(root, xml_declaration=True, encoding="UTF-8")
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in parts.items():
                z.writestr(name, data)
        return rel


class Fingerprint(HashTest):
    """The normalisation of the text before the fingerprint (STANDARD 3.3)."""

    def test_same_text_same_fingerprint(self):
        self.assertEqual(criteria.fingerprint(TEXT), criteria.fingerprint(TEXT))
        self.assertRegex(criteria.fingerprint(TEXT), r"^[0-9a-f]{16}$")

    def test_whitespace_does_not_count(self):
        self.assertEqual(criteria.fingerprint("The order  shows up\tin the list. "), criteria.fingerprint(TEXT))

    def test_other_words_other_fingerprint(self):
        self.assertNotEqual(criteria.fingerprint("The order shows up in the list of open orders."),
                            criteria.fingerprint(TEXT))

    def test_refined_by_does_not_count(self):
        """The column Refined by is no part of the text: a refinement leaves the verdict valid."""
        self.write({STORY_PATH: story(refined="REQ-0001")})
        found = json.loads(self.cli("query", "story")[1])[0]["criteria"][0]
        self.assertEqual(found["criterion_hash"], criteria.fingerprint(TEXT))


@criterion("US-0045", "AC-2")
class HashAtTheVerdict(HashTest):
    def test_query_gives_the_fingerprint_of_each_criterion(self):
        self.write_project()
        found = json.loads(self.cli("query", "story")[1])[0]["criteria"]
        self.assertEqual([(c["id"], c["criterion_hash"]) for c in found], [("AC-1", criteria.fingerprint(TEXT))])

    def test_transfer_writes_the_fingerprint(self):
        self.write_project()
        # a criterion a person accepts gets a row of its own in the protocol (ADR-0056)
        self.write({STORY_PATH: replace(story(), "status: verified", "status: verified\naccepted_by_person: [AC-1]")})
        rel = self.filled_protocol("ok")
        self.acc("uat-read", rel, "--write")
        self.assertEqual([(e["criterion"], e["result"], e.get("criterion_hash")) for e in self.stored()],
                         [("AC-1", "passed", criteria.fingerprint(TEXT))])

    def test_check_compares_it_with_todays_text(self):
        self.write_project(verdict(text=TEXT))
        self.assertEqual(self.checked(), [])
        self.assertEqual(self.cell(), "✅ proven · manual · pc: [acceptance/protocols/2026-10-12-acceptance.docx]"
                                      "(../../../acceptance/protocols/2026-10-12-acceptance.docx)")
        self.write_project(verdict(text="The order appears."))
        self.checked()
        self.assertTrue(self.cell().startswith("⚠️ text changed"), self.cell())


@criterion("US-0045", "AC-4")
class NotProvenWhenChanged(HashTest):
    def test_cell_shows_text_changed(self):
        self.write_project(verdict(text="The order appears."))
        self.assertEqual(self.checked(), [])
        self.assertTrue(self.cell().startswith("⚠️ text changed · manual"), self.cell())

    def test_in_german(self):
        self.write_project(verdict(text="Die Bestellung erscheint."), text="Die Bestellung erscheint in der Liste.",
                           language="de")
        self.checked()
        self.assertTrue(self.cell().startswith("⚠️ Text geändert · manuell"), self.cell())

    def test_not_proven_in_acceptance(self):
        from docspine import check, project
        self.write_project(verdict(text="The order appears."))
        loaded = project.load(self.root)
        state = check.criteria_status(loaded, loaded.by_id("story")["US-0001"])["AC-1"]
        self.assertEqual(state, {"gate": "proven", "acceptance": "changed"})

    def test_changed_text_wins_over_a_green_result_without_fingerprint(self):
        self.write_project(verdict(text="The order appears."), verdict(execution="automated"))
        self.checked()
        self.assertTrue(self.cell().startswith("⚠️ text changed"), self.cell())

    def test_gate_unchanged(self):
        self.write_project(verdict(text="The order appears."))
        self.checked()
        self.assertIn(f"| AC-1 | {TEXT} | — | ✅ proven | ⚠️ text changed", self.row())

    def test_result_without_fingerprint_counts_as_before(self):
        self.write_project(verdict())
        self.assertEqual(self.checked(), [])
        self.assertTrue(self.cell().startswith("✅ proven · manual"), self.cell())

    def test_whitespace_alone_changes_nothing(self):
        self.write_project(verdict(text=TEXT), text="The order  shows up in the list.")
        self.checked()
        self.assertTrue(self.cell().startswith("✅ proven"), self.cell())


@criterion("US-0045", "AC-1")
class Reported(HashTest):
    def test_verified_story_shows_it_without_a_new_error(self):
        self.write_project(verdict(text="The order appears."))
        self.assertEqual(self.checked(), [])
        self.assertIn("⚠️ text changed", self.row())

    def test_validated_story_is_error_26(self):
        self.write_project(verdict(text="The order appears."), status="validated")
        # accepted by a person (ADR-0056): the verdict for another text proves nothing
        path = self.root / STORY_PATH
        path.write_text(path.read_text(encoding="utf-8").replace("status: validated", "status: validated\n"
                                                                 "accepted_by_person: [AC-1]", 1), encoding="utf-8")
        self.files[STORY_PATH] = path.read_text(encoding="utf-8")
        findings = self.checked()
        self.assertEqual([f.code for f in findings], [26])
        self.assertIn("AC-1", findings[0].message)
        self.assertIn("text changed since the verdict", findings[0].message)

    def test_validated_story_with_matching_fingerprint_is_fine(self):
        self.write_project(verdict(text=TEXT), status="validated")
        self.assertEqual(self.checked(), [])


@criterion("US-0045", "AC-3")
class Renewed(HashTest):
    def test_rehash_lists_and_renews_after_approval(self):
        self.write_project(verdict(text="The order appear in the list."))
        listed = json.loads(self.acc("uat-rehash", "US-0001", "AC-1").stdout)
        self.assertEqual([(s["criterion"], s["test"]) for s in listed["stale"]],
                         [("US-0001 AC-1", f"{ENVIRONMENT}: {PROTOCOL}")])
        self.assertEqual(self.stored()[0]["criterion_hash"], criteria.fingerprint("The order appear in the list."))
        self.acc("uat-rehash", "US-0001", "AC-1", "--write")
        self.assertEqual(self.stored()[0]["criterion_hash"], criteria.fingerprint(TEXT))
        self.assertEqual(self.rechecked(), [])
        self.assertTrue(self.cell().startswith("✅ proven · manual"), self.cell())

    def test_new_id_when_the_content_changed(self):
        """A criterion whose content changed gets a new ID; the verdicts of the old ID go, the new
        one has no verdict and shows no test."""
        self.write_project(verdict(text=TEXT))
        self.write({STORY_PATH: story().replace(f"| AC-1 | {TEXT} |", "| AC-2 | Cancelled orders show up too. |")})
        rel = self.filled_protocol_for_nothing()
        out = json.loads(self.acc("uat-read", rel, "--write").stdout)
        self.assertEqual(out["transfer"]["dropped"], ["US-0001 AC-1"])
        self.assertEqual(self.stored(), [])

    def filled_protocol_for_nothing(self) -> str:
        """A retest protocol of the story, with nothing filled in."""
        out = self.acc("uat-protocol", "--story", "US-0001", "--retest", "--commit", "abc1234", "--date", "2026-10-13",
                       "--environment", ENVIRONMENT)
        return out.stdout.split("written: ", 1)[1].splitlines()[0].strip()
