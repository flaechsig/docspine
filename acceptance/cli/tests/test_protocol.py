from __future__ import annotations

import datetime as dt
import json

from support import NOW, STORY, TESTS, ProjectTest, criterion, junit, req

from accspine import protocol

A1 = "US-0017 AC-1: Eingereicht sichtbar"
A2 = "US-0017 AC-2: Render kennt sie nicht"


class ProtocolTest(ProjectTest):
    def run_protocol(self, *xmls, now=NOW):
        self.write()
        files = [self.results(f"lauf{i}.xml", x) for i, x in enumerate(xmls)]
        return protocol.run(self.root, files, now)

    def row(self, text: str, key: str) -> str:
        line = next(l for l in text.splitlines() if l.startswith(f"| {key} |"))
        return line.split("|")[2].strip()


@req("REQ-0004")
class RunProtocol(ProtocolTest):
    def test_written_also_when_green(self):
        path, _ = self.run_protocol(junit({A1: "passed", A2: "passed"}))
        self.assertEqual(path.relative_to(self.root).as_posix(), "acceptance/runs/2026-10-10-0943-lokal.md")
        self.assertTrue(path.is_file())

    def test_first_line_and_details(self):
        path, _ = self.run_protocol(junit({A1: "passed", A2: "passed"}))
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.splitlines()[0], "Ergebnis: grün, 2 von 2 Akzeptanzkriterien bestätigt")
        self.assertIn("- Zeitpunkt: 2026-10-10 09:43", text)
        self.assertIn("- Versionsstand: abc1234", text)
        self.assertIn("- Umgebung: lokal", text)
        self.assertEqual(self.row(text, "US-0017 AC-1"), "bestätigt")
        self.assertIn("- ohne Testfall: 1 Kriterien", text)   # AC-3 is unclear, it has no test case (US-0017)
        self.assertFalse(any(l.startswith("| US-0017 AC-3 |") for l in text.splitlines()))

    @criterion("US-0017", "AC-2")
    def test_missing_coverage_in_protocol(self):
        self.write({"acceptance/tests/US-0017.robot": TESTS.replace(A2 + "\n", "")})
        path, _ = protocol.run(self.root, [self.results("l.xml", junit({A1: "passed"}))], NOW)
        text = path.read_text(encoding="utf-8")
        self.assertIn("- ohne Testfall: 2 Kriterien", text)   # US-0017 AC-2: one line, not one row each
        self.assertFalse(any(l.startswith("| US-0017 AC-2 |") for l in text.splitlines()))

    def test_english_project(self):
        # docspine reads the sections in the project language (ADR-0020)
        self.write({".spine/PROFILE.md": "---\nlanguage: en\n---\n",
                    "docs/01-goals/stories/US-0017.md": STORY.replace("## Akzeptanzkriterien", "## Acceptance criteria")})
        path, _ = protocol.run(self.root, [self.results("l.xml", junit({A1: "passed", A2: "passed"}))], NOW)
        self.assertEqual(path.read_text(encoding="utf-8").splitlines()[0],
                         "Result: green, 2 of 2 acceptance criteria confirmed")


@req("REQ-0005")
class Overview(ProtocolTest):
    def test_latest_run_per_environment(self):
        self.run_protocol(junit({A1: "passed", A2: "passed"}), now=dt.datetime(2026, 10, 9, 8, 0))
        self.run_protocol(junit({A1: "failed", A2: "passed"}, environment="lokal"), now=NOW)
        self.run_protocol(junit({A1: "passed", A2: "passed"}, environment="ci"), now=NOW)
        text = (self.root / "acceptance/runs/README.md").read_text(encoding="utf-8")
        self.assertIn("| lokal | [2026-10-10-0943-lokal.md](2026-10-10-0943-lokal.md) | Ergebnis: rot,", text)
        self.assertIn("| ci | [2026-10-10-0943-ci.md](2026-10-10-0943-ci.md) | Ergebnis: grün,", text)
        self.assertNotIn("2026-10-09", text)


@req("REQ-0006")
class LackingCapability(ProtocolTest):
    def test_not_run_because_capability_missing(self):
        self.write({"acceptance/umgebungen/lokal.py": 'UMGEBUNG = "lokal"\nFAEHIGKEITEN = {}\n'})
        path, _ = protocol.run(self.root, [self.results("l.xml", junit({A1: "passed"}))], NOW)
        self.assertEqual(self.row(path.read_text(encoding="utf-8"), "US-0017 AC-2"),
                         "nicht ausführbar (fehlt: ausfall-render)")

    def test_not_executable_does_not_make_red(self):
        self.write({"acceptance/umgebungen/lokal.py": 'FAEHIGKEITEN = {}\n'})
        path, _ = protocol.run(self.root, [self.results("l.xml", junit({A1: "passed"}))], NOW)
        self.assertFalse(path.read_text(encoding="utf-8").startswith("Ergebnis: rot"))


@req("REQ-0040")
class NotRun(ProtocolTest):
    def test_left_out_with_every_capability(self):
        path, _ = self.run_protocol(junit({A1: "passed"}))
        self.assertEqual(self.row(path.read_text(encoding="utf-8"), "US-0017 AC-2"), "nicht gelaufen")

    def test_skipped_with_every_capability(self):
        path, _ = self.run_protocol(junit({A1: "passed", A2: "skipped"}))
        self.assertEqual(self.row(path.read_text(encoding="utf-8"), "US-0017 AC-2"), "nicht gelaufen (übersprungen)")

    def test_capability_lacking_stays_not_executable(self):
        self.write({"acceptance/umgebungen/lokal.py": 'FAEHIGKEITEN = {}\n'})
        path, _ = protocol.run(self.root, [self.results("l.xml", junit({A1: "passed"}))], NOW)
        self.assertTrue(self.row(path.read_text(encoding="utf-8"), "US-0017 AC-2").startswith("nicht ausführbar"))

    def test_english_project(self):
        # docspine reads the sections in the project language (ADR-0020)
        self.write({".spine/PROFILE.md": "---\nlanguage: en\n---\n",
                    "docs/01-goals/stories/US-0017.md": STORY.replace("## Akzeptanzkriterien", "## Acceptance criteria")})
        path, _ = protocol.run(self.root, [self.results("l.xml", junit({A1: "passed"}))], NOW)
        self.assertEqual(self.row(path.read_text(encoding="utf-8"), "US-0017 AC-2"), "not run")


@req("REQ-0007")
class MissingVersionOrEnvironment(ProtocolTest):
    def test_no_version(self):
        with self.assertRaises(protocol.ProtocolError) as ctx:
            self.run_protocol(junit({A1: "passed"}, version=None))
        self.assertIn("Versionsstand", str(ctx.exception))
        self.assertFalse((self.root / "acceptance/runs").exists())

    def test_no_environment(self):
        with self.assertRaises(protocol.ProtocolError) as ctx:
            self.run_protocol(junit({A1: "passed"}, environment=None))
        self.assertIn("Umgebung", str(ctx.exception))


@req("REQ-0008")
class MergeMessage(ProtocolTest):
    def test_message(self):
        _, message = self.run_protocol(junit({A1: "passed", A2: "failed"}))
        self.assertEqual(message, "acc: Lauf 2026-10-10 lokal – rot (1/2)")


@req("REQ-0009")
class FlakyAfterRepetition(ProtocolTest):
    def test_red_then_green(self):
        path, _ = self.run_protocol(junit({A1: "failed", A2: "passed"}), junit({A1: "passed"}))
        text = path.read_text(encoding="utf-8")
        self.assertEqual(self.row(text, "US-0017 AC-1"), "wackelig (wiederholt)")
        self.assertTrue(text.startswith("Ergebnis: rot, 1 von 2"))

    def test_green_on_second_repetition(self):
        path, _ = self.run_protocol(junit({A1: "failed"}), junit({A1: "failed"}), junit({A1: "passed"}))
        self.assertEqual(self.row(path.read_text(encoding="utf-8"), "US-0017 AC-1"), "wackelig (wiederholt)")


@req("REQ-0010")
class ErrorAfterAllRepetitions(ProtocolTest):
    def test_red_in_every_attempt(self):
        path, _ = self.run_protocol(junit({A1: "failed"}), junit({A1: "failed"}), junit({A1: "failed"}))
        self.assertEqual(self.row(path.read_text(encoding="utf-8"), "US-0017 AC-1"), "Fehler (wiederholt: 2×)")

    def test_red_without_repetition(self):
        path, _ = self.run_protocol(junit({A1: "failed"}))
        self.assertEqual(self.row(path.read_text(encoding="utf-8"), "US-0017 AC-1"), "Fehler (wiederholt: 0×)")


@req("REQ-0011")
class StableAgainAfterFiveRuns(ProtocolTest):
    def day(self, n):
        return dt.datetime(2026, 10, n, 8, 0)

    def test_flaky_until_five_clean_runs(self):
        self.run_protocol(junit({A1: "failed"}), junit({A1: "passed"}), now=self.day(1))
        for n in range(2, 6):
            path, _ = self.run_protocol(junit({A1: "passed"}), now=self.day(n))
            self.assertEqual(self.row(path.read_text(encoding="utf-8"), "US-0017 AC-1"),
                             f"wackelig (stabil seit {n - 1}/5)")
        path, _ = self.run_protocol(junit({A1: "passed"}), now=self.day(6))
        self.assertEqual(self.row(path.read_text(encoding="utf-8"), "US-0017 AC-1"), "bestätigt")

    def test_other_environment_does_not_count(self):
        self.run_protocol(junit({A1: "failed"}), junit({A1: "passed"}), now=self.day(1))
        path, _ = self.run_protocol(junit({A1: "passed"}, environment="ci"), now=self.day(2))
        self.assertEqual(self.row(path.read_text(encoding="utf-8"), "US-0017 AC-1"), "bestätigt")


@req("REQ-0056")
class GreenOrRed(ProtocolTest):
    def test_error_makes_red(self):
        path, _ = self.run_protocol(junit({A1: "failed", A2: "passed"}))
        self.assertTrue(path.read_text(encoding="utf-8").startswith("Ergebnis: rot"))

    def test_flaky_makes_red(self):
        path, _ = self.run_protocol(junit({A1: "failed", A2: "passed"}), junit({A1: "passed"}))
        self.assertTrue(path.read_text(encoding="utf-8").startswith("Ergebnis: rot"))

    def test_unknown_makes_red(self):
        path, _ = self.run_protocol(junit({A1: "passed", A2: "passed", "US-0017 AC-9: Alt": "passed"}))
        self.assertTrue(path.read_text(encoding="utf-8").startswith("Ergebnis: rot"))

    def test_green_only_if_every_criterion_confirmed(self):
        self.write({"docs/01-goals/stories/US-0017.md": STORY.replace("- AC-3: UNKNOWN — offene Frage: produktiv?\n", "")})
        path, message = protocol.run(self.root, [self.results("l.xml", junit({A1: "passed", A2: "passed"}))], NOW)
        self.assertTrue(path.read_text(encoding="utf-8").startswith("Ergebnis: grün, 2 von 2"))
        self.assertEqual(message, "acc: Lauf 2026-10-10 lokal – grün (2/2)")

    @criterion("US-0017", "AC-3")
    def test_green_although_a_criterion_has_no_test_case(self):
        path, _ = self.run_protocol(junit({A1: "passed", A2: "passed"}))
        self.assertTrue(path.read_text(encoding="utf-8").startswith("Ergebnis: grün, 2 von 2"))


@req("REQ-0054")
class Incomplete(ProtocolTest):
    def first_and_message(self, *xmls, files=None):
        self.write(files)
        path, message = protocol.run(self.root, [self.results(f"l{i}.xml", x) for i, x in enumerate(xmls)], NOW)
        return path.read_text(encoding="utf-8").splitlines()[0], message

    def test_test_case_that_did_not_run(self):
        first, message = self.first_and_message(junit({A1: "passed"}))
        self.assertEqual(first, "Ergebnis: unvollständig, 1 von 2 Akzeptanzkriterien bestätigt")
        self.assertEqual(message, "acc: Lauf 2026-10-10 lokal – unvollständig (1/2)")

    def test_not_run(self):
        no_unclear = {"docs/01-goals/stories/US-0017.md": STORY.replace("- AC-3: UNKNOWN — offene Frage: produktiv?\n", "")}
        first, message = self.first_and_message(junit({A1: "passed"}), files=no_unclear)
        self.assertTrue(first.startswith("Ergebnis: unvollständig, 1 von 2"))
        self.assertIn("unvollständig (1/2)", message)

    def test_missing_coverage(self):
        files = {"docs/01-goals/stories/US-0017.md": STORY.replace("- AC-3: UNKNOWN — offene Frage: produktiv?\n", ""),
                 "acceptance/tests/US-0017.robot": TESTS.replace(A2 + "\n", "")}
        first, _ = self.first_and_message(junit({A1: "passed"}), files=files)
        self.assertTrue(first.startswith("Ergebnis: grün, 1 von 1"))   # US-0017: no test case, not counted

    def test_not_executable(self):
        files = {"docs/01-goals/stories/US-0017.md": STORY.replace("- AC-3: UNKNOWN — offene Frage: produktiv?\n", ""),
                 "acceptance/umgebungen/lokal.py": 'FAEHIGKEITEN = {}\n'}
        first, _ = self.first_and_message(junit({A1: "passed"}), files=files)
        self.assertTrue(first.startswith("Ergebnis: unvollständig"))

    def test_red_wins(self):
        first, _ = self.first_and_message(junit({A1: "failed", A2: "passed"}))
        self.assertTrue(first.startswith("Ergebnis: rot"))


@req("REQ-0020")
class VersionPointsToCode(ProtocolTest):
    def test_commit_hash(self):
        self.run_protocol(junit({A1: "passed"}, version="3584a57"))

    def test_release_version(self):
        self.run_protocol(junit({A1: "passed"}, version="2.8.0"))
        self.run_protocol(junit({A1: "passed"}, version="v3.0.0-rc1"), now=dt.datetime(2026, 10, 11))

    def test_image_name_is_refused(self):
        with self.assertRaises(protocol.ProtocolError) as ctx:
            self.run_protocol(junit({A1: "passed"}, version="quickstart@3584a571541d"))
        self.assertIn("neither a commit hash nor a release version", str(ctx.exception))
        self.assertFalse((self.root / "acceptance/runs").exists())


@req("REQ-0028")
class UnknownCriterionInResults(ProtocolTest):
    def test_listed_and_red(self):
        path, message = self.run_protocol(junit({A1: "passed", A2: "passed", "US-0064 AC-1: Header": "failed"}))
        text = path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("Ergebnis: rot, 2 von 3"))
        self.assertEqual(self.row(text, "US-0064 AC-1"), "unbekanntes Akzeptanzkriterium (failed)")
        self.assertEqual(message, "acc: Lauf 2026-10-10 lokal – rot (2/3)")

    def test_red_even_if_passed(self):
        path, _ = self.run_protocol(junit({A1: "passed", A2: "passed", "US-0017 AC-9: Alt": "passed"}))
        self.assertTrue(path.read_text(encoding="utf-8").startswith("Ergebnis: rot"))


@req("REQ-0055")
class ResultsForDocspine(ProtocolTest):
    def entries(self):
        path = self.root / "acceptance/runs/req-results.json"
        return json.loads(path.read_text(encoding="utf-8"))["results"]

    def by_key(self):
        return {(e["test"].split(": ")[0], e["story"], e["criterion"]): e["result"] for e in self.entries()}

    def test_written_with_every_criterion_that_has_a_test_case(self):
        self.run_protocol(junit({A1: "passed", A2: "failed"}))
        self.assertEqual(self.by_key(), {("lokal", "US-0017", "AC-1"): "passed",
                                         ("lokal", "US-0017", "AC-2"): "failed"})

    @criterion("US-0017", "AC-1")
    def test_criterion_without_test_case_keeps_its_earlier_result(self):
        self.write()
        earlier = {"results": [{"story": "US-0017", "criterion": "AC-2", "result": "passed",
                                "test": "lokal: " + A2, "level": "acceptance"}]}
        (self.root / "acceptance/runs").mkdir(parents=True, exist_ok=True)
        (self.root / "acceptance/runs/req-results.json").write_text(json.dumps(earlier), encoding="utf-8")
        (self.root / "acceptance/tests/US-0017.robot").write_text(TESTS.replace(A2 + "\n", ""), encoding="utf-8")
        protocol.run(self.root, [self.results("l.xml", junit({A1: "passed"}))], NOW)
        self.assertEqual(self.by_key(), {("lokal", "US-0017", "AC-1"): "passed",
                                         ("lokal", "US-0017", "AC-2"): "passed"})

    def test_test_names_criterion_and_environment(self):
        self.run_protocol(junit({A1: "passed", A2: "passed"}))
        self.assertIn("lokal: " + A1, [e["test"] for e in self.entries()])

    def test_flaky_is_failed(self):
        self.run_protocol(junit({A1: "failed", A2: "passed"}), junit({A1: "passed"}))
        self.assertEqual(self.by_key()[("lokal", "US-0017", "AC-1")], "failed")

    def test_not_run_is_skipped(self):
        self.run_protocol(junit({A1: "passed"}))
        self.assertEqual(self.by_key()[("lokal", "US-0017", "AC-2")], "skipped")

    def test_latest_run_replaces_earlier_of_same_environment(self):
        self.run_protocol(junit({A1: "failed", A2: "passed"}), now=dt.datetime(2026, 10, 9, 8, 0))
        self.run_protocol(junit({A1: "passed", A2: "passed"}), now=NOW)
        self.assertEqual(self.by_key()[("lokal", "US-0017", "AC-1")], "passed")
        self.assertEqual(len(self.entries()), 2)

    @req("REQ-0048")
    def test_every_result_has_level_acceptance(self):
        self.run_protocol(junit({A1: "failed", A2: "passed"}, environment="ci"))
        self.run_protocol(junit({A1: "passed", A2: "passed"}, environment="lokal"))
        self.assertEqual({e.get("level") for e in self.entries()}, {"acceptance"})

    def test_other_environment_stays(self):
        self.run_protocol(junit({A1: "failed", A2: "passed"}, environment="ci"))
        self.run_protocol(junit({A1: "passed", A2: "passed"}, environment="lokal"))
        keys = self.by_key()
        self.assertEqual(keys[("ci", "US-0017", "AC-1")], "failed")
        self.assertEqual(keys[("lokal", "US-0017", "AC-1")], "passed")

    def test_unknown_criterion_not_written(self):
        self.run_protocol(junit({A1: "passed", "US-0017 AC-9: Alt": "failed"}))
        self.assertNotIn(("lokal", "US-0017", "AC-9"), self.by_key())

    def test_criterion_gone_meanwhile_is_dropped(self):
        self.run_protocol(junit({A1: "passed", A2: "passed"}, environment="ci"))
        self.write({"docs/01-goals/stories/US-0017.md": STORY.replace("- AC-2:", "- AC-4:"),
                    "acceptance/tests/US-0017.robot": TESTS.replace("AC-2", "AC-4")})
        protocol.run(self.root, [self.results("l.xml", junit({A1: "passed"}))], NOW)
        self.assertNotIn(("ci", "US-0017", "AC-2"), self.by_key())
        self.assertIn(("ci", "US-0017", "AC-1"), self.by_key())


@criterion("US-0019", "AC-2")
class ForeignSystem(ProtocolTest):
    def test_named_in_the_protocol(self):
        path, _ = self.run_protocol(junit({A1: "passed", A2: "passed"}, foreign="Claude Code 2.1.287, Modell haiku"))
        self.assertIn("- Fremdsystem: Claude Code 2.1.287, Modell haiku", path.read_text(encoding="utf-8"))

    def test_missing_with_criteria_of_kind_test(self):
        self.write()
        with self.assertRaises(protocol.ProtocolError) as caught:
            protocol.run(self.root, [self.results("l.xml", junit({A1: "passed"}, foreign=None))], NOW)
        self.assertIn("criteria of kind test (US-0017 AC-1", str(caught.exception))
        self.assertIn("name no Fremdsystem", str(caught.exception))
        self.assertFalse((self.root / "acceptance/runs").exists())

    def test_not_needed_without_criteria_of_kind_test(self):
        self.write({"docs/01-goals/stories/US-0017.md": STORY.replace("accepted_by_test: [AC-1, AC-2]\n", "")})
        path, _ = protocol.run(self.root, [self.results("l.xml", junit({A1: "passed"}, foreign=None))], NOW)
        self.assertNotIn("Fremdsystem", path.read_text(encoding="utf-8"))

