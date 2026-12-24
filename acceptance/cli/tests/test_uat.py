"""The guided user acceptance test (ADR-0022, US-0012): `uat-protocol` writes a protocol from the
template, `uat-read` reads a filled one back and, with `--write`, transfers its verdicts.

Every test builds a product project and runs the commands on the command line in it, the way the
skill and the person do (system level, hub ADR-0043). A person filling in the document is played
by `fill`, which edits the cells of the document as a word processor would, runs split included.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from support import ProjectTest, criterion

CLI = Path(__file__).resolve().parents[1]
TEMPLATE = CLI.parent / "templates" / "protocol.docx"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
RESULTS = "acceptance/runs/req-results.json"

PROFILE = "---\nlanguage: de\n---\n"


def story(sid: str, title: str, status: str, criteria: List[Tuple[str, str]], person: bool = True) -> str:
    """A story whose criteria a person accepts one by one (hub ADR-0056), unless `person` is false."""
    rows = "".join(f"| {c} | {t} | — |\n" for c, t in criteria)
    kinds = f"accepted_by_person: [{', '.join(c for c, _ in criteria)}]\n" if person and criteria else ""
    return (f"---\nid: {sid}\ntitle: {title}\nepic: E-X\nrequirements: []\nstatus: {status}\n{kinds}---\n\n"
            f"Als Kassenwart möchte ich {title.lower()}.\n\n## Akzeptanzkriterien\n\n"
            f"| Kriterium | Text | Verfeinert durch |\n| --- | --- | --- |\n{rows}")


US1 = story("US-0001", "Kontoauszug importieren", "verified", [
    ("AC-1", "Eine CSV-Datei der Hausbank wird importiert."),
    ("AC-2", "Eine kaputte Datei wird mit einem Hinweis abgelehnt.")])
US2 = story("US-0002", "Buchungen zuordnen", "verified", [
    ("AC-1", "Ich ordne eine Buchung durch Eingabe einer Kategorie zu."),
    ("AC-2", "Nach dem Zuordnen ist die nächste Buchung markiert.")])
US3 = story("US-0003", "Kategorien verwalten", "open", [("AC-1", "Ich benenne eine Kategorie um.")])
BASE = {
    ".spine/PROFILE.md": PROFILE,
    "docs/01-goals/stories/US-0001.md": US1,
    "docs/01-goals/stories/US-0002.md": US2,
    "docs/01-goals/stories/US-0003.md": US3,
}
ENVIRONMENT = "leer, acceptance/environment/start.sh --empty"


def manual(story_: str, crit: str, result: str, protocol: str, env: str = ENVIRONMENT) -> dict:
    return {"story": story_, "criterion": crit, "result": result, "test": f"{env}: {protocol}",
            "level": "acceptance", "execution": "manual"}


def automated(story_: str, crit: str, result: str, env: str = "lokal") -> dict:
    return {"story": story_, "criterion": crit, "result": result, "test": f"{env}: {story_} {crit}: Testfall",
            "level": "acceptance"}


# ---- reading and filling a document as a person's word processor does --------------------------

def _text(el) -> str:
    out = []
    for p in el.iter(f"{W}p"):
        out.append("".join(t.text or "" for t in p.iter(f"{W}t")))
    return "\n".join(out).strip()


def body(path: Path):
    with zipfile.ZipFile(path) as z:
        return ET.fromstring(z.read("word/document.xml")).find(f"{W}body")


def tables(path: Path) -> List[List[List[str]]]:
    """Every table of the document: rows of cell texts."""
    return [[[_text(tc) for tc in tr.findall(f"{W}tc")] for tr in tbl.findall(f"{W}tr")]
            for tbl in body(path).iter(f"{W}tbl")]


def skeleton(path: Path) -> List[str]:
    """The structure of a document without its text: paragraph styles and table shapes in order
    (rows of a table are not counted, so protocols of one section compare)."""
    out = []
    for el in body(path):
        if el.tag == f"{W}p":
            style = el.find(f"{W}pPr/{W}pStyle")
            out.append("p:" + (style.get(f"{W}val") if style is not None else ""))
        elif el.tag == f"{W}tbl":
            out.append(f"tbl:{len(el.find(f'{W}tblGrid'))}")
    return out


def _set_cell(tc, text: str, split: bool) -> None:
    paragraphs = tc.findall(f"{W}p")
    first = paragraphs[0]
    for p in paragraphs[1:]:
        tc.remove(p)
    for r in first.findall(f"{W}r"):
        first.remove(r)
    pieces = [text[:1], text[1:]] if split and len(text) > 1 else [text]
    for piece in pieces:   # a word processor often splits a word into runs
        r = ET.SubElement(first, f"{W}r")
        t = ET.SubElement(r, f"{W}t")
        t.text = piece
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")


def fill(path: Path, rows: Dict[str, Tuple[str, str]], section_notes: Optional[Dict[int, str]] = None,
         general: str = "", header: Optional[Dict[str, str]] = None, split: bool = True) -> None:
    """Fill the protocol as a person does: result and note per row (by the start of the first cell),
    a note per section (by its order), general notes and header values (by their label)."""
    with zipfile.ZipFile(path) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    for prefix, uri in (("w", W[1:-1]), ("r", "http://schemas.openxmlformats.org/officeDocument/2006/relationships")):
        ET.register_namespace(prefix, uri)
    root = ET.fromstring(parts["word/document.xml"])
    notes = []
    for tbl in root.iter(f"{W}tbl"):
        trs = tbl.findall(f"{W}tr")
        width = len(trs[0].findall(f"{W}tc"))
        if width == 1:
            notes.append(trs)
            continue
        for tr in trs:
            tcs = tr.findall(f"{W}tc")
            first = _text(tcs[0])
            if width == 2 and header and first in header:
                _set_cell(tcs[1], header[first], split)
            for key, (result, note) in rows.items():
                if width >= 4 and first.startswith(key):
                    _set_cell(tcs[2], result, split)
                    _set_cell(tcs[3], note, split)
    for index, text in (section_notes or {}).items():
        _set_cell(notes[index][1].findall(f"{W}tc")[0], text, split)
    if general:
        _set_cell(notes[-1][-1].findall(f"{W}tc")[0], general, split)
    parts["word/document.xml"] = ET.tostring(root, xml_declaration=True, encoding="UTF-8")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data)


class UatTest(ProjectTest):
    """A product project with three stories; the commands run on the command line."""

    def setUp(self):
        super().setUp()
        self.write(BASE, base=False)

    def acc(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        env = dict(os.environ, PYTHONPATH=str(CLI))
        run = subprocess.run([sys.executable, "-m", "accspine", "--root", str(self.root), *args],
                             capture_output=True, text=True, env=env, cwd=self.root)
        if check:
            self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
        return run

    def results(self, *entries: dict) -> None:
        self.write({RESULTS: json.dumps({"results": list(entries)}, ensure_ascii=False)}, base=False)

    def stored(self) -> List[dict]:
        """The results as acceptance stored them, without the fingerprint of the criterion's text
        (hub US-0045; see the class Fingerprint)."""
        return [{k: v for k, v in e.items() if k != "criterion_hash"} for e in self.raw()]

    def raw(self) -> List[dict]:
        return json.loads((self.root / RESULTS).read_text(encoding="utf-8"))["results"]

    def protocol(self, *args: str) -> Path:
        out = self.acc("uat-protocol", "--commit", "abc1234", "--date", "2026-10-12", "--tester", "Erika Muster",
                       "--environment", ENVIRONMENT, *args)
        path = self.root / out.stdout.split("written: ", 1)[1].splitlines()[0].strip()
        self.assertTrue(path.is_file(), out.stdout)
        return path

    def plan(self, *args: str) -> dict:
        return json.loads(self.acc("uat-protocol", "--plan", *args).stdout)

    def read(self, path: Path, *args: str, check: bool = True) -> dict:
        run = self.acc("uat-read", str(path.relative_to(self.root)), *args, check=check)
        return json.loads(run.stdout) if run.stdout.strip() else {}

    def rows(self, path: Path) -> Dict[str, List[str]]:
        """Criterion rows of the protocol: first cell's first line -> cells."""
        return {t[0].splitlines()[0]: t for table in tables(path) if len(table[0]) >= 4 for t in table[1:]}


class Header(UatTest):
    @criterion("US-0012", "AC-1")
    def test_head_names_version_date_tester_environment(self):
        path = self.protocol("--story", "US-0001")
        head = {row[0]: row[1] for table in tables(path) if len(table[0]) == 2 for row in table}
        self.assertEqual(head["Stand"], "abc1234")
        self.assertEqual(head["Datum"], "12.10.2026")
        self.assertEqual(head["Prüfer"], "Erika Muster")
        self.assertEqual(head["Umgebung"], ENVIRONMENT)
        self.assertEqual(self.read(path)["header"],
                         {"title": "Abnahme", "commit": "abc1234", "date": "12.10.2026", "tester": "Erika Muster",
                          "environment": ENVIRONMENT})

    @criterion("US-0012", "AC-1")
    def test_version_from_git_when_not_given(self):
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "start"]):
            subprocess.run(["git", *args], cwd=self.root, check=True, env=env, capture_output=True)
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=self.root, capture_output=True,
                                text=True).stdout.strip()
        self.acc("uat-protocol", "--story", "US-0001", "--environment", ENVIRONMENT, "--tester", "Erika Muster")
        [path] = (self.root / "acceptance/protocols").glob("*-acceptance.docx")
        self.assertEqual(self.read(path)["header"]["commit"], commit)


class Rows(UatTest):
    @criterion("US-0012", "AC-2")
    def test_every_criterion_of_the_stories_has_a_row(self):
        path = self.protocol("--story", "US-0001", "--story", "US-0002")
        rows = self.rows(path)
        self.assertEqual(sorted(rows), ["US-0001 AC-1", "US-0001 AC-2", "US-0002 AC-1", "US-0002 AC-2"])
        header = next(t[0] for t in tables(path) if len(t[0]) >= 4)
        self.assertEqual(header, ["Kriterium", "So prüfst du (bisheriger Befund)", "Ergebnis", "Anmerkung"])
        cell = rows["US-0001 AC-2"]
        self.assertIn("Eine kaputte Datei wird mit einem Hinweis abgelehnt.", cell[0])
        self.assertIn("Erwartet:", cell[1])
        self.assertIn("(bisher nicht geprüft)", cell[1])
        self.assertEqual(cell[2:], ["", ""])   # result and note are left for the person

    @criterion("US-0012", "AC-2")
    def test_check_expected_and_finding_from_the_input(self):
        plan = {"sections": [{"title": "Import", "rows": [
            {"criteria": ["US-0001 AC-2"], "check": "Importiere 8-kaputt.csv.",
             "expected": "abgelehnt mit Hinweis auf das offene Anführungszeichen",
             "finding": "bisher nicht ok: kein Hinweis"}]}]}
        self.write({"plan.json": json.dumps(plan, ensure_ascii=False)}, base=False)
        cell = self.rows(self.protocol("--input", "plan.json"))["US-0001 AC-2"]
        self.assertEqual(cell[1], "Importiere 8-kaputt.csv.\nErwartet: abgelehnt mit Hinweis auf das offene "
                                  "Anführungszeichen\n(bisher nicht ok: kein Hinweis)")

    @criterion("US-0012", "AC-2")
    def test_finding_from_the_latest_manual_verdict(self):
        self.results(manual("US-0001", "AC-2", "failed", "acceptance/protocols/2026-10-11-acceptance.docx"))
        rows = self.rows(self.protocol("--story", "US-0001"))
        self.assertIn("(bisher nicht ok)", rows["US-0001 AC-2"][1])
        self.assertIn("(bisher nicht geprüft)", rows["US-0001 AC-1"][1])

    @criterion("US-0012", "AC-2")
    def test_default_stories_are_those_verified(self):
        plan = self.plan()
        keys = [c for s in plan["sections"] for r in s["rows"] for c in r["criteria"]]
        self.assertEqual(keys, ["US-0001 AC-1", "US-0001 AC-2", "US-0002 AC-1", "US-0002 AC-2"])


class Order(UatTest):
    @criterion("US-0012", "AC-3")
    def test_sections_in_the_order_of_the_input(self):
        plan = {"sections": [
            {"title": "Erst importieren", "rows": [{"criteria": ["US-0001 AC-1"]}]},
            {"title": "Dann zuordnen", "rows": [{"criteria": ["US-0002 AC-1"]}, {"criteria": ["US-0002 AC-2"]}]},
            {"title": "Zum Schluss die kaputte Datei", "rows": [{"criteria": ["US-0001 AC-2"]}]}]}
        self.write({"plan.json": json.dumps(plan, ensure_ascii=False)}, base=False)
        read = self.read(self.protocol("--input", "plan.json"))
        self.assertEqual([s["title"] for s in read["sections"]],
                         ["Erst importieren", "Dann zuordnen", "Zum Schluss die kaputte Datei"])
        self.assertEqual([r["criteria"] for s in read["sections"] for r in s["rows"]],
                         [["US-0001 AC-1"], ["US-0002 AC-1"], ["US-0002 AC-2"], ["US-0001 AC-2"]])

    @criterion("US-0012", "AC-3")
    def test_stories_in_the_order_given(self):
        read = self.read(self.protocol("--story", "US-0002", "--story", "US-0001"))
        self.assertEqual([s["title"] for s in read["sections"]],
                         ["US-0002 — Buchungen zuordnen", "US-0001 — Kontoauszug importieren"])


class Words(UatTest):
    @criterion("US-0012", "AC-4")
    def test_instructions_name_the_four_words_and_no_boxes(self):
        path = self.protocol("--story", "US-0001")
        with zipfile.ZipFile(path) as z:
            xml = z.read("word/document.xml").decode("utf-8")
        text = _text(body(path))
        self.assertIn("ok, nicht ok, unsicher oder nicht geprüft", text)
        for box in ("w14:checkbox", "FORMCHECKBOX", "☐"):
            self.assertNotIn(box, xml)

    @criterion("US-0012", "AC-4")
    def test_words_read_in_any_spelling(self):
        path = self.protocol("--story", "US-0001", "--story", "US-0002")
        fill(path, {"US-0001 AC-1": ("OK", ""), "US-0001 AC-2": ("NOK", "kein Hinweis"),
                    "US-0002 AC-1": ("Unsicher", ""), "US-0002 AC-2": ("nicht geprüft", "")})
        got = {r["criteria"][0]: (r["result"], r["written"]) for s in self.read(path)["sections"] for r in s["rows"]}
        self.assertEqual(got, {"US-0001 AC-1": ("ok", "OK"), "US-0001 AC-2": ("not ok", "NOK"),
                               "US-0002 AC-1": ("unsure", "Unsicher"),
                               "US-0002 AC-2": ("not checked", "nicht geprüft")})

    @criterion("US-0012", "AC-4")
    def test_more_spellings_and_empty_is_not_checked(self):
        path = self.protocol("--story", "US-0001", "--story", "US-0002")
        fill(path, {"US-0001 AC-1": ("ok.", ""), "US-0001 AC-2": ("nicht OK", ""),
                    "US-0002 AC-1": ("unsicher", ""), "US-0002 AC-2": ("", "")}, split=False)
        got = [r["result"] for s in self.read(path)["sections"] for r in s["rows"]]
        self.assertEqual(got, ["ok", "not ok", "unsure", "not checked"])

    @criterion("US-0012", "AC-4")
    def test_other_word_is_reported_and_nothing_written(self):
        path = self.protocol("--story", "US-0001")
        fill(path, {"US-0001 AC-1": ("passt schon irgendwie", ""), "US-0001 AC-2": ("ok", "")})
        run = self.acc("uat-read", str(path.relative_to(self.root)), "--write", check=False)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("US-0001 AC-1", run.stderr)
        self.assertIn("passt schon irgendwie", run.stderr)
        self.assertFalse((self.root / RESULTS).exists())


class Retest(UatTest):
    @criterion("US-0012", "AC-5")
    def test_only_open_points(self):
        first = "acceptance/protocols/2026-10-11-acceptance.docx"
        self.results(manual("US-0001", "AC-1", "passed", first), manual("US-0001", "AC-2", "failed", first),
                     manual("US-0002", "AC-2", "passed", first))
        # US-0002 AC-1 was unsure or left out: no verdict; US-0002 AC-3 is new or newly worded
        self.write({"docs/01-goals/stories/US-0002.md": US2.replace(
            "| AC-2 | Nach dem Zuordnen", "| AC-3 | Eine Buchung ohne Kategorie bleibt offen. | — |\n| AC-2 | Nach dem Zuordnen")
            .replace("accepted_by_person: [AC-1, AC-2]", "accepted_by_person: [AC-1, AC-2, AC-3]")},
            base=False)
        path = self.protocol("--retest")
        self.assertEqual(path.name, "2026-10-12-retest-1.docx")
        self.assertEqual(sorted(self.rows(path)), ["US-0001 AC-2", "US-0002 AC-1", "US-0002 AC-3"])
        self.assertEqual(self.read(path)["header"]["title"], "Nachtest 1")

    @criterion("US-0012", "AC-5")
    def test_numbered_after_the_last_retest(self):
        self.write({"acceptance/protocols/2026-10-11-retest-1.docx": "x", "acceptance/protocols/2026-10-11-retest-2.docx": "x"},
                   base=False)
        self.assertEqual(self.protocol("--retest").name, "2026-10-12-retest-3.docx")

    @criterion("US-0012", "AC-5")
    def test_unsure_comes_back_in_the_retest(self):
        path = self.protocol("--story", "US-0001")
        fill(path, {"US-0001 AC-1": ("ok", ""), "US-0001 AC-2": ("ok", "")})
        self.read(path, "--write")
        self.assertEqual(self.plan("--story", "US-0001", "--retest")["sections"], [])   # nothing open
        run = self.acc("uat-protocol", "--story", "US-0001", "--retest", "--environment", ENVIRONMENT, check=False)
        self.assertNotEqual(run.returncode, 0)
        self.assertFalse((self.root / "acceptance/protocols/2026-10-12-retest-1.docx").exists())
        fill(path, {"US-0001 AC-2": ("unsicher", "")})
        self.read(path, "--write")
        self.assertEqual(sorted(self.rows(self.protocol("--story", "US-0001", "--retest"))), ["US-0001 AC-2"])


class Transfer(UatTest):
    def filled(self, rows: Dict[str, Tuple[str, str]], *stories: str) -> Path:
        args = [a for s in (stories or ("US-0001", "US-0002")) for a in ("--story", s)]
        path = self.protocol(*args)
        fill(path, rows)
        return path

    @criterion("US-0012", "AC-21")
    def test_one_result_per_ok_or_not_ok_criterion(self):
        path = self.filled({"US-0001 AC-1": ("ok", ""), "US-0001 AC-2": ("nicht ok", "kein Hinweis"),
                            "US-0002 AC-1": ("unsicher", ""), "US-0002 AC-2": ("", "")})
        self.read(path, "--write")
        rel = "acceptance/protocols/2026-10-12-acceptance.docx"
        self.assertEqual(self.stored(), [manual("US-0001", "AC-1", "passed", rel), manual("US-0001", "AC-2", "failed", rel)])

    @criterion("US-0012", "AC-7")
    def test_older_verdict_replaced(self):
        older = "acceptance/protocols/2026-10-11-acceptance.docx"
        self.results(manual("US-0001", "AC-2", "failed", older), manual("US-0001", "AC-1", "passed", older))
        path = self.filled({"US-0001 AC-2": ("ok", "")}, "US-0001")
        self.read(path, "--write")
        rel = path.relative_to(self.root).as_posix()
        self.assertEqual(self.stored(), [manual("US-0001", "AC-1", "passed", older), manual("US-0001", "AC-2", "passed", rel)])

    @criterion("US-0012", "AC-7")
    def test_newer_verdict_not_replaced_by_an_older_protocol(self):
        newer = "acceptance/protocols/2026-10-13-retest-1.docx"
        self.results(manual("US-0001", "AC-2", "passed", newer))
        path = self.filled({"US-0001 AC-2": ("nicht ok", "")}, "US-0001")
        out = self.read(path, "--write")
        self.assertEqual(self.stored(), [manual("US-0001", "AC-2", "passed", newer)])
        self.assertEqual(out["transfer"]["kept_newer"], ["US-0001 AC-2"])

    @criterion("US-0012", "AC-7")
    def test_other_environment_stays(self):
        older = "acceptance/protocols/2026-10-11-acceptance.docx"
        self.results(manual("US-0001", "AC-2", "failed", older, env="Laptop"))
        path = self.filled({"US-0001 AC-2": ("ok", "")}, "US-0001")
        self.read(path, "--write")
        rel = path.relative_to(self.root).as_posix()
        self.assertEqual(self.stored(), [manual("US-0001", "AC-2", "failed", older, env="Laptop"),
                                         manual("US-0001", "AC-2", "passed", rel)])

    @criterion("US-0012", "AC-8")
    def test_unsure_gets_no_result_and_story_stays_verified(self):
        older = "acceptance/protocols/2026-10-11-acceptance.docx"
        self.results(manual("US-0002", "AC-1", "passed", older))
        path = self.filled({"US-0002 AC-1": ("unsicher", "zu schnell weg"), "US-0002 AC-2": ("ok", "")}, "US-0002")
        out = self.read(path, "--write")
        self.assertEqual([(e["criterion"], e["result"]) for e in self.stored()], [("AC-2", "passed")])
        self.assertEqual(out["transfer"]["ready"], [])
        self.assertIn("status: verified", (self.root / "docs/01-goals/stories/US-0002.md").read_text(encoding="utf-8"))

    @criterion("US-0012", "AC-16")
    def test_editable_document_read_back_row_by_row(self):
        path = self.protocol("--story", "US-0001", "--story", "US-0002")
        self.assertEqual(path.parent, self.root / "acceptance/protocols")
        with zipfile.ZipFile(path) as z:
            types = z.read("[Content_Types].xml").decode("utf-8")
        self.assertIn("wordprocessingml.document.main+xml", types)
        fill(path, {"US-0001 AC-1": ("ok", "schnell"), "US-0001 AC-2": ("nicht ok", "kein Hinweis"),
                    "US-0002 AC-1": ("ok", ""), "US-0002 AC-2": ("unsicher", "")},
             section_notes={0: "Import lief flüssig."}, general="Insgesamt gut bedienbar.")
        read = self.read(path)
        self.assertEqual(read["protocol"], "acceptance/protocols/2026-10-12-acceptance.docx")
        rows = [(r["criteria"], r["result"], r["note"]) for s in read["sections"] for r in s["rows"]]
        self.assertEqual(rows, [(["US-0001 AC-1"], "ok", "schnell"), (["US-0001 AC-2"], "not ok", "kein Hinweis"),
                                (["US-0002 AC-1"], "ok", ""), (["US-0002 AC-2"], "unsure", "")])
        self.assertEqual([s["note"] for s in read["sections"]], ["Import lief flüssig.", ""])
        self.assertEqual(read["general_notes"], "Insgesamt gut bedienbar.")

    @criterion("US-0012", "AC-16")
    def test_row_for_several_criteria_and_row_without_criterion(self):
        plan = {"sections": [{"title": "Zuordnen", "rows": [
            {"criteria": ["US-0002 AC-1", "US-0002 AC-2"], "check": "Ordne zu."},
            {"label": "Optik", "check": "Sieh dir die Liste an.", "expected": "Beträge rechtsbündig"}]}]}
        self.write({"plan.json": json.dumps(plan, ensure_ascii=False)}, base=False)
        path = self.protocol("--input", "plan.json")
        fill(path, {"US-0002 AC-1": ("nicht ok", "Markierung springt"), "Optik": ("nicht ok", "linksbündig")})
        out = self.read(path, "--write")
        rows = [(r["criteria"], r["label"], r["result"]) for s in out["sections"] for r in s["rows"]]
        self.assertEqual(rows, [(["US-0002 AC-1", "US-0002 AC-2"], "US-0002 AC-1, AC-2", "not ok"), ([], "Optik", "not ok")])
        self.assertEqual(sorted(e["criterion"] for e in self.stored()), ["AC-1", "AC-2"])
        self.assertEqual(out["transfer"]["without_criterion"], ["Optik"])

    @criterion("US-0012", "AC-16")
    def test_protocol_outside_the_project_is_refused(self):
        path = self.protocol("--story", "US-0001")
        outside = self.root.parent / f"{self.root.name}-copy.docx"
        outside.write_bytes(path.read_bytes())
        try:
            run = self.acc("uat-read", str(outside), "--write", check=False)
            self.assertNotEqual(run.returncode, 0)
            self.assertFalse((self.root / RESULTS).exists())
        finally:
            outside.unlink()

    @criterion("US-0012", "AC-10")
    def test_verdicts_of_a_newly_worded_criterion_dropped(self):
        older = "acceptance/protocols/2026-10-11-acceptance.docx"
        self.results(manual("US-0002", "AC-2", "passed", older), manual("US-0002", "AC-1", "passed", older))
        # AC-2 newly worded: new ID AC-3, the old one is gone
        self.write({"docs/01-goals/stories/US-0002.md": US2.replace("validated", "verified").replace(
            "| AC-2 | Nach dem Zuordnen ist die nächste Buchung markiert.",
            "| AC-3 | Nach dem Zuordnen ist die nächste offene Buchung markiert.")
            .replace("accepted_by_person: [AC-1, AC-2]", "accepted_by_person: [AC-1, AC-3]")}, base=False)
        path = self.protocol("--story", "US-0002", "--retest")
        self.assertEqual(sorted(self.rows(path)), ["US-0002 AC-3"])
        fill(path, {"US-0002 AC-3": ("ok", "")})
        out = self.read(path, "--write")
        self.assertEqual(sorted((e["criterion"], e["test"].split(": ")[1]) for e in self.stored()),
                         [("AC-1", older), ("AC-3", path.relative_to(self.root).as_posix())])
        self.assertEqual(out["transfer"]["dropped"], ["US-0002 AC-2"])

    @criterion("US-0012", "AC-10")
    def test_validated_story_with_newly_worded_criterion_goes_to_in_progress(self):
        """The model only allows in-progress after validated, and the checker of the hub refuses a
        validated story whose new criterion has no verdict (error 26)."""
        older = "acceptance/protocols/2026-10-11-acceptance.docx"
        self.results(manual("US-0002", "AC-1", "passed", older))
        self.write({"docs/01-goals/stories/US-0002.md": US2.replace("status: verified", "status: validated").replace(
            "| AC-2 | Nach dem Zuordnen ist die nächste Buchung markiert.",
            "| AC-3 | Nach dem Zuordnen ist die nächste offene Buchung markiert.")}, base=False)
        listed = json.loads(self.acc("uat-protocol", "--plan", "--retest").stdout)
        self.assertEqual(listed["in_progress"], ["US-0002"])
        model = (Path(os.environ["ACCSPINE_DOCSPINE_CLI"]) / "docspine" / "model.yaml").read_text(encoding="utf-8")
        self.assertIn("validated: [in-progress, superseded, retired]", model)

    @criterion("US-0012", "AC-17")
    def test_automated_run_leaves_manual_verdicts(self):
        path = self.filled({"US-0001 AC-1": ("ok", ""), "US-0001 AC-2": ("nicht ok", "")}, "US-0001")
        # the environment of the manual verdicts carries the same name as the automated run
        fill(path, {}, header={"Umgebung": "lokal"})
        self.read(path, "--write")
        before = [e for e in self.stored() if e.get("execution") == "manual"]
        self.write({"acceptance/tests/US-0001.robot": "*** Test Cases ***\nUS-0001 AC-1: Import\n    No Operation\n"},
                   base=False)
        junit = ('<?xml version="1.0"?><testsuite name="T"><properties><property name="Versionsstand" value="abc1234"/>'
                 '<property name="Umgebung" value="lokal"/></properties>'
                 '<testcase classname="T" name="US-0001 AC-1: Import"><failure message="x"/></testcase></testsuite>')
        self.write({"out/junit.xml": junit}, base=False)
        self.acc("protocol", "out/junit.xml")
        after = self.stored()
        self.assertEqual([e for e in after if e.get("execution") == "manual"], before)
        self.assertIn({"story": "US-0001", "criterion": "AC-1", "result": "failed", "test": "lokal: US-0001 AC-1: Import",
                       "level": "acceptance"}, after)


class Proven(UatTest):
    @criterion("US-0012", "AC-23")
    def test_ready_when_every_last_manual_verdict_ok_and_no_automated_red(self):
        path = self.protocol("--story", "US-0001", "--story", "US-0002")
        fill(path, {"US-0001 AC-1": ("ok", ""), "US-0001 AC-2": ("ok", ""), "US-0002 AC-1": ("ok", ""),
                    "US-0002 AC-2": ("ok", "")})
        self.results(automated("US-0002", "AC-2", "failed"), automated("US-0001", "AC-1", "passed"))
        out = self.read(path, "--write")
        self.assertEqual(out["transfer"]["ready"], ["US-0001"])
        self.assertEqual(out["transfer"]["not_ready"], {"US-0002": ["AC-2"]})

    @criterion("US-0012", "AC-23")
    def test_not_ready_when_last_manual_verdict_not_ok(self):
        older = "acceptance/protocols/2026-10-11-acceptance.docx"
        self.results(manual("US-0001", "AC-1", "passed", older), manual("US-0001", "AC-2", "passed", older))
        path = self.protocol("--story", "US-0001")
        fill(path, {"US-0001 AC-2": ("nicht ok", "")})
        self.assertEqual(self.read(path, "--write")["transfer"]["not_ready"], {"US-0001": ["AC-2"]})


class Regression(UatTest):
    @criterion("US-0012", "AC-22")
    def test_next_acceptance_leaves_out_what_automated_tests_cover(self):
        older = "acceptance/protocols/2026-10-11-acceptance.docx"
        self.results(manual("US-0001", "AC-1", "passed", older), automated("US-0001", "AC-1", "passed"),
                     manual("US-0001", "AC-2", "passed", older))
        plan = self.plan("--story", "US-0001")
        self.assertEqual([c for s in plan["sections"] for r in s["rows"] for c in r["criteria"]], ["US-0001 AC-2"])
        self.assertEqual(plan["left_out"], [{"criterion": "US-0001 AC-1", "reason": "automated"}])
        everything = self.plan("--story", "US-0001", "--all")
        self.assertEqual([c for s in everything["sections"] for r in s["rows"] for c in r["criteria"]],
                         ["US-0001 AC-1", "US-0001 AC-2"])

    @criterion("US-0012", "AC-22")
    def test_red_automated_test_brings_the_criterion_back(self):
        older = "acceptance/protocols/2026-10-11-acceptance.docx"
        self.results(manual("US-0001", "AC-1", "passed", older), automated("US-0001", "AC-1", "failed"))
        plan = self.plan("--story", "US-0001")
        self.assertEqual([c for s in plan["sections"] for r in s["rows"] for c in r["criteria"]],
                         ["US-0001 AC-1", "US-0001 AC-2"])


class Template(UatTest):
    @criterion("US-0012", "AC-24")
    def test_every_protocol_from_the_same_template(self):
        first = self.protocol("--story", "US-0001")
        retest = self.protocol("--retest", "--story", "US-0002")
        self.assertEqual(skeleton(first), skeleton(retest))
        with zipfile.ZipFile(TEMPLATE) as t, zipfile.ZipFile(first) as a, zipfile.ZipFile(retest) as b:
            for part in ("word/styles.xml", "word/settings.xml"):
                self.assertEqual(a.read(part), t.read(part))
                self.assertEqual(b.read(part), t.read(part))

    @criterion("US-0012", "AC-24")
    def test_layout_comes_from_the_template_not_the_code(self):
        """A changed template changes the protocol: labels in the template stay, as written there."""
        with zipfile.ZipFile(TEMPLATE) as z:
            parts = {n: z.read(n) for n in z.namelist()}
        parts["word/document.xml"] = parts["word/document.xml"].replace(b"{{title}}", b"{{title}} (Probe)")
        own = self.root / "own.docx"
        with zipfile.ZipFile(own, "w") as z:
            for name, data in parts.items():
                z.writestr(name, data)
        path = self.protocol("--story", "US-0001", "--template", "own.docx")
        self.assertIn("Abnahme (Probe)", _text(body(path)))

    @criterion("US-0012", "AC-24")
    def test_template_with_tables_and_borders(self):
        with zipfile.ZipFile(TEMPLATE) as z:
            xml = z.read("word/document.xml").decode("utf-8")
        for placeholder in ("{{commit}}", "{{date}}", "{{tester}}", "{{environment}}", "{{#sections}}",
                            "{{/sections}}", "{{row.label}}", "{{row.check}}", "{{row.expected}}",
                            "{{row.finding}}", "{{label.section_note}}", "{{label.general_notes}}"):
            self.assertIn(placeholder, xml)
        self.assertIn("w:tblBorders", xml)


class Places(UatTest):
    @criterion("US-0012", "AC-25")
    def test_protocols_and_results_in_their_folders(self):
        path = self.protocol("--story", "US-0001")
        self.assertEqual(path.relative_to(self.root).as_posix(), "acceptance/protocols/2026-10-12-acceptance.docx")
        fill(path, {"US-0001 AC-1": ("ok", "")})
        self.read(path, "--write")
        self.assertTrue((self.root / RESULTS).is_file())
        self.assertEqual(self.stored()[0]["test"], f"{ENVIRONMENT}: acceptance/protocols/2026-10-12-acceptance.docx")

    @criterion("US-0012", "AC-25")
    def test_existing_protocol_not_overwritten(self):
        self.protocol("--story", "US-0001")
        run = self.acc("uat-protocol", "--story", "US-0001", "--date", "2026-10-12", "--commit", "abc1234",
                       "--environment", ENVIRONMENT, check=False)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("2026-10-12-acceptance.docx", run.stderr)


def fingerprint(text: str) -> str:
    """The fingerprint the checker of the hub gives for a criterion's text (hub US-0045)."""
    sys.path.insert(0, os.environ["ACCSPINE_DOCSPINE_CLI"])
    from docspine.criteria import fingerprint as hub_fingerprint
    return hub_fingerprint(text)


US1_AC2 = "Eine kaputte Datei wird mit einem Hinweis abgelehnt."


class Fingerprint(UatTest):
    """Verdicts carry the fingerprint of the criterion's text they were given for (hub US-0045)."""

    def stale_verdict(self) -> dict:
        older = "acceptance/protocols/2026-10-11-acceptance.docx"
        return dict(manual("US-0001", "AC-2", "passed", older), criterion_hash=fingerprint("Eine kaputte Datei wird abgelehnt."))

    def test_transfer_writes_the_fingerprint_of_todays_text(self):
        path = self.protocol("--story", "US-0001")
        fill(path, {"US-0001 AC-1": ("ok", ""), "US-0001 AC-2": ("nicht ok", "")})
        self.read(path, "--write")
        self.assertEqual([(e["criterion"], e.get("criterion_hash")) for e in self.raw()],
                         [("AC-1", fingerprint("Eine CSV-Datei der Hausbank wird importiert.")),
                          ("AC-2", fingerprint(US1_AC2))])

    def test_stale_verdict_proves_nothing(self):
        self.results(manual("US-0001", "AC-1", "passed", "acceptance/protocols/2026-10-11-acceptance.docx"),
                     self.stale_verdict())
        path = self.protocol("--story", "US-0001", "--retest")
        self.assertEqual(sorted(self.rows(path)), ["US-0001 AC-2"])
        self.assertIn("Text seither geändert", self.rows(path)["US-0001 AC-2"][1])
        fill(path, {})
        self.assertEqual(self.read(path, "--write")["transfer"]["not_ready"], {})

    def test_stale_verdict_keeps_the_story_from_ready(self):
        self.results(self.stale_verdict())
        path = self.protocol("--story", "US-0001")
        fill(path, {"US-0001 AC-1": ("ok", "")})
        out = self.read(path, "--write")
        self.assertEqual(out["transfer"]["not_ready"], {"US-0001": ["AC-2"]})

    def test_rehash_lists_without_writing(self):
        self.results(self.stale_verdict())
        out = json.loads(self.acc("uat-rehash", "US-0001", "AC-2").stdout)
        self.assertEqual([(s["criterion"], s["text"]) for s in out["stale"]], [("US-0001 AC-2", US1_AC2)])
        self.assertFalse(out["written"])
        self.assertEqual(self.raw(), [self.stale_verdict()])

    def test_rehash_writes_todays_fingerprint(self):
        self.results(self.stale_verdict(), manual("US-0001", "AC-1", "passed", "x.docx"))
        out = json.loads(self.acc("uat-rehash", "US-0001", "AC-2", "--write").stdout)
        self.assertTrue(out["written"])
        self.assertEqual(self.raw(), [dict(self.stale_verdict(), criterion_hash=fingerprint(US1_AC2)),
                                      manual("US-0001", "AC-1", "passed", "x.docx")])

    def test_rehash_of_an_unknown_criterion(self):
        run = self.acc("uat-rehash", "US-0001", "AC-9", check=False)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("US-0001 AC-9", run.stderr)

    def test_automated_run_keeps_the_fingerprint_of_manual_verdicts(self):
        self.results(self.stale_verdict())
        self.write({"acceptance/tests/US-0001.robot": "*** Test Cases ***\nUS-0001 AC-1: Import\n    No Operation\n"},
                   base=False)
        junit = ('<?xml version="1.0"?><testsuite name="T"><properties><property name="Versionsstand" value="abc1234"/>'
                 '<property name="Umgebung" value="lokal"/></properties>'
                 '<testcase classname="T" name="US-0001 AC-1: Import"/></testsuite>')
        self.write({"out/junit.xml": junit}, base=False)
        self.acc("protocol", "out/junit.xml")
        self.assertIn(self.stale_verdict(), self.raw())
        automated_ = [e for e in self.raw() if e.get("execution") != "manual"]
        self.assertTrue(automated_)
        self.assertEqual({e.get("criterion_hash") for e in automated_}, {None})


# ---- one walkthrough per story (hub ADR-0056, US-0019 AC-4) ------------------------------------

# US-0001 with AC-1 by the gate and AC-2 by a person
KINDS = US1.replace("accepted_by_person: [AC-1, AC-2]", "accepted_by_person: [AC-2]")


@criterion("US-0019", "AC-4")
class Walkthrough(UatTest):
    def setUp(self):
        super().setUp()
        self.write({"docs/01-goals/stories/US-0001.md": KINDS}, base=False)

    def test_one_row_per_story_and_rows_only_for_kind_person(self):
        path = self.protocol("--story", "US-0001")
        self.assertEqual(sorted(self.rows(path)), ["US-0001 AC-2", "US-0001 — die ganze Story (Rundgang)"])

    def test_verdict_on_the_story_transferred(self):
        path = self.protocol("--story", "US-0001")
        fill(path, {"US-0001 AC-2": ("ok", ""), "US-0001 —": ("ok", "")})
        out = self.read(path, "--write")
        rel = path.relative_to(self.root).as_posix()
        whole = {"story": "US-0001", "result": "passed", "test": f"{ENVIRONMENT}: {rel}", "level": "acceptance",
                 "execution": "manual"}
        self.assertIn(whole, self.stored())
        self.assertEqual(out["transfer"]["stories"], {"US-0001": "passed"})
        self.assertEqual(out["transfer"]["ready"], ["US-0001"])

    def test_verdict_on_the_story_kept_by_a_later_retest(self):
        path = self.protocol("--story", "US-0001")
        fill(path, {"US-0001 AC-2": ("nicht ok", ""), "US-0001 —": ("ok", "")})
        self.read(path, "--write")
        retest = self.protocol("--story", "US-0001", "--date", "2026-10-13")
        fill(retest, {"US-0001 AC-2": ("ok", "")})
        out = self.read(retest, "--write")
        self.assertEqual([e for e in self.stored() if not e.get("criterion")][0]["result"], "passed")
        self.assertEqual(out["transfer"]["ready"], ["US-0001"])

    def test_without_the_verdict_on_the_story_not_ready(self):
        path = self.protocol("--story", "US-0001")
        fill(path, {"US-0001 AC-2": ("ok", "")})
        out = self.read(path, "--write")
        self.assertEqual(out["transfer"]["not_ready"], {"US-0001": ["US-0001"]})

    def test_story_of_kind_person_only_needs_no_walkthrough(self):
        path = self.protocol("--story", "US-0002")
        self.assertNotIn("US-0002 — die ganze Story (Rundgang)", self.rows(path))

    @criterion("US-0019", "AC-5")
    def test_not_ok_on_a_gate_criterion_is_named(self):
        path = self.protocol("--story", "US-0001", "--all")
        fill(path, {"US-0001 AC-2": ("ok", ""), "US-0001 —": ("ok", "")})
        older = "acceptance/protocols/2026-10-11-acceptance.docx"
        self.results(manual("US-0001", "AC-1", "failed", older))
        out = self.read(path, "--write")
        self.assertEqual(out["transfer"]["not_ready"], {"US-0001": ["AC-1"]})
        self.assertEqual(out["transfer"]["ready"], [])

