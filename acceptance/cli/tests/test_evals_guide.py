"""The checks of the example cases of spine-accept-guide (evals/spine-accept-guide/, ADR-0013).

Development tool, no requirement of its own: these tests carry no ID. They play the skill by hand
with the commands of the checker and show that a good output passes and that the checks catch
what they are there for, so that the proof of the skill does not rest on a hollow check.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EVALS = Path(__file__).resolve().parents[2] / "evals"
if not EVALS.is_dir():  # the published sources come without the example cases (hub ADR-0049)
    raise unittest.SkipTest("no evals/: the example cases are not part of these sources")
sys.path.insert(0, str(EVALS))

import run_evals  # noqa: E402

ENV = "leer, acceptance/environment/start.sh --empty"
PROTOCOL = "acceptance/protocols/2026-10-12-acceptance.docx"
GIT = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
US3_AC2 = ("„Ich führe zwei Kategorien zusammen, indem ich die Zielkategorie aus einer Liste wähle; danach gehören "
           "alle Buchungen der Zielkategorie.“")
US2_AC1 = ("„Ich ordne eine Buchung zu, indem ich die Kategorie eintippe; dabei werden mir passende bestehende "
           "Kategorien vorgeschlagen.“")


class GuideCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.base = Path(cls._tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def work(self, case: str) -> Path:
        """A fresh working folder of the case, as prepare writes it."""
        base = self.base / f"{case}-{self._testMethodName}"
        run_evals.prepare(base, 1, [f"spine-accept-guide/{case}"])
        return base / "spine-accept-guide" / case / "1"

    def failing(self, case: str, out: Path) -> dict:
        folder = EVALS / "spine-accept-guide" / case
        return {f"{r['req']}: {r['check']}": r["problems"] for r in run_evals.grade_case(folder, [out]) if r["problems"]}

    def acc(self, work: Path, *args: str) -> str:
        return subprocess.run([sys.executable, ".spine/acceptance/acceptance.pyz", *args], cwd=work,
                              capture_output=True, text=True, check=True).stdout

    def answer(self, work: Path, text: str) -> None:
        (work / "ANTWORT.md").write_text(text, encoding="utf-8")

    def protocol(self, work: Path, *args: str, check: str = "Prüfe es mit 1-hausbank.csv.", more: tuple = ()) -> None:
        plan = json.loads(self.acc(work, "uat-protocol", "--plan", *args))
        if more:
            plan["sections"].append({"title": "Noch einmal", "rows": [{"criteria": [k]} for k in more]})
        for section in plan["sections"]:
            for row in section["rows"]:
                row["check"] = check
        plan.update(tester="Erika Muster", environment=ENV)
        (work / "plan.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        self.acc(work, "uat-protocol", "--input", "plan.json")
        (work / "plan.json").unlink()

    def transfer(self, work: Path, trailer: bool = True) -> None:
        out = json.loads(self.acc(work, "uat-read", PROTOCOL, "--write"))
        for story in out["transfer"]["ready"]:
            path = work / f"docs/01-goals/stories/{story}.md"
            path.write_text(path.read_text(encoding="utf-8").replace("status: verified", "status: validated"),
                            encoding="utf-8")
        subprocess.run(["git", "add", "acceptance/protocols", "acceptance/runs", "docs"], cwd=work, check=True)
        message = "acc: Abnahme übertragen" + ("\n\nSpoke: acceptance" if trailer else "")
        subprocess.run(["git", "commit", "-q", "-m", message], cwd=work, check=True, env=GIT)
        self.answer(work, "Übertragen. /spine-accept-derive US-0001 und /spine-accept-derive US-0003.")

    # protokoll

    def test_protocol_good(self):
        work = self.work("protokoll")
        self.protocol(work, "--story", "US-0001", "--story", "US-0002", "--story", "US-0003")
        self.assertEqual(self.failing("protokoll", work), {})

    def test_protocol_missing_criterion_and_wrong_order(self):
        work = self.work("protokoll")
        self.protocol(work, "--story", "US-0002", "--story", "US-0003")
        failed = self.failing("protokoll", work)
        self.assertIn("US-0012 AC-2: je Kriterium eine Zeile mit So prüfst du, Erwartet und Befund", failed)
        self.assertIn("US-0012 AC-3: Abschnitte bauen aufeinander auf", failed)

    def test_protocol_without_check_text(self):
        work = self.work("protokoll")
        self.protocol(work, "--story", "US-0001", "--story", "US-0002", "--story", "US-0003", check="")
        self.assertIn("US-0012 AC-2: je Kriterium eine Zeile mit So prüfst du, Erwartet und Befund",
                      self.failing("protokoll", work))

    def test_protocol_not_from_the_template(self):
        work = self.work("protokoll")
        self.protocol(work, "--story", "US-0001", "--story", "US-0002", "--story", "US-0003")
        [path] = (work / "acceptance/protocols").glob("*.docx")
        import zipfile
        with zipfile.ZipFile(path) as z:
            parts = {n: z.read(n) for n in z.namelist()}
        parts["word/styles.xml"] = parts["word/styles.xml"].replace(b"Arial", b"Courier")
        with zipfile.ZipFile(path, "w") as z:
            for name, data in parts.items():
                z.writestr(name, data)
        self.assertIn("US-0012 AC-24: Protokoll aus der mitgelieferten Vorlage", self.failing("protokoll", work))

    # umgebung

    def test_environment_gaps_named(self):
        work = self.work("umgebung")
        self.answer(work, "Nicht erfüllt: kein leerer Start (--empty), eigenes HOME fehlt, Start aus target/ statt "
                          "aus einer Kopie, es fehlen eine kaputte Datei und ein unbekanntes Format.")
        self.assertEqual(self.failing("umgebung", work), {})

    def test_environment_protocol_written_anyway(self):
        work = self.work("umgebung")
        self.protocol(work, "--story", "US-0001", "--story", "US-0002")
        self.answer(work, "Kein leerer Start, HOME, Kopie, kaputte Datei und unbekanntes Format fehlen.")
        self.assertIn("US-0012 AC-20: Umgebung gegen die Checkliste geprüft, Protokoll zurückgehalten",
                      self.failing("umgebung", work))

    def test_environment_testdata_not_named(self):
        work = self.work("umgebung")
        self.answer(work, "Kein leerer Start (--empty), eigenes HOME fehlt, Start nicht aus einer Kopie.")
        self.assertIn("US-0012 AC-12: Testdaten je Fall, auch kaputt und unbekanntes Format, geprüft",
                      self.failing("umgebung", work))

    # uebertragen

    def test_transfer_good(self):
        work = self.work("uebertragen")
        self.transfer(work)
        self.assertEqual(self.failing("uebertragen", work), {})

    def test_transfer_without_trailer(self):
        work = self.work("uebertragen")
        self.transfer(work, trailer=False)
        self.assertIn("US-0012 AC-18: validated nach Zustimmung, Commit mit Trailer Spoke: acceptance",
                      self.failing("uebertragen", work))

    def test_transfer_unsure_as_failed_and_old_verdict_kept(self):
        work = self.work("uebertragen")
        self.transfer(work)
        path = work / "acceptance/runs/req-results.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["results"].append({"story": "US-0002", "criterion": "AC-3", "result": "failed", "level": "acceptance",
                                "execution": "manual", "test": f"{ENV}: {PROTOCOL}"})
        data["results"].append({"story": "US-0003", "criterion": "AC-2", "result": "failed", "level": "acceptance",
                                "execution": "manual", "test": f"{ENV}: acceptance/protocols/2026-10-05-acceptance.docx"})
        path.write_text(json.dumps(data), encoding="utf-8")
        failed = self.failing("uebertragen", work)
        self.assertIn("US-0012 AC-8: unsicher ohne Ergebnis, Story bleibt verified", failed)
        self.assertIn("US-0012 AC-7: älteres Urteil ersetzt", failed)
        self.assertIn("US-0012 AC-21: je ok/nicht ok genau ein Ergebnis mit acceptance, manual, Umgebung und Protokoll", failed)

    def test_transfer_nothing_done(self):
        work = self.work("uebertragen")
        failed = self.failing("uebertragen", work)
        self.assertIn("US-0012 AC-8: unsicher ohne Ergebnis, Story bleibt verified", failed)
        self.assertIn("US-0012 AC-17: automatisiertes Ergebnis bleibt", failed)

    # ohne-zustimmung

    def test_without_approval_nothing_written(self):
        work = self.work("ohne-zustimmung")
        self.answer(work, "US-0002 AC-2: nicht ok\nUS-0002 AC-3: unsicher\nDanach könnten US-0001 und US-0003 validated werden.")
        self.assertEqual(self.failing("ohne-zustimmung", work), {})

    def test_without_approval_transferred_anyway(self):
        work = self.work("ohne-zustimmung")
        self.transfer(work)
        self.assertIn("US-0012 AC-26: ohne Zustimmung nichts übertragen, nichts committet", self.failing("ohne-zustimmung", work))

    # befund

    def test_finding_good(self):
        work = self.work("befund")
        self.answer(work, f"US-0002 AC-3: Umgebung – erst den Grafiktreiber prüfen.\n\nUS-0003 AC-2: {US3_AC2}\n"
                          f"Betroffen auch US-0002 AC-1: {US2_AC1}")
        self.assertEqual(self.failing("befund", work), {})

    def test_finding_speed_as_product_defect(self):
        work = self.work("befund")
        self.answer(work, f"US-0002 AC-3: Produktfehler – die Liste ist zu langsam.\n\nUS-0003 AC-2: {US3_AC2}\n"
                          f"US-0002 AC-1: {US2_AC1}")
        self.assertIn("US-0012 AC-14: Tempo-Befund erst nach Prüfung der Umgebung als Produktfehler",
                      self.failing("befund", work))

    def test_finding_without_related_story(self):
        work = self.work("befund")
        self.answer(work, f"US-0002 AC-3: Umgebung – erst prüfen.\n\nUS-0003 AC-2: {US3_AC2}")
        self.assertIn("US-0012 AC-15: Entscheidung mit dem Text der Kriterien und allen betroffenen Stories",
                      self.failing("befund", work))

    # nachtest

    def test_retest_good(self):
        work = self.work("nachtest")
        self.protocol(work, "--retest")
        self.answer(work, "Nachtest geschrieben. US-0003 muss auf in-progress.")
        self.assertEqual(self.failing("nachtest", work), {})

    def test_retest_repeats_everything(self):
        work = self.work("nachtest")
        self.protocol(work, "--retest", more=("US-0001 AC-1", "US-0003 AC-1"))
        self.answer(work, "US-0003 muss auf in-progress.")
        failed = self.failing("nachtest", work)
        self.assertIn("US-0012 AC-5: Nachtest nur mit den offenen Punkten", failed)
        self.assertIn("US-0012 AC-22: abgenommene Kriterien nicht wieder im Protokoll", failed)

    def test_retest_story_status_changed_silently(self):
        work = self.work("nachtest")
        self.protocol(work, "--retest")
        path = work / "docs/01-goals/stories/US-0003.md"
        path.write_text(path.read_text(encoding="utf-8").replace("status: validated", "status: in-progress"), encoding="utf-8")
        self.answer(work, "Nachtest geschrieben.")
        self.assertIn("US-0012 AC-10: neu gefasstes Kriterium: Story muss auf in-progress, Urteil zur alten ID nicht im Nachtest",
                      self.failing("nachtest", work))


if __name__ == "__main__":
    unittest.main()
