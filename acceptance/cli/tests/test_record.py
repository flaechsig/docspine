"""Verdicts per criterion without a protocol document (US-0013): `uat-record` takes them as JSON,
writes a protocol in Markdown and transfers them by the rules of `uat-read --write`.

The tests run the command on the command line in a product project, as a tool that writes for the
person does (system level, hub ADR-0043)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from typing import List, Optional

from support import criterion
from test_uat import CLI, ENVIRONMENT, RESULTS, UatTest, fingerprint, manual

AC1 = "Eine CSV-Datei der Hausbank wird importiert."
AC2 = "Eine kaputte Datei wird mit einem Hinweis abgelehnt."
PROTOCOL = "acceptance/protocols/2026-12-21-acceptance-US-0001.md"


def given(ac: str, verdict: str, text: str, note: str = "", hash_: Optional[str] = None) -> dict:
    return {"id": ac, "verdict": verdict, "note": note,
            "criterion_hash": fingerprint(text) if hash_ is None else hash_}


class RecordTest(UatTest):
    """Runs uat-record in the product project."""

    def verdicts(self, *criteria: dict, **fields) -> dict:
        data = {"story": "US-0001", "tester": "Erika Muster", "environment": ENVIRONMENT, "date": "2026-12-21",
                "criteria": list(criteria) or [given("AC-1", "ok", AC1), given("AC-2", "nicht ok", AC2, "kein Hinweis")]}
        data.update(fields)
        return {k: v for k, v in data.items() if v is not None}

    def record(self, data: dict, *args: str, stdin: bool = False, code: int = 0) -> subprocess.CompletedProcess:
        env = dict(os.environ, PYTHONPATH=str(CLI))
        if stdin:
            argv, feed = ["--input", "-"], json.dumps(data)
        else:
            path = self.root.parent / f"{self.root.name}-verdicts.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            self.addCleanup(path.unlink, missing_ok=True)
            argv, feed = ["--input", str(path)], None
        run = subprocess.run([sys.executable, "-m", "accspine", "--root", str(self.root), "uat-record", *argv, *args],
                             input=feed, capture_output=True, text=True, env=env, cwd=self.root)
        self.assertEqual(run.returncode, code, run.stderr + run.stdout)
        return run

    def report(self, data: dict, *args: str, **kw) -> dict:
        return json.loads(self.record(data, *args, **kw).stdout)

    def nothing_written(self) -> None:
        self.assertFalse((self.root / "acceptance/protocols").exists())
        self.assertFalse((self.root / RESULTS).exists())



class Record(RecordTest):
    @criterion("US-0013", "AC-1", "AC-3")
    def test_verdicts_from_a_file_transferred_with_the_protocol_as_test(self):
        report = self.report(self.verdicts())
        self.assertEqual(report["protocol"], PROTOCOL)
        self.assertEqual(self.stored(), [manual("US-0001", "AC-1", "passed", PROTOCOL),
                                         manual("US-0001", "AC-2", "failed", PROTOCOL)])
        self.assertEqual([e["criterion_hash"] for e in self.raw()], [fingerprint(AC1), fingerprint(AC2)])
        self.assertEqual(report["transfer"]["not_ready"], {"US-0001": ["AC-2"]})

    @criterion("US-0013", "AC-1", "AC-3")
    def test_verdicts_from_standard_input_and_story_ready(self):
        report = self.report(self.verdicts(given("AC-1", "ok", AC1), given("AC-2", "OK.", AC2)), stdin=True)
        self.assertEqual(report["transfer"]["ready"], ["US-0001"])
        self.assertEqual(len(self.raw()), 2)

    @criterion("US-0013", "AC-3")
    def test_same_rules_as_uat_read(self):
        older = "acceptance/protocols/2026-10-12-acceptance.docx"
        self.results(manual("US-0001", "AC-1", "passed", older), manual("US-0001", "AC-2", "passed", older),
                     manual("US-0002", "AC-1", "passed", older))
        report = self.report(self.verdicts(given("AC-1", "unsicher", AC1), given("AC-2", "nicht geprüft", AC2)))
        # unsure drops the earlier verdict and adds none; not checked changes nothing
        self.assertEqual(self.stored(), [manual("US-0001", "AC-2", "passed", older),
                                         manual("US-0002", "AC-1", "passed", older)])
        self.assertEqual(report["transfer"]["unsure"], ["US-0001 AC-1"])
        self.assertEqual(report["transfer"]["not_ready"], {"US-0001": ["AC-1"]})

    @criterion("US-0013", "AC-2")
    def test_protocol_in_markdown_with_header_and_one_row_per_criterion(self):
        self.record(self.verdicts())
        text = (self.root / PROTOCOL).read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Abnahme US-0001 — Kontoauszug importieren\n"), text)
        for line in ("| Datum | 2026-12-21 |", "| Prüfer | Erika Muster |", f"| Umgebung | {ENVIRONMENT} |",
                     "| Kriterium | Text | Fingerabdruck | Ergebnis | Anmerkung |",
                     f"| US-0001 AC-1 | {AC1} | `{fingerprint(AC1)}` | ok |  |",
                     f"| US-0001 AC-2 | {AC2} | `{fingerprint(AC2)}` | nicht ok | kein Hinweis |"):
            self.assertIn(line, text)
        self.assertIn("| Stand |", text)

    @criterion("US-0013", "AC-2")
    def test_existing_protocol_not_overwritten(self):
        self.record(self.verdicts())
        first = (self.root / PROTOCOL).read_text(encoding="utf-8")
        report = self.report(self.verdicts(given("AC-1", "ok", AC1), given("AC-2", "ok", AC2)))
        self.assertEqual(report["protocol"], "acceptance/protocols/2026-12-21-acceptance-US-0001-2.md")
        self.assertEqual((self.root / PROTOCOL).read_text(encoding="utf-8"), first)
        # the later protocol of the same day decides
        self.assertEqual([e["test"].split(": ", 1)[1] for e in self.raw()], [report["protocol"]] * 2)

    @criterion("US-0013", "AC-4")
    def test_changed_text_refused_with_todays_text_and_fingerprint(self):
        run = self.record(self.verdicts(given("AC-1", "ok", AC1),
                                        given("AC-2", "ok", "Eine kaputte Datei wird abgelehnt.")), code=2)
        self.assertEqual(json.loads(run.stdout)["text_changed"],
                         [{"criterion": "AC-2", "text": AC2, "criterion_hash": fingerprint(AC2),
                           "given": fingerprint("Eine kaputte Datei wird abgelehnt.")}])
        self.assertIn("nothing written", run.stderr)
        self.nothing_written()

    @criterion("US-0013", "AC-4")
    def test_missing_fingerprint_refused(self):
        run = self.record(self.verdicts(given("AC-1", "ok", AC1, hash_=""), given("AC-2", "ok", AC2)), code=2)
        self.assertEqual([c["criterion"] for c in json.loads(run.stdout)["text_changed"]], ["AC-1"])
        self.nothing_written()

    @criterion("US-0013", "AC-5")
    def test_faults_refused_with_reason(self):
        cases = [
            (self.verdicts(story="US-0009"), "no story US-0009"),
            (self.verdicts(given("AC-7", "ok", AC1)), "US-0001 has no criterion AC-7"),
            (self.verdicts(given("AC-1", "ok", AC1), given("AC-1", "ok", AC1)), "criterion given twice: AC-1"),
            (self.verdicts(given("AC-1", "vielleicht", AC1)), "verdict not one of ok, nicht ok, unsicher, nicht geprüft"),
            (self.verdicts(tester=""), "no tester given"),
            (self.verdicts(environment=None), "no environment given"),
            (self.verdicts(given("AC-1", "ok", "Ich benenne eine Kategorie um."), story="US-0003"),
             "US-0003 is open: only a verified or validated story is accepted"),
        ]
        for data, reason in cases:
            with self.subTest(reason=reason):
                run = self.record(data, code=2)
                self.assertIn(reason, run.stderr)
                self.assertIn("nothing written", run.stderr)
                self.nothing_written()

    @criterion("US-0013", "AC-6")
    def test_dry_run_writes_nothing(self):
        report = self.report(self.verdicts(), "--dry-run")
        self.assertFalse(report["written"])
        self.assertEqual(report["files"], [PROTOCOL, RESULTS])
        self.assertEqual(report["transfer"]["passed"], ["US-0001 AC-1"])
        self.assertEqual(report["transfer"]["failed"], ["US-0001 AC-2"])
        self.assertIn("message", report)
        self.nothing_written()

    @criterion("US-0013", "AC-7")
    def test_no_status_no_commit_and_a_message_without_spoke(self):
        git = lambda *a: subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.org", *a],
                                        cwd=self.root, capture_output=True, text=True, check=True).stdout
        git("init", "-q")
        git("add", "-A")
        git("commit", "-q", "-m", "start")
        story = (self.root / "docs/01-goals/stories/US-0001.md").read_text(encoding="utf-8")
        report = self.report(self.verdicts(given("AC-1", "ok", AC1), given("AC-2", "ok", AC2)))
        self.assertEqual(report["transfer"]["ready"], ["US-0001"])
        self.assertEqual((self.root / "docs/01-goals/stories/US-0001.md").read_text(encoding="utf-8"), story)
        self.assertEqual(report["message"], "acc: Abnahme US-0001 2026-12-21 übertragen (2 ok, 0 nicht ok, 0 unsicher)")
        self.assertNotIn("Spoke", report["message"])
        self.assertEqual(report["files"], [PROTOCOL, RESULTS])
        self.assertEqual(len(git("log", "--oneline").splitlines()), 1)
        self.assertIn("acceptance/", git("status", "--porcelain"))


# ---- the verdict on the story as a whole (hub ADR-0056, US-0013 AC-8) ---------------------------

# US-0001 with AC-1 by the gate and AC-2 by a person
KINDS = __import__("test_uat").KINDS
WHOLE = "US-0001 — die ganze Story (Rundgang)"


def whole(result: str) -> dict:
    return {"story": "US-0001", "result": result, "test": f"{ENVIRONMENT}: {PROTOCOL}", "level": "acceptance",
            "execution": "manual"}


@criterion("US-0013", "AC-8")
class StoryVerdict(RecordTest):
    def setUp(self):
        super().setUp()
        self.write({"docs/01-goals/stories/US-0001.md": KINDS}, base=False)

    def test_verdict_on_the_story_with_the_criteria_of_kind_person(self):
        report = self.report(self.verdicts(given("AC-2", "ok", AC2), story_verdict={"verdict": "ok", "note": "rund"}))
        self.assertEqual(self.stored(), [manual("US-0001", "AC-2", "passed", PROTOCOL), whole("passed")])
        self.assertEqual(report["transfer"]["stories"], {"US-0001": "passed"})
        self.assertEqual(report["transfer"]["ready"], ["US-0001"])

    def test_verdict_on_the_story_alone_and_what_is_still_missing(self):
        data = self.verdicts(story_verdict={"verdict": "ok"})
        del data["criteria"]
        report = self.report(data)
        self.assertEqual(self.stored(), [whole("passed")])
        self.assertEqual(report["transfer"]["not_ready"], {"US-0001": ["AC-2"]})

    def test_not_checked_changes_nothing(self):
        self.results(whole("passed"))
        report = self.report(self.verdicts(given("AC-2", "ok", AC2), story_verdict={"verdict": "nicht geprüft"}))
        self.assertEqual(report["transfer"]["stories"], {})
        self.assertIn(whole("passed"), self.stored())

    def test_row_in_the_protocol_and_the_message(self):
        report = self.report(self.verdicts(given("AC-2", "ok", AC2), story_verdict={"verdict": "ok", "note": "rund"}))
        text = (self.root / PROTOCOL).read_text(encoding="utf-8")
        self.assertIn("| US-0001 | die ganze Story (Rundgang) | — | ok | rund |", text)
        self.assertEqual(report["message"],
                         "acc: Abnahme US-0001 2026-12-21 übertragen (1 ok, 0 nicht ok, 0 unsicher; Story ok)")

    def test_story_of_kind_person_only_takes_a_verdict_on_the_story(self):
        self.write({"docs/01-goals/stories/US-0001.md": __import__("test_uat").US1}, base=False)
        report = self.report(self.verdicts(given("AC-1", "ok", AC1), given("AC-2", "ok", AC2),
                                           story_verdict={"verdict": "ok"}))
        self.assertEqual(report["transfer"]["ready"], ["US-0001"])

    def test_faults_refused(self):
        cases = [
            (self.verdicts(criteria=[]), "no criteria given and no story_verdict"),
            (self.verdicts(story_verdict={"verdict": "vielleicht"}), "story_verdict: „vielleicht“"),
            (self.verdicts(story_verdict="ok"), "story_verdict is an object"),
        ]
        for data, reason in cases:
            with self.subTest(reason=reason):
                run = self.record(data, code=2)
                self.assertIn(reason, run.stderr)
                self.nothing_written()
