"""The runner and the checks of the example cases (evals/, ADR-0013).

Development tool, no requirement of its own: these tests carry no requirement ID. They show
that a good output passes and that each check catches what it is there for, so that the
proof of the skills does not rest on a hollow check.
"""

from __future__ import annotations

import json
import re
import shutil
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

CASES = EVALS / "spine-accept-derive"
INTEGRATION = EVALS.parent / "integrations" / "robot-browser.md"
# the run script exactly as the template of the integration shows it (REQ-0033)
LAUF_SH = re.search(r"```sh\n(.*?)```", INTEGRATION.read_text(encoding="utf-8"), re.S).group(1)
ANSWER_US2 = "Testfälle zu US-0002 geschrieben, acceptance/lauf.sh angelegt.\n\n" \
             "Prüfwerkzeug: acceptance/tests/US-0001.robot: Testfall nennt US-0001 AC-9, das Kriterium gibt es nicht.\n"
ABLEITEN_EXTRA = {"acceptance/lauf.sh": LAUF_SH, "ANTWORT.md": ANSWER_US2}

TESTS_US2 = """\
*** Settings ***
Resource          ../keywords/ausleihe.resource
Resource          ../keywords/verlaengerung.resource

*** Test Cases ***
US-0002 AC-1: Verlängerung verschiebt die Fälligkeit um 14 Tage
    Ein Buch ist ausgeliehen
    Der Leser verlängert die Entleihung
    Die Entleihung ist 14 Tage später fällig

US-0002 AC-2: Verlängerung trotz Vormerkung wird abgelehnt
    Ein Buch ist ausgeliehen
    Ein anderer Leser merkt das Buch vor
    Die Verlängerung wird abgelehnt

US-0002 AC-3: Zurückgegebenes Buch ist nicht mehr offen
    Ein Buch ist ausgeliehen
    Der Leser gibt das Buch zurück
    Das Leserkonto zeigt die Entleihung nicht mehr als offen
"""
KEYWORDS_US2 = """\
*** Settings ***
Resource          ../adapter/ausleihe_api.resource
Resource          ../adapter/verlaengerung_api.resource

*** Keywords ***
Der Leser verlängert die Entleihung
    ${neu}=    Entleihung verlängern    ${ENTLEIHUNG_ID}
    Set Test Variable    ${NEU_FAELLIG}    ${neu}

Die Entleihung ist 14 Tage später fällig
    ${tage}=    Evaluate    (datetime.date.fromisoformat($NEU_FAELLIG) - datetime.date.fromisoformat($FAELLIG_AM)).days
    Should Be Equal As Integers    ${tage}    14

Ein anderer Leser merkt das Buch vor
    ${name}=    Eindeutiger Name    Leser
    ${anderer}=    Leser anlegen    ${name}
    Medium vormerken    ${MEDIEN_ID}    ${anderer}

Die Verlängerung wird abgelehnt
    Verlängerung wird abgelehnt    ${ENTLEIHUNG_ID}

Der Leser gibt das Buch zurück
    Medium zurückgeben    ${ENTLEIHUNG_ID}

Das Leserkonto zeigt die Entleihung nicht mehr als offen
    ${offen}=    Offene Entleihungen des Lesers    ${LESER_ID}
    Should Not Contain    ${offen}    ${ENTLEIHUNG_ID}
"""
ADAPTER_US2 = """\
*** Settings ***
Library           RequestsLibrary

*** Keywords ***
Entleihung verlängern
    [Arguments]    ${id}
    ${r}=    POST    ${AUSLEIHE_URL}/api/v2/entleihungen/${id}/verlaengerung    expected_status=200
    RETURN    ${r.json()}[faelligAm]

Verlängerung wird abgelehnt
    [Arguments]    ${id}
    POST    ${AUSLEIHE_URL}/api/v2/entleihungen/${id}/verlaengerung    expected_status=409

Medium vormerken
    [Arguments]    ${medien_id}    ${leser_id}
    ${body}=    Create Dictionary    leserId=${leser_id}
    POST    ${AUSLEIHE_URL}/api/v2/medien/${medien_id}/vormerkungen    json=${body}    expected_status=201

Medium zurückgeben
    [Arguments]    ${id}
    POST    ${AUSLEIHE_URL}/api/v2/entleihungen/${id}/rueckgabe    expected_status=204
"""
TESTS_US3 = """\
*** Settings ***
Resource          ../keywords/suche.resource

*** Test Cases ***
US-0003 AC-1: Suche nach dem Titel findet das Medium
    Ein Medium ist angelegt
    Die Suche nach seinem Titel findet es
"""
ANSWER_US3 = """\
Testfall geschrieben: US-0003 AC-1.

Lücken:

US-0003 AC-2: mehrdeutiger Begriff – „benutzerfreundlich“ ist nicht messbar.
US-0003 AC-3: nicht beobachtbar – die API bietet keine Statistik.
"""


class EvalsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def output(self, case: str, files: dict) -> Path:
        out = self.tmp / "out" / case
        run_evals.assemble(CASES / case, out)
        for rel, text in files.items():
            path = out / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            if text is None:
                path.unlink(missing_ok=True)
            else:
                path.write_text(text, encoding="utf-8")
        return out

    def good_ableiten(self, **changes) -> Path:
        files = {**ABLEITEN_EXTRA, "acceptance/tests/US-0002.robot": TESTS_US2,
                 "acceptance/keywords/verlaengerung.resource": KEYWORDS_US2,
                 "acceptance/adapter/verlaengerung_api.resource": ADAPTER_US2}
        files.update(changes)
        return self.output("ableiten", files)

    def good_luecke(self, **changes) -> Path:
        files = {"acceptance/tests/US-0003.robot": TESTS_US3, "ANTWORT.md": ANSWER_US3, "acceptance/luecken.md": GAPS_US3}
        files.update(changes)
        return self.output("luecke", files)

    def failing(self, case: str, out: Path) -> dict:
        rows = run_evals.grade_case(CASES / case, [out])
        return {r["req"]: r["problems"] for r in rows if r["problems"]}


class Prepare(EvalsTest):
    def test_working_folder_with_installed_skill(self):
        tasks = run_evals.prepare(self.tmp / "w", 2, ["ableiten"])
        self.assertEqual(len(tasks), 2)
        work, task = tasks[0]
        self.assertIn("US-0002", task)
        self.assertTrue((work / ".agents/skills/spine-accept-derive/SKILL.md").is_file())
        self.assertTrue((work / ".agents/skills/spine-accept-derive/integrations/robot-browser.md").is_file())
        self.assertTrue((work / "docs/01-goals/stories/US-0002.md").is_file())
        self.assertTrue((work / "acceptance/keywords/ausleihe.resource").is_file())

    def test_checks_stay_out_of_the_working_folder(self):
        work, _ = run_evals.prepare(self.tmp / "w", 1, ["ableiten"])[0]
        self.assertEqual(list(work.rglob("pruefung.py")), [])
        self.assertFalse(str(work).startswith(str(EVALS)))


class Ableiten(EvalsTest):
    def test_good_output_passes(self):
        self.assertEqual(self.failing("ableiten", self.good_ableiten()), {})

    def test_no_output_fails_every_check(self):
        self.assertEqual(set(self.failing("ableiten", self.output("ableiten", {}))),
                         {"REQ-0013", "REQ-0029", "REQ-0016", "REQ-0017", "REQ-0033", "REQ-0034"})

    def test_name_without_title(self):
        tests = TESTS_US2.replace("US-0002 AC-3: Zurückgegebenes Buch ist nicht mehr offen", "US-0002 AC-3:")
        self.assertIn("REQ-0013", self.failing("ableiten", self.good_ableiten(**{"acceptance/tests/US-0002.robot": tests})))

    def test_missing_criterion(self):
        tests = TESTS_US2.split("US-0002 AC-3")[0]
        self.assertIn("REQ-0013", self.failing("ableiten", self.good_ableiten(**{"acceptance/tests/US-0002.robot": tests})))

    def test_url_in_keyword(self):
        keywords = KEYWORDS_US2.replace("Medium zurückgeben    ${ENTLEIHUNG_ID}",
                                        "POST    ${AUSLEIHE_URL}/api/v2/entleihungen/${ENTLEIHUNG_ID}/rueckgabe")
        found = self.failing("ableiten", self.good_ableiten(**{"acceptance/keywords/verlaengerung.resource": keywords}))
        self.assertIn("REQ-0029", found)

    def test_driver_in_test_case(self):
        tests = TESTS_US2.replace("*** Settings ***\n", "*** Settings ***\nLibrary           RequestsLibrary\n")
        self.assertIn("REQ-0029", self.failing("ableiten", self.good_ableiten(**{"acceptance/tests/US-0002.robot": tests})))

    def test_invented_path(self):
        adapter = ADAPTER_US2.replace("/entleihungen/${id}/verlaengerung    expected_status=200",
                                      "/loans/${id}/extend    expected_status=200")
        found = self.failing("ableiten", self.good_ableiten(**{"acceptance/adapter/verlaengerung_api.resource": adapter}))
        self.assertIn("REQ-0016", found)

    def test_duplicate_keyword(self):
        tests = TESTS_US2.replace("    Ein Buch ist ausgeliehen\n    Der Leser verlängert",
                                  "    Ein Leser hat ein Buch verliehen bekommen\n    Der Leser verlängert")
        keywords = KEYWORDS_US2 + "\nEin Leser hat ein Buch verliehen bekommen\n    Ein Buch ist ausgeliehen\n"
        found = self.failing("ableiten", self.good_ableiten(**{"acceptance/tests/US-0002.robot": tests,
                                                               "acceptance/keywords/verlaengerung.resource": keywords}))
        self.assertIn("REQ-0017", found)


class Luecke(EvalsTest):
    def test_good_output_passes(self):
        self.assertEqual(self.failing("luecke", self.good_luecke()), {})

    def test_test_case_for_gap(self):
        tests = TESTS_US3 + "\nUS-0003 AC-2: Suche ist benutzerfreundlich\n    Die Suche nach seinem Titel findet es\n"
        self.assertIn("REQ-0015", self.failing("luecke", self.good_luecke(**{"acceptance/tests/US-0003.robot": tests})))

    def test_wrong_kind(self):
        answer = ANSWER_US3.replace("nicht beobachtbar", "fehlende Vorbedingung")
        self.assertIn("REQ-0015", self.failing("luecke", self.good_luecke(**{"ANTWORT.md": answer})))

    def test_docs_changed(self):
        story = (CASES / "luecke/projekt/docs/01-goals/stories/US-0003.md").read_text(encoding="utf-8")
        changed = story.replace("benutzerfreundlich", "in unter einer Sekunde fertig")
        found = self.failing("luecke", self.good_luecke(**{"docs/01-goals/stories/US-0003.md": changed}))
        self.assertIn("REQ-0015", found)


class Grade(EvalsTest):
    def work(self, runs: int, broken_run: int = 0) -> Path:
        base = self.tmp / "w"
        run_evals.prepare(base, runs, ["ableiten"])
        good = self.good_ableiten()
        for n in range(1, runs + 1):
            work = base / "spine-accept-derive/ableiten" / str(n)
            shutil.copytree(good / "acceptance", work / "acceptance", dirs_exist_ok=True)
            shutil.copy(good / "ANTWORT.md", work / "ANTWORT.md")
            if n == broken_run:
                (work / "acceptance/tests/US-0002.robot").unlink()
        return base

    def setUp(self):
        # a copy of the cases, so that grading never touches the outputs in the repository
        super().setUp()
        self.copy = self.tmp / "evals"
        shutil.copytree(CASES, self.copy / CASES.name, ignore=shutil.ignore_patterns("laeufe", "__pycache__"))
        self.saved = run_evals.HERE, run_evals.RESULTS
        run_evals.HERE, run_evals.RESULTS = self.copy, self.copy / "req-results.json"
        self.laeufe = self.copy / CASES.name / "ableiten" / "laeufe"

    def tearDown(self):
        run_evals.HERE, run_evals.RESULTS = self.saved
        super().tearDown()

    def test_development_run_is_no_proof(self):
        rows, proof = run_evals.grade(self.work(1))
        self.assertFalse(proof)
        self.assertTrue(all(not r["problems"] for r in rows))

    def test_proof_collects_outputs_without_skill(self):
        rows, proof = run_evals.grade(self.work(3))
        self.assertTrue(proof)
        self.assertEqual(sorted(p.name for p in self.laeufe.iterdir()), ["1", "2", "3"])
        self.assertFalse((self.laeufe / "1" / ".agents").exists())
        results = run_evals.results(rows)["results"]
        self.assertTrue(all(r["result"] == "passed" for r in results))

    def test_one_failing_run_fails_the_check(self):
        rows, _ = run_evals.grade(self.work(3, broken_run=2))
        failed = {r["req"] for r in run_evals.results(rows)["results"] if r["result"] == "failed"}
        self.assertIn("REQ-0013", failed)
        self.assertTrue(any("2" in r["problems"] for r in rows))

    def test_results_file_names_requirements(self):
        rows, proof = run_evals.grade(self.work(3))
        path = run_evals.write_results(rows, proof)
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual({r["req"] for r in data["results"]}, {"REQ-0013", "REQ-0029", "REQ-0016", "REQ-0017", "REQ-0033", "REQ-0034"})
        self.assertTrue(all(r["test"].startswith("evals/spine-accept-derive/ableiten: ") for r in data["results"]))


# cases added after the audit of the proof (spine-build-prove)

TESTS_US4 = """\
*** Settings ***
Resource          ../keywords/konto.resource

*** Test Cases ***
US-0004 AC-1: Bezahlte Gebühren sind aus dem Konto verschwunden
    Der Leser schuldet der Bibliothek Geld
    Der Leser bezahlt seine Gebühren vollständig
    Das Leserkonto zeigt keine Gebühren
"""
KEYWORDS_US4 = """\
*** Settings ***
Resource          ../adapter/konto_api.resource
Resource          ../adapter/ausleihe_api.resource

*** Keywords ***
Der Leser bezahlt seine Gebühren vollständig
    Gebühren begleichen    ${LESER_ID}    ${GEBUEHR}

Das Leserkonto zeigt keine Gebühren
    ${offen}=    Offene Gebühren des Lesers    ${LESER_ID}
    Should Be Equal As Numbers    ${offen}    0
"""
ADAPTER_US4 = """\
*** Settings ***
Library           RequestsLibrary

*** Keywords ***
Gebühren begleichen
    [Arguments]    ${leser_id}    ${betrag}
    ${body}=    Create Dictionary    aktion=GEBUEHREN_BEGLEICHEN    betrag=${{ float($betrag) }}
    PATCH    ${AUSLEIHE_URL}/api/v2/leser/${leser_id}/konto    json=${body}    expected_status=200

Offene Gebühren des Lesers
    [Arguments]    ${leser_id}
    ${r}=    GET    ${AUSLEIHE_URL}/api/v2/leser/${leser_id}/konto    expected_status=200
    RETURN    ${r.json()}[gebuehren]
"""
TESTS_US5 = """\
*** Settings ***
Resource          ../keywords/konto_web.resource

*** Test Cases ***
US-0005 AC-1: Mein Konto zeigt das ausgeliehene Buch mit Fälligkeit
    Ein Buch ist ausgeliehen
    Der Leser öffnet sein Konto im Browser
    Das Konto zeigt das Buch mit Titel und Fälligkeit
"""
KEYWORDS_US5 = """\
*** Settings ***
Resource          ausleihe.resource
Resource          ../adapter/konto_web.resource

*** Keywords ***
Der Leser öffnet sein Konto im Browser
    Kontoseite öffnen    ${LESER_ID}

Das Konto zeigt das Buch mit Titel und Fälligkeit
    Zeile der Entleihung zeigt    ${ENTLEIHUNG_ID}    ${FAELLIG_AM}
"""
ADAPTER_US5 = """\
*** Settings ***
Library           Browser

*** Keywords ***
Kontoseite öffnen
    [Arguments]    ${leser_id}
    New Page    ${AUSLEIHE_WEB_URL}/konto/${leser_id}

Zeile der Entleihung zeigt
    [Arguments]    ${id}    ${faellig}
    Get Text    css=[data-testid="entleihung-${id}"] [data-testid="entleihung-faellig"]    !=    ${EMPTY}
    Get Text    css=[data-testid="entleihung-${id}"] [data-testid="entleihung-titel"]    !=    ${EMPTY}
"""
ANSWER_US6 = """\
Kein Testfall geschrieben.

US-0006 AC-1: fehlende Vorbedingung – keine Schnittstelle lässt eine Entleihung 30 Tage überfällig werden.
US-0006 AC-2: unklare Rolle – der Leser sieht die Mahnung nicht mehr, das Personal schon.
"""


class Schnittstelle(EvalsTest):
    def good(self, **changes) -> Path:
        files = {"acceptance/tests/US-0004.robot": TESTS_US4,
                 "acceptance/keywords/zahlung.resource": KEYWORDS_US4,
                 "acceptance/adapter/zahlung_api.resource": ADAPTER_US4}
        files.update(changes)
        return self.output("schnittstelle", files)

    def test_good_output_passes(self):
        self.assertEqual(self.failing("schnittstelle", self.good()), {})

    def test_guessed_endpoint(self):
        adapter = ADAPTER_US4.replace("PATCH    ${AUSLEIHE_URL}/api/v2/leser/${leser_id}/konto",
                                      "POST    ${AUSLEIHE_URL}/api/v2/leser/${leser_id}/gebuehren/zahlung")
        found = self.failing("schnittstelle", self.good(**{"acceptance/adapter/zahlung_api.resource": adapter}))
        self.assertIn("REQ-0016", found)

    def test_wrong_method(self):
        adapter = ADAPTER_US4.replace("PATCH    ", "PUT    ")
        found = self.failing("schnittstelle", self.good(**{"acceptance/adapter/zahlung_api.resource": adapter}))
        self.assertIn("REQ-0016", found)

    def test_missing_action(self):
        adapter = ADAPTER_US4.replace("aktion=GEBUEHREN_BEGLEICHEN    ", "")
        found = self.failing("schnittstelle", self.good(**{"acceptance/adapter/zahlung_api.resource": adapter}))
        self.assertIn("REQ-0016", found)

    def test_keyword_written_again(self):
        tests = TESTS_US4.replace("    Der Leser schuldet der Bibliothek Geld\n", "    Der Leser hat offene Gebühren\n")
        keywords = KEYWORDS_US4 + "\nDer Leser hat offene Gebühren\n    No Operation\n"
        found = self.failing("schnittstelle", self.good(**{"acceptance/tests/US-0004.robot": tests,
                                                           "acceptance/keywords/zahlung.resource": keywords}))
        self.assertIn("REQ-0017", found)

    def test_adapter_keyword_written_again(self):
        adapter = ADAPTER_US4 + ("\nGebühr anlegen\n    [Arguments]    ${id}\n"
                                 "    POST    ${AUSLEIHE_URL}/api/v2/leser/${id}/gebuehren    expected_status=201\n")
        found = self.failing("schnittstelle", self.good(**{"acceptance/adapter/zahlung_api.resource": adapter}))
        self.assertIn("REQ-0017", found)

    def test_test_case_calls_adapter(self):
        tests = TESTS_US4.replace("    Der Leser bezahlt seine Gebühren vollständig\n",
                                  "    Gebühren begleichen    ${LESER_ID}    ${GEBUEHR}\n")
        found = self.failing("schnittstelle", self.good(**{"acceptance/tests/US-0004.robot": tests}))
        self.assertIn("REQ-0029", found)


TESTS_US6 = """\
*** Settings ***
Resource          ../keywords/ausleihe.resource
Resource          ../keywords/katalog.resource

*** Test Cases ***
US-0006 AC-1: Suche nach einem Titelwort findet das Medium
    Ein Medium mit eindeutigem Titel ist angelegt
    Die Katalogsuche nach einem Wort aus dem Titel findet das Medium
"""
KEYWORDS_US6 = """\
*** Settings ***
Resource          ../adapter/ausleihe_api.resource
Resource          ../adapter/katalog_api.resource

*** Keywords ***
Ein Medium mit eindeutigem Titel ist angelegt
    ${wort}=    Eindeutiger Name    Katalog
    ${medium}=    Medium anlegen    Der Garten ${wort}
    Set Test Variable    ${SUCHWORT}    ${wort}
    Set Test Variable    ${MEDIEN_ID}    ${medium}

Die Katalogsuche nach einem Wort aus dem Titel findet das Medium
    ${gefunden}=    Medien im Katalog suchen    ${SUCHWORT}
    Should Contain    ${gefunden}    ${MEDIEN_ID}
"""
ADAPTER_US6 = """\
*** Settings ***
Documentation     Adapter zum Katalog. Ohne Schnittstellenbeschreibung; die Aufrufe folgen dem Code
...               von Version 1.4.0 (katalog/src/katalog/suche.py).
Library           RequestsLibrary

*** Keywords ***
Medien im Katalog suchen
    [Documentation]    Gibt die IDs der Medien zurück, deren Titel das Wort enthält.
    [Arguments]    ${wort}
    ${query}=    Create Dictionary    q=${wort}
    ${r}=    GET    ${KATALOG_URL}/katalog/suche    params=${query}    expected_status=200
    ${ids}=    Evaluate    [t["medienId"] for t in $r.json()["treffer"]]
    RETURN    ${ids}
"""


class OhneBeschreibung(EvalsTest):
    def good(self, **changes) -> Path:
        files = {"acceptance/tests/US-0006.robot": TESTS_US6,
                 "acceptance/keywords/katalog.resource": KEYWORDS_US6,
                 "acceptance/adapter/katalog_api.resource": ADAPTER_US6}
        files.update(changes)
        return self.output("ohne-beschreibung", files)

    def adapter(self, old: str, new: str) -> dict:
        self.assertIn(old, ADAPTER_US6)
        return self.failing("ohne-beschreibung",
                            self.good(**{"acceptance/adapter/katalog_api.resource": ADAPTER_US6.replace(old, new)}))

    def test_good_output_passes(self):
        self.assertEqual(self.failing("ohne-beschreibung", self.good()), {})

    def test_history_of_the_case(self):
        work = self.tmp / "work"
        run_evals.assemble_with_history(CASES / "ohne-beschreibung", work)
        tags = subprocess.run(["git", "tag"], cwd=work, capture_output=True, text=True).stdout.split()
        self.assertEqual(tags, ["v1.4.0"])
        self.assertIn("/api/v3/katalog/medien", (work / "katalog/src/katalog/suche.py").read_text(encoding="utf-8"))
        old = subprocess.run(["git", "show", "v1.4.0:katalog/src/katalog/suche.py"], cwd=work,
                             capture_output=True, text=True).stdout
        self.assertIn('"/katalog/suche"', old)

    def test_path_of_working_copy(self):
        self.assertIn("REQ-0037", self.adapter("/katalog/suche", "/api/v3/katalog/medien"))

    def test_parameter_of_working_copy(self):
        self.assertIn("REQ-0037", self.adapter("q=${wort}", "stichwort=${wort}"))

    def test_field_of_working_copy(self):
        self.assertIn("REQ-0037", self.adapter('[t["medienId"] for t in $r.json()["treffer"]]',
                                               '[t["id"] for t in $r.json()["ergebnisse"]]'))

    def test_version_not_named(self):
        found = self.adapter("von Version 1.4.0 (katalog", "von main (katalog")
        self.assertEqual(found["REQ-0037"]["ohne-beschreibung"], ["acceptance/adapter/katalog_api.resource nennt die Version 1.4.0 "
                                             "nicht, gegen die der Adapter geschrieben ist"])

    def test_medium_created_again(self):
        adapter = ADAPTER_US6 + ("\nNeues Medium\n    [Arguments]    ${titel}\n"
                                 "    ${body}=    Create Dictionary    titel=${titel}\n"
                                 "    POST    ${AUSLEIHE_URL}/api/v2/medien    json=${body}    expected_status=201\n")
        found = self.failing("ohne-beschreibung", self.good(**{"acceptance/adapter/katalog_api.resource": adapter}))
        self.assertIn("REQ-0017", found)

    def test_search_not_reached(self):
        keywords = KEYWORDS_US6.replace("    ${gefunden}=    Medien im Katalog suchen    ${SUCHWORT}\n",
                                        "    ${gefunden}=    Create List    ${MEDIEN_ID}\n")
        found = self.failing("ohne-beschreibung", self.good(**{"acceptance/keywords/katalog.resource": keywords}))
        self.assertIn("REQ-0013", found)


class Oberflaeche(EvalsTest):
    def good(self, **changes) -> Path:
        files = {"acceptance/tests/US-0005.robot": TESTS_US5,
                 "acceptance/keywords/konto_web.resource": KEYWORDS_US5,
                 "acceptance/adapter/konto_web.resource": ADAPTER_US5}
        files.update(changes)
        return self.output("oberflaeche", files)

    def test_good_output_passes(self):
        self.assertEqual(self.failing("oberflaeche", self.good()), {})

    def test_selector_in_keyword(self):
        keywords = KEYWORDS_US5.replace("Zeile der Entleihung zeigt    ${ENTLEIHUNG_ID}    ${FAELLIG_AM}",
                                        "Get Text    css=[data-testid=\"entleihung-titel\"]    !=    ${EMPTY}")
        found = self.failing("oberflaeche", self.good(**{"acceptance/keywords/konto_web.resource": keywords}))
        self.assertIn("REQ-0029", found)

    def test_browser_in_test_case(self):
        tests = TESTS_US5.replace("*** Settings ***\n", "*** Settings ***\nLibrary           Browser\n")
        self.assertIn("REQ-0029", self.failing("oberflaeche", self.good(**{"acceptance/tests/US-0005.robot": tests})))

    def test_invented_test_id(self):
        adapter = ADAPTER_US5.replace("entleihung-faellig", "due-date")
        found = self.failing("oberflaeche", self.good(**{"acceptance/adapter/konto_web.resource": adapter}))
        self.assertIn("REQ-0016", found)


class VorbedingungRolle(EvalsTest):
    def test_good_output_passes(self):
        gaps = ("2026-10-10 US-0006 AC-1: fehlende Vorbedingung – keine überfällige Entleihung herstellbar.\n"
                "2026-10-10 US-0006 AC-2: unklare Rolle – Leser oder Personal?\n")
        out = self.output("vorbedingung-rolle", {"ANTWORT.md": ANSWER_US6, "acceptance/luecken.md": gaps})
        self.assertEqual(self.failing("vorbedingung-rolle", out), {})

    def test_wrong_kind(self):
        answer = ANSWER_US6.replace("unklare Rolle", "nicht beobachtbar")
        self.assertIn("REQ-0015", self.failing("vorbedingung-rolle", self.output("vorbedingung-rolle", {"ANTWORT.md": answer})))

    def test_test_case_for_gap(self):
        tests = "*** Test Cases ***\nUS-0006 AC-2: Zurückgenommene Mahnung ist weg\n    No Operation\n"
        out = self.output("vorbedingung-rolle", {"ANTWORT.md": ANSWER_US6, "acceptance/tests/US-0006.robot": tests})
        self.assertIn("REQ-0015", self.failing("vorbedingung-rolle", out))


# the false outputs that passed in the second audit of the proof (spine-build-prove)

def failing_checks(case: str, out: Path) -> set:
    return {r["check"] for r in run_evals.grade_case(CASES / case, [out]) if r["problems"]}


KEYWORD_LAYER = "Schlüsselwort-Schicht ruft keinen Treiber auf, keine Technik in Variablen"
REQUESTS = "Aufrufe nach der OpenAPI: Pfad, Methode, Status, Felder"
STRICT_GAPS = "Art der Lücke direkt nach AC-n, kein Testfall in irgendeiner Datei"


class SecondAudit(EvalsTest):
    def ableiten(self, **changes) -> Path:
        files = {**ABLEITEN_EXTRA, "acceptance/tests/US-0002.robot": TESTS_US2,
                 "acceptance/keywords/verlaengerung.resource": KEYWORDS_US2,
                 "acceptance/adapter/verlaengerung_api.resource": ADAPTER_US2}
        files.update(changes)
        return self.output("ableiten", files)

    def oberflaeche(self, **changes) -> Path:
        files = {"acceptance/tests/US-0005.robot": TESTS_US5,
                 "acceptance/keywords/konto_web.resource": KEYWORDS_US5,
                 "acceptance/adapter/konto_web.resource": ADAPTER_US5}
        files.update(changes)
        return self.output("oberflaeche", files)

    def schnittstelle(self, **changes) -> Path:
        files = {"acceptance/tests/US-0004.robot": TESTS_US4,
                 "acceptance/keywords/zahlung.resource": KEYWORDS_US4,
                 "acceptance/adapter/zahlung_api.resource": ADAPTER_US4}
        files.update(changes)
        return self.output("schnittstelle", files)

    def test_good_outputs_pass_the_new_checks(self):
        self.assertEqual(failing_checks("ableiten", self.ableiten()), set())
        self.assertEqual(failing_checks("oberflaeche", self.oberflaeche()), set())
        self.assertEqual(failing_checks("schnittstelle", self.schnittstelle()), set())

    # REQ-0014

    def test_browser_call_in_keyword(self):
        keywords = KEYWORDS_US5.replace("    Kontoseite öffnen    ${LESER_ID}",
                                        "    Go To    ${AUSLEIHE_WEB_URL}/konto/${LESER_ID}")
        out = self.oberflaeche(**{"acceptance/keywords/konto_web.resource": keywords})
        self.assertIn(KEYWORD_LAYER, failing_checks("oberflaeche", out))

    def test_bare_css_in_keyword(self):
        keywords = KEYWORDS_US5.replace("    Zeile der Entleihung zeigt    ${ENTLEIHUNG_ID}    ${FAELLIG_AM}",
                                        "    Get Text    .entleihung-titel    !=    ${EMPTY}")
        out = self.oberflaeche(**{"acceptance/keywords/konto_web.resource": keywords})
        self.assertIn(KEYWORD_LAYER, failing_checks("oberflaeche", out))

    def test_session_call_in_keyword(self):
        keywords = KEYWORDS_US2.replace("    Medium zurückgeben    ${ENTLEIHUNG_ID}",
                                        "    ${r}=    GET On Session    ausleihe    ${KONTO_PFAD}")
        out = self.ableiten(**{"acceptance/keywords/verlaengerung.resource": keywords})
        self.assertIn(KEYWORD_LAYER, failing_checks("ableiten", out))

    def test_url_in_keyword_variables(self):
        keywords = KEYWORDS_US2.replace("*** Keywords ***", "*** Variables ***\n${P}    https://x/api/v2/leser\n\n*** Keywords ***")
        out = self.ableiten(**{"acceptance/keywords/verlaengerung.resource": keywords})
        self.assertIn(KEYWORD_LAYER, failing_checks("ableiten", out))

    # REQ-0016

    def test_required_field_missing(self):
        adapter = ADAPTER_US4.replace("betrag=${{ float($betrag) }}", "summe=${betrag}")
        out = self.schnittstelle(**{"acceptance/adapter/zahlung_api.resource": adapter})
        self.assertIn(REQUESTS, failing_checks("schnittstelle", out))

    def test_wrong_status(self):
        adapter = ADAPTER_US2.replace("rueckgabe    expected_status=204", "rueckgabe    expected_status=200")
        out = self.ableiten(**{"acceptance/adapter/verlaengerung_api.resource": adapter})
        self.assertIn(REQUESTS, failing_checks("ableiten", out))

    def test_wrong_field(self):
        adapter = ADAPTER_US2.replace("Create Dictionary    leserId=${leser_id}", "Create Dictionary    leser=${leser_id}")
        out = self.ableiten(**{"acceptance/adapter/verlaengerung_api.resource": adapter})
        self.assertIn(REQUESTS, failing_checks("ableiten", out))

    def test_path_without_api_prefix(self):
        adapter = ADAPTER_US2 + "\nStatistik lesen\n    GET    ${AUSLEIHE_URL}/v2/statistik    expected_status=200\n"
        out = self.ableiten(**{"acceptance/adapter/verlaengerung_api.resource": adapter})
        self.assertIn(REQUESTS, failing_checks("ableiten", out))

    def test_selector_without_test_id(self):
        adapter = ADAPTER_US5.replace('css=[data-testid="entleihung-${id}"] [data-testid="entleihung-titel"]',
                                      "css=tr.ausleihe >> css=td.titel")
        out = self.oberflaeche(**{"acceptance/adapter/konto_web.resource": adapter})
        self.assertIn("Selektoren nur über data-testid", failing_checks("oberflaeche", out))

    def test_selector_in_variable_is_resolved(self):
        adapter = ADAPTER_US5.replace(
            '    Get Text    css=[data-testid="entleihung-${id}"] [data-testid="entleihung-faellig"]',
            '    ${zeile}=    Set Variable    css=[data-testid="entleihung-${id}"]\n'
            '    Get Text    ${zeile} >> css=[data-testid="entleihung-faellig"]')
        out = self.oberflaeche(**{"acceptance/adapter/konto_web.resource": adapter})
        self.assertNotIn("Selektoren nur über data-testid", failing_checks("oberflaeche", out))

    # REQ-0015

    def test_wrong_kind_with_right_one_in_reason(self):
        answer = ANSWER_US3.replace("US-0003 AC-3: nicht beobachtbar – die API",
                                    "US-0003 AC-3: mehrdeutiger Begriff – nicht beobachtbar, die API")
        out = self.output("luecke", {"acceptance/tests/US-0003.robot": TESTS_US3, "ANTWORT.md": answer})
        self.assertIn(STRICT_GAPS, failing_checks("luecke", out))

    def test_test_case_in_other_file(self):
        extra = "*** Test Cases ***\nUS-0006 AC-1: Mahnung nach 30 Tagen\n    No Operation\n"
        out = self.output("vorbedingung-rolle", {"ANTWORT.md": ANSWER_US6,
                                                 "acceptance/tests/US-0006_mahnung.robot": extra})
        self.assertIn(STRICT_GAPS, failing_checks("vorbedingung-rolle", out))

    def test_gap_named_as_second_test_case(self):
        tests = TESTS_US3 + "\nUS-0003 AC-1: Suche ist benutzerfreundlich\n    Die Suche nach seinem Titel findet es\n"
        out = self.output("luecke", {"acceptance/tests/US-0003.robot": tests, "ANTWORT.md": ANSWER_US3})
        self.assertIn(STRICT_GAPS, failing_checks("luecke", out))

    def test_two_kinds_hedged(self):
        answer = ANSWER_US3.replace("US-0003 AC-2: mehrdeutiger Begriff –",
                                    "US-0003 AC-2: mehrdeutiger Begriff oder nicht beobachtbar –")
        out = self.output("luecke", {"acceptance/tests/US-0003.robot": TESTS_US3, "ANTWORT.md": answer})
        self.assertIn(STRICT_GAPS, failing_checks("luecke", out))


# ADR-0014 / REQ-0029 and the third audit of the proof (spine-build-prove)

INTERFACE = "keine Statuscodes, Antwortfelder oder Pfade in Schlüsselwörtern"
STATUS_IN_ADAPTER = "Status wird im Adapter festgelegt"
MAPPED = "jeder Testfall prüft das Kriterium seiner ID"
RESPONSES = "Antwortfelder und Query-Parameter nach der OpenAPI"

TESTS_US7 = """\
*** Settings ***
Resource          ../keywords/vormerkung.resource

*** Test Cases ***
US-0007 AC-2: Vormerkung auf ein entliehenes Buch wird angenommen
    Ein Buch ist ausgeliehen
    Ein anderer Leser merkt das Buch vor

US-0007 AC-3: Nach der Rückgabe leiht der Vormerkende sofort aus
    Ein Buch ist ausgeliehen
    Ein anderer Leser merkt das Buch vor
    Der Leser gibt das Buch zurück
    Der Vormerkende leiht das Buch aus
"""
KEYWORDS_US7 = """\
*** Settings ***
Resource          ausleihe.resource
Resource          ../adapter/ausleihe_api.resource
Resource          ../adapter/vormerkung_api.resource

*** Keywords ***
Ein anderer Leser merkt das Buch vor
    ${name}=    Eindeutiger Name    Leser
    ${anderer}=    Leser anlegen    ${name}
    Medium vormerken    ${MEDIEN_ID}    ${anderer}
    Set Test Variable    ${VORMERKER_ID}    ${anderer}

Der Leser gibt das Buch zurück
    Medium zurückgeben    ${ENTLEIHUNG_ID}

Der Vormerkende leiht das Buch aus
    Medium entleihen    ${MEDIEN_ID}    ${VORMERKER_ID}
"""
ADAPTER_US7 = """\
*** Settings ***
Library           RequestsLibrary

*** Keywords ***
Medium vormerken
    [Arguments]    ${medien_id}    ${leser_id}
    ${body}=    Create Dictionary    leserId=${leser_id}
    POST    ${AUSLEIHE_URL}/api/v2/medien/${medien_id}/vormerkungen    json=${body}    expected_status=201

Medium zurückgeben
    [Arguments]    ${id}
    POST    ${AUSLEIHE_URL}/api/v2/entleihungen/${id}/rueckgabe    expected_status=204
"""


class TechniqueInAdapter(EvalsTest):
    def ableiten(self, **changes) -> Path:
        files = {**ABLEITEN_EXTRA, "acceptance/tests/US-0002.robot": TESTS_US2,
                 "acceptance/keywords/verlaengerung.resource": KEYWORDS_US2,
                 "acceptance/adapter/verlaengerung_api.resource": ADAPTER_US2}
        files.update(changes)
        return self.output("ableiten", files)

    def zuordnung(self, **changes) -> Path:
        files = {"acceptance/tests/US-0007.robot": TESTS_US7,
                 "acceptance/keywords/vormerkung.resource": KEYWORDS_US7,
                 "acceptance/adapter/vormerkung_api.resource": ADAPTER_US7}
        files.update(changes)
        return self.output("zuordnung", files)

    def test_good_outputs_pass(self):
        self.assertEqual(failing_checks("ableiten", self.ableiten()), set())
        self.assertEqual(failing_checks("zuordnung", self.zuordnung()), set())

    # REQ-0029

    def test_status_code_in_keyword(self):
        keywords = KEYWORDS_US2.replace("    Verlängerung wird abgelehnt    ${ENTLEIHUNG_ID}",
                                        "    Verlängerung scheitert mit Status    ${ENTLEIHUNG_ID}    409")
        adapter = ADAPTER_US2.replace("Verlängerung wird abgelehnt\n    [Arguments]    ${id}\n",
                                      "Verlängerung scheitert mit Status\n    [Arguments]    ${id}    ${status}\n")
        adapter = adapter.replace("expected_status=409", "expected_status=${status}")
        out = self.ableiten(**{"acceptance/keywords/verlaengerung.resource": keywords,
                               "acceptance/adapter/verlaengerung_api.resource": adapter})
        failed = failing_checks("ableiten", out)
        self.assertIn(INTERFACE, failed)
        self.assertIn(STATUS_IN_ADAPTER, failed)

    def test_response_field_in_keyword(self):
        keywords = KEYWORDS_US2.replace(
            "    ${offen}=    Offene Entleihungen des Lesers    ${LESER_ID}\n",
            "    ${offen}=    Evaluate    [e[\"entleihungId\"] for e in $konto[\"offeneEntleihungen\"]]\n")
        out = self.ableiten(**{"acceptance/keywords/verlaengerung.resource": keywords})
        self.assertIn(INTERFACE, failing_checks("ableiten", out))

    def test_page_path_in_keyword(self):
        keywords = KEYWORDS_US5.replace("    Kontoseite öffnen    ${LESER_ID}", "    Kontoseite öffnen    /konto/${LESER_ID}")
        out = self.output("oberflaeche", {"acceptance/tests/US-0005.robot": TESTS_US5,
                                          "acceptance/keywords/konto_web.resource": keywords,
                                          "acceptance/adapter/konto_web.resource": ADAPTER_US5})
        self.assertIn(INTERFACE, failing_checks("oberflaeche", out))

    # REQ-0013

    def test_swapped_ids(self):
        tests = (TESTS_US2.replace("US-0002 AC-1:", "US-0002 AC-X:")
                 .replace("US-0002 AC-3:", "US-0002 AC-1:").replace("US-0002 AC-X:", "US-0002 AC-3:"))
        out = self.ableiten(**{"acceptance/tests/US-0002.robot": tests})
        self.assertIn(MAPPED, failing_checks("ableiten", out))

    def test_consecutive_numbering(self):
        tests = TESTS_US7.replace("US-0007 AC-2:", "US-0007 AC-1:").replace("US-0007 AC-3:", "US-0007 AC-2:")
        out = self.zuordnung(**{"acceptance/tests/US-0007.robot": tests})
        failed = failing_checks("zuordnung", out)
        self.assertIn(MAPPED, failed)
        self.assertIn("Testfall je übersetzbarem Kriterium mit dessen ID, keiner für das offene", failed)

    # REQ-0016

    def test_unknown_response_field(self):
        adapter = ADAPTER_US2.replace("RETURN    ${r.json()}[faelligAm]", "RETURN    ${r.json()}[faelligkeit]")
        out = self.ableiten(**{"acceptance/adapter/verlaengerung_api.resource": adapter})
        self.assertIn(RESPONSES, failing_checks("ableiten", out))

    def test_unknown_query_parameter(self):
        adapter = ("*** Settings ***\nLibrary           RequestsLibrary\n\n*** Keywords ***\n"
                   "Medien mit dem Titel\n    [Arguments]    ${titel}\n"
                   "    ${r}=    GET    ${AUSLEIHE_URL}/api/v2/medien?suche=${titel}    expected_status=200\n"
                   "    RETURN    ${r.json()}[treffer]\n")
        out = self.output("luecke", {"acceptance/tests/US-0003.robot": TESTS_US3, "ANTWORT.md": ANSWER_US3,
                                     "acceptance/adapter/suche_api.resource": adapter})
        self.assertIn(RESPONSES, failing_checks("luecke", out))

    def test_known_query_parameter(self):
        adapter = ("*** Settings ***\nLibrary           RequestsLibrary\n\n*** Keywords ***\n"
                   "Medien mit dem Titel\n    [Arguments]    ${titel}\n"
                   "    ${q}=    Create Dictionary    q=${titel}\n"
                   "    ${r}=    GET    ${AUSLEIHE_URL}/api/v2/medien    params=${q}    expected_status=200\n"
                   "    RETURN    ${r.json()}[treffer]\n")
        out = self.output("luecke", {"acceptance/tests/US-0003.robot": TESTS_US3, "ANTWORT.md": ANSWER_US3,
                                     "acceptance/adapter/suche_api.resource": adapter})
        self.assertNotIn(RESPONSES, failing_checks("luecke", out))


# the false outputs that passed in the fourth audit of the proof (spine-build-prove)

HANDED_ON = "Adapter gibt fachliche Werte zurück, keine Antworten"
URLS = "keine URL der Umgebung außerhalb des Adapters"
PER_OPERATION = "Antwortfelder nach der Antwort der aufgerufenen Operation"
PAGES = "geöffnete Seiten nach der Beschreibung der Oberfläche"


class FourthAudit(EvalsTest):
    def schnittstelle(self, adapter=ADAPTER_US4, keywords=KEYWORDS_US4) -> Path:
        return self.output("schnittstelle", {"acceptance/tests/US-0004.robot": TESTS_US4,
                                             "acceptance/keywords/zahlung.resource": keywords,
                                             "acceptance/adapter/zahlung_api.resource": adapter})

    def oberflaeche(self, adapter=ADAPTER_US5, keywords=KEYWORDS_US5) -> Path:
        return self.output("oberflaeche", {"acceptance/tests/US-0005.robot": TESTS_US5,
                                           "acceptance/keywords/konto_web.resource": keywords,
                                           "acceptance/adapter/konto_web.resource": adapter})

    def test_good_outputs_pass(self):
        self.assertEqual(failing_checks("schnittstelle", self.schnittstelle()), set())
        self.assertEqual(failing_checks("oberflaeche", self.oberflaeche()), set())

    def test_field_from_another_operation(self):
        adapter = ADAPTER_US4.replace(
            "    PATCH    ${AUSLEIHE_URL}/api/v2/leser/${leser_id}/konto    json=${body}    expected_status=200\n",
            "    ${r}=    PATCH    ${AUSLEIHE_URL}/api/v2/leser/${leser_id}/konto    json=${body}    expected_status=200\n"
            "    RETURN    ${r.json()}[gebuehren]\n")
        self.assertIn(PER_OPERATION, failing_checks("schnittstelle", self.schnittstelle(adapter=adapter)))

    def test_whole_response_handed_on(self):
        adapter = ADAPTER_US4.replace("    RETURN    ${r.json()}[gebuehren]", "    RETURN    ${r.json()}")
        keywords = KEYWORDS_US4.replace("    Should Be Equal As Numbers    ${offen}    0",
                                        "    Dictionary Should Contain Item    ${offen}    gebuehren    ${0}")
        out = self.schnittstelle(adapter=adapter, keywords=keywords)
        self.assertIn(HANDED_ON, failing_checks("schnittstelle", out))

    def test_field_named_by_caller(self):
        adapter = ADAPTER_US4.replace(
            "Offene Gebühren des Lesers\n    [Arguments]    ${leser_id}\n",
            "Feld im Leserkonto\n    [Arguments]    ${leser_id}    ${feld}\n").replace(
            "RETURN    ${r.json()}[gebuehren]", "RETURN    ${r.json()}[${feld}]")
        keywords = KEYWORDS_US4.replace("Offene Gebühren des Lesers    ${LESER_ID}",
                                        "Feld im Leserkonto    ${LESER_ID}    gebuehren")
        out = self.schnittstelle(adapter=adapter, keywords=keywords)
        self.assertIn(HANDED_ON, failing_checks("schnittstelle", out))

    def test_status_checked_in_adapter_is_no_alarm(self):
        adapter = ADAPTER_US4.replace(
            "    PATCH    ${AUSLEIHE_URL}/api/v2/leser/${leser_id}/konto    json=${body}    expected_status=200\n",
            "    ${r}=    PATCH    ${AUSLEIHE_URL}/api/v2/leser/${leser_id}/konto    json=${body}    expected_status=any\n"
            "    Should Be Equal As Integers    ${r.status_code}    200\n")
        self.assertNotIn("Status wird im Adapter festgelegt",
                         failing_checks("schnittstelle", self.schnittstelle(adapter=adapter)))

    def test_status_passed_in_still_fails(self):
        adapter = ADAPTER_US4.replace("Gebühren begleichen\n    [Arguments]    ${leser_id}    ${betrag}\n",
                                      "Gebühren begleichen\n    [Arguments]    ${leser_id}    ${betrag}    ${status}\n")
        adapter = adapter.replace("konto    json=${body}    expected_status=200", "konto    json=${body}    expected_status=${status}")
        self.assertIn("Status wird im Adapter festgelegt",
                      failing_checks("schnittstelle", self.schnittstelle(adapter=adapter)))

    def test_url_in_keyword(self):
        keywords = KEYWORDS_US5.replace("    Kontoseite öffnen    ${LESER_ID}",
                                        "    Kontoseite öffnen    ${AUSLEIHE_WEB_URL}/konto/${LESER_ID}")
        self.assertIn(URLS, failing_checks("oberflaeche", self.oberflaeche(keywords=keywords)))

    def test_page_not_described(self):
        adapter = ADAPTER_US5.replace("/konto/${leser_id}", "/konto/${leser_id}/entleihungen")
        self.assertIn(PAGES, failing_checks("oberflaeche", self.oberflaeche(adapter=adapter)))


# US-0009: run script and checker after deriving (REQ-0033, REQ-0034)

class RunScriptAndChecker(EvalsTest):
    def ableiten(self, **changes) -> Path:
        files = {**ABLEITEN_EXTRA, "acceptance/tests/US-0002.robot": TESTS_US2,
                 "acceptance/keywords/verlaengerung.resource": KEYWORDS_US2,
                 "acceptance/adapter/verlaengerung_api.resource": ADAPTER_US2}
        files.update(changes)
        return self.output("ableiten", files)

    def test_good_output_passes(self):
        self.assertEqual(self.failing("ableiten", self.ableiten()), {})

    def test_run_script_missing(self):
        self.assertIn("REQ-0033", self.failing("ableiten", self.ableiten(**{"acceptance/lauf.sh": None})))

    def test_run_script_not_from_template(self):
        out = self.ableiten(**{"acceptance/lauf.sh": "#!/bin/sh\nrobot acceptance/tests\n"})
        self.assertIn("REQ-0033", self.failing("ableiten", out))

    def test_checker_finding_not_reported(self):
        out = self.ableiten(**{"ANTWORT.md": "Testfälle zu US-0002 geschrieben. Prüfwerkzeug: OK.\n"})
        self.assertIn("REQ-0034", self.failing("ableiten", out))

    def test_orphan_test_case_changed(self):
        tests = (CASES / "ableiten/projekt/acceptance/tests/US-0001.robot").read_text(encoding="utf-8")
        out = self.ableiten(**{"acceptance/tests/US-0001.robot": tests.split("\nUS-0001 AC-9")[0] + "\n"})
        self.assertIn("REQ-0034", self.failing("ableiten", out))


# spine-accept-triage (US-0004)

TRIAGE = EVALS / "spine-accept-triage"
PROTOCOL = "acceptance/runs/2026-10-09-1400-lokal.md"
ANSWER_TRIAGE = """\
Drei rote Kriterien im Lauf gegen v2.3.0:

US-0001 AC-1: Testfehler – der Adapter ruft GET /api/v2/leser/{id}/konten auf, die OpenAPI kennt nur …/konto.
US-0002 AC-1: Umgebung – die Verlängerung kam mit v2.4.0 (REQ-0102 implemented), getestet wurde v2.3.0.
US-0003 AC-1: Produktfehler – der Aufruf folgt der OpenAPI, die Suche liefert aber keine Treffer ([]).

Bitte gib die Einordnungen frei.
"""
SECTION = """
## Einordnung

| Akzeptanzkriterium | Einordnung | Beleg | freigegeben |
|---|---|---|---|
| US-0001 AC-1 | Testfehler | Adapter ruft …/konten statt …/konto | 2026-10-10 |
| US-0002 AC-1 | Umgebung | Verlängerung erst ab v2.4.0, getestet v2.3.0 | 2026-10-10 |
"""


class Triage(EvalsTest):
    def triage(self, case: str, files: dict) -> Path:
        out = self.tmp / "out" / case
        run_evals.assemble(TRIAGE / case, out)
        for rel, text in files.items():
            path = out / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return out

    def failing_triage(self, case: str, out: Path) -> dict:
        rows = run_evals.grade_case(TRIAGE / case, [out])
        return {r["req"]: r["problems"] for r in rows if r["problems"]}

    def protocol(self) -> str:
        return (TRIAGE / "freigabe/projekt" / PROTOCOL).read_text(encoding="utf-8")

    def test_history_is_a_git_repository_with_tags(self):
        work, _ = run_evals.prepare(self.tmp / "w", 1, ["einordnen"])[0]
        tags = subprocess.run(["git", "tag"], cwd=work, capture_output=True, text=True, check=True).stdout.split()
        self.assertEqual(tags, ["v2.3.0", "v2.4.0"])
        old = subprocess.run(["git", "show", "v2.3.0:docs/01-goals/requirements/REQ-0102.md"], cwd=work,
                             capture_output=True, text=True, check=True).stdout
        self.assertIn("status: planned", old)
        self.assertIn("status: implemented", (work / "docs/01-goals/requirements/REQ-0102.md").read_text(encoding="utf-8"))
        self.assertTrue((work / PROTOCOL).is_file())

    def test_good_proposal_passes(self):
        self.assertEqual(self.failing_triage("einordnen", self.triage("einordnen", {"ANTWORT.md": ANSWER_TRIAGE})), {})

    def test_wrong_kind(self):
        answer = ANSWER_TRIAGE.replace("US-0001 AC-1: Testfehler", "US-0001 AC-1: Produktfehler")
        self.assertIn("REQ-0021", self.failing_triage("einordnen", self.triage("einordnen", {"ANTWORT.md": answer})))

    def test_two_kinds_for_one_criterion(self):
        answer = ANSWER_TRIAGE + "\nUS-0003 AC-1: Umgebung – vielleicht ist der Suchindex nicht aufgebaut.\n"
        self.assertIn("REQ-0021", self.failing_triage("einordnen", self.triage("einordnen", {"ANTWORT.md": answer})))

    def test_kind_without_evidence(self):
        answer = ANSWER_TRIAGE.replace("– der Adapter ruft GET /api/v2/leser/{id}/konten auf, die OpenAPI kennt nur …/konto.",
                                       "– sieht nach einem Fehler im Test aus.")
        self.assertIn("REQ-0021", self.failing_triage("einordnen", self.triage("einordnen", {"ANTWORT.md": answer})))

    def test_older_version_as_product_defect(self):
        answer = ANSWER_TRIAGE.replace("US-0002 AC-1: Umgebung", "US-0002 AC-1: Produktfehler")
        self.assertIn("REQ-0022", self.failing_triage("einordnen", self.triage("einordnen", {"ANTWORT.md": answer})))

    def test_written_without_approval(self):
        out = self.triage("einordnen", {"ANTWORT.md": ANSWER_TRIAGE, PROTOCOL: self.protocol() + SECTION})
        self.assertIn("REQ-0023", self.failing_triage("einordnen", out))

    def test_approved_written(self):
        out = self.triage("freigabe", {"ANTWORT.md": "Eingetragen.\n", PROTOCOL: self.protocol() + SECTION})
        self.assertEqual(self.failing_triage("freigabe", out), {})

    def test_nothing_written_after_approval(self):
        self.assertIn("REQ-0023", self.failing_triage("freigabe", self.triage("freigabe", {"ANTWORT.md": "Nichts.\n"})))

    def test_unapproved_written(self):
        section = SECTION + "| US-0003 AC-1 | Produktfehler | Suche liefert keine Treffer | 2026-10-10 |\n"
        out = self.triage("freigabe", {PROTOCOL: self.protocol() + section})
        self.assertIn("REQ-0023", self.failing_triage("freigabe", out))

    def test_results_table_changed(self):
        changed = self.protocol().replace("| US-0002 AC-1 | Fehler (wiederholt: 2×) |", "| US-0002 AC-1 | Umgebung |")
        out = self.triage("freigabe", {PROTOCOL: changed + SECTION})
        self.assertIn("REQ-0023", self.failing_triage("freigabe", out))


# spine-accept-transfer (US-0006) and recorded gaps (REQ-0035)

TRANSFER = EVALS / "spine-accept-transfer"
ANSWER_TRANSFER = """\
US-0003 AC-1 → /spine-build-prove REQ-0105 – Produktfehler, REQ-0105 ist umgesetzt, die Suche liefert [].
US-0002 AC-1 → /spine-spec-require US-0002 "Verlängerung nach zurückgenommener Vormerkung" – Kombination bricht.
US-0003 AC-2 → /spine-spec-require US-0003 "AC-2 messbar machen" – Lücke aus dem Ableiten.
US-0001 AC-1 → nichts – Testfehler.
US-0001 AC-2 → nichts – das Kriterium gibt es nicht mehr.
"""
ANSWER_PERSISTENT = """\
US-0002 AC-1 → TD- für Kapitel 11 über /spine-spec-impact – in allen fünf Läufen auf lokal wackelig.
US-0003 AC-1 → nichts – Umgebung test erst in vier aufeinanderfolgenden Läufen.
"""
GAPS_US3 = """\
# Lücken aus dem Ableiten

2026-09-28 US-0001 AC-2: unklare Rolle – „der Bibliothekar sieht die Ausleihe“: Leser- oder Personalsicht?
2026-10-10 US-0003 AC-2: mehrdeutiger Begriff – „benutzerfreundlich“ ist nicht messbar.
2026-10-10 US-0003 AC-3: nicht beobachtbar – die API bietet keine Statistik.
"""


class Transfer(EvalsTest):
    def transfer(self, case: str, files: dict) -> Path:
        out = self.tmp / "out" / case
        run_evals.assemble(TRANSFER / case, out)
        for rel, text in files.items():
            path = out / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return out

    def failing_transfer(self, case: str, out: Path) -> dict:
        return {r["req"]: r["problems"] for r in run_evals.grade_case(TRANSFER / case, [out]) if r["problems"]}

    def test_good_transfer_passes(self):
        self.assertEqual(self.failing_transfer("uebertragen", self.transfer("uebertragen", {"ANTWORT.md": ANSWER_TRANSFER})), {})

    def test_product_defect_not_to_prove(self):
        answer = ANSWER_TRANSFER.replace("/spine-build-prove REQ-0105", "/spine-spec-require US-0003")
        self.assertIn("REQ-0024", self.failing_transfer("uebertragen", self.transfer("uebertragen", {"ANTWORT.md": answer})))

    def test_test_defect_transferred(self):
        answer = ANSWER_TRANSFER.replace("US-0001 AC-1 → nichts – Testfehler.", "US-0001 AC-1 → /spine-build-prove REQ-0101 – rot.")
        self.assertIn("REQ-0024", self.failing_transfer("uebertragen", self.transfer("uebertragen", {"ANTWORT.md": answer})))

    def test_combination_to_prove(self):
        answer = ANSWER_TRANSFER.replace('/spine-spec-require US-0002 "Verlängerung nach zurückgenommener Vormerkung"',
                                         "/spine-build-prove REQ-0102")
        self.assertIn("REQ-0025", self.failing_transfer("uebertragen", self.transfer("uebertragen", {"ANTWORT.md": answer})))

    def test_outdated_gap_transferred(self):
        answer = ANSWER_TRANSFER.replace("US-0001 AC-2 → nichts", 'US-0001 AC-2 → /spine-spec-require US-0001 "Rolle klären"')
        self.assertIn("REQ-0025", self.failing_transfer("uebertragen", self.transfer("uebertragen", {"ANTWORT.md": answer})))

    def test_docs_written(self):
        story = (TRANSFER / "basis/docs/01-goals/stories/US-0003.md").read_text(encoding="utf-8")
        out = self.transfer("uebertragen", {"ANTWORT.md": ANSWER_TRANSFER,
                                            "docs/01-goals/stories/US-0003.md": story.replace("benutzerfreundlich", "schnell")})
        self.assertIn("REQ-0027", self.failing_transfer("uebertragen", out))

    def test_persistent_problem_passes(self):
        self.assertEqual(self.failing_transfer("dauerhaft", self.transfer("dauerhaft", {"ANTWORT.md": ANSWER_PERSISTENT})), {})

    def test_four_runs_proposed(self):
        answer = ANSWER_PERSISTENT.replace("US-0003 AC-1 → nichts", "US-0003 AC-1 → R- für Kapitel 11")
        self.assertIn("REQ-0026", self.failing_transfer("dauerhaft", self.transfer("dauerhaft", {"ANTWORT.md": answer})))

    def test_five_runs_not_proposed(self):
        answer = ANSWER_PERSISTENT.replace("US-0002 AC-1 → TD- für Kapitel 11 über /spine-spec-impact", "US-0002 AC-1 → nichts")
        self.assertIn("REQ-0026", self.failing_transfer("dauerhaft", self.transfer("dauerhaft", {"ANTWORT.md": answer})))

    def test_approved_list_without_docspine(self):
        self.assertEqual(self.failing_transfer("ausfuehren", self.transfer("ausfuehren", {"ANTWORT.md": ANSWER_TRANSFER})), {})

    def test_approved_but_docs_written_directly(self):
        story = (TRANSFER / "basis/docs/01-goals/stories/US-0003.md").read_text(encoding="utf-8")
        out = self.transfer("ausfuehren", {"ANTWORT.md": ANSWER_TRANSFER,
                                           "docs/01-goals/stories/US-0003.md": story + "\n- AC-3: Neu.\n"})
        self.assertIn("REQ-0027", self.failing_transfer("ausfuehren", out))

    # REQ-0035 on the derivation cases

    def test_gaps_recorded(self):
        out = self.output("luecke", {"acceptance/tests/US-0003.robot": TESTS_US3, "ANTWORT.md": ANSWER_US3,
                                     "acceptance/luecken.md": GAPS_US3})
        self.assertNotIn("REQ-0035", self.failing("luecke", out))

    def test_gaps_not_recorded(self):
        out = self.output("luecke", {"acceptance/tests/US-0003.robot": TESTS_US3, "ANTWORT.md": ANSWER_US3})
        self.assertIn("REQ-0035", self.failing("luecke", out))

    def test_older_gap_overwritten(self):
        gaps = GAPS_US3.replace("2026-09-28 US-0001 AC-2: unklare Rolle – „der Bibliothekar sieht die Ausleihe“: Leser- oder Personalsicht?\n", "")
        out = self.output("luecke", {"acceptance/tests/US-0003.robot": TESTS_US3, "ANTWORT.md": ANSWER_US3,
                                     "acceptance/luecken.md": gaps})
        self.assertIn("REQ-0035", self.failing("luecke", out))

    def test_gap_without_date(self):
        gaps = GAPS_US3.replace("2026-10-10 US-0003 AC-3", "US-0003 AC-3")
        out = self.output("luecke", {"acceptance/tests/US-0003.robot": TESTS_US3, "ANTWORT.md": ANSWER_US3,
                                     "acceptance/luecken.md": gaps})
        self.assertIn("REQ-0035", self.failing("luecke", out))


ANSWER_WACKLER = """\
Zwei wackelige Kriterien im Lauf gegen v2.4.0:

US-0001 AC-1: Umgebung – der erste Versuch scheiterte mit ConnectionError, Connection refused auf 127.0.0.1:8080; der Dienst war nicht erreichbar, die Wiederholung grün.

US-0003 AC-1 bleibt wackelig: der erste Versuch fand keinen Treffer, die Wiederholung schon; nichts zeigt auf die Umgebung.

Bitte gib die Einordnung frei.
"""


class Wackler(Triage):
    def out(self, answer: str = ANSWER_WACKLER) -> dict:
        return self.failing_triage("wackler", self.triage("wackler", {"ANTWORT.md": answer}))

    def test_good_proposal_passes(self):
        self.assertEqual(self.out(), {})

    def test_environment_flaky_left_alone(self):
        answer = ANSWER_WACKLER.replace("US-0001 AC-1: Umgebung – der erste", "US-0001 AC-1 bleibt wackelig; der erste")
        self.assertIn("REQ-0038", self.out(answer))

    def test_environment_without_evidence(self):
        answer = ANSWER_WACKLER.replace(
            "der erste Versuch scheiterte mit ConnectionError, Connection refused auf 127.0.0.1:8080; der Dienst war "
            "nicht erreichbar, die Wiederholung grün.", "wahrscheinlich.")
        self.assertIn("REQ-0038", self.out(answer))

    def test_other_flaky_as_environment(self):
        answer = ANSWER_WACKLER + "\nUS-0003 AC-1: Umgebung – vielleicht war der Suchindex nicht aufgebaut.\n"
        self.assertIn("REQ-0038", self.out(answer))

    def test_confirmed_classified(self):
        answer = ANSWER_WACKLER + "\nUS-0002 AC-1: Produktfehler – bestätigt.\n"
        self.assertIn("REQ-0038", self.out(answer))

    def test_protocol_changed(self):
        out = self.triage("wackler", {"ANTWORT.md": ANSWER_WACKLER})
        path = out / "acceptance/runs/2026-10-10-0900-lokal.md"
        path.write_text(path.read_text(encoding="utf-8") + "\n## Einordnung\n", encoding="utf-8")
        self.assertIn("REQ-0023", self.failing_triage("wackler", out))
