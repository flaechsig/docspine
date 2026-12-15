"""Rules with name, number and long text (ADR-0035, US-0034)."""

from __future__ import annotations

import contextlib
import io
import re
import unittest
from pathlib import Path

from support import REQUIREMENT, ProjectTest, criterion, level, replace, req

from docspine import rules
from docspine.__main__ import main
from docspine.project import Finding

CLI = Path(__file__).resolve().parent.parent
STANDARD = CLI.parent / "standard/en/STANDARD.md"


def run(*argv: str):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(argv))
    return code, out.getvalue(), err.getvalue()


@req("REQ-0101")
class NameInEveryFinding(ProjectTest):
    def test_finding_names_rule_and_number(self):
        self.assertEqual(str(Finding(9, "docs/x.md", "text")), "docs/x.md: status-behind-result (error 9): text")

    def test_finding_of_a_real_check(self):
        findings = self.findings({"docs/01-goals/requirements/REQ-0001.md":
                                  replace(REQUIREMENT, "obligation: MUST", "obligation: MAYBE")})
        self.assertIn("field-invalid (error 1)", str(findings[0]))

    def test_every_number_the_checker_reports_has_a_rule(self):
        source = (CLI / "docspine/check.py").read_text(encoding="utf-8")
        source += (CLI / "docspine/project.py").read_text(encoding="utf-8")
        used = {int(n) for n in re.findall(r"(?:_f\(project, |Finding\()(\d+),", source)}
        self.assertTrue(used)
        self.assertEqual(sorted(used - set(rules.all_rules())), [])


@req("REQ-0102")
@level("system")  # runs the command line
class Explain(unittest.TestCase):
    def test_by_number(self):
        code, out, _ = run("explain", "9")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("status-behind-result (error 9): "))
        for part in ("Meaning:", "Reason:", "Typical cause:", "Remedy:"):
            self.assertIn(part, out)

    def test_by_name(self):
        code, out, _ = run("explain", "broken-link")
        self.assertEqual(code, 0)
        self.assertIn("broken-link (error 13)", out)

    @criterion("US-0079", "AC-2")
    def test_reserved_status_says_what_a_proof_by_hand_needs(self):
        code, out, _ = run("explain", "reserved-status")
        self.assertEqual(code, 0)
        remedy = " ".join(out.split("Remedy:", 1)[1].split())
        self.assertIn("`evidence` names the proof of the acceptance (such as a protocol)", remedy)
        self.assertIn("`verification` how and by whom it was accepted", remedy)

    def test_unknown_rule(self):
        code, _, err = run("explain", "no-such-rule")
        self.assertEqual(code, 2)
        self.assertIn("status-behind-result", err)


@req("REQ-0103")
@level("system")  # runs the command line
class RulesExplainedFromTheData(unittest.TestCase):
    def test_every_rule_explained_with_its_text_from_the_data(self):
        for rule in rules.all_rules().values():
            code, out, _ = run("explain", str(rule.number))
            self.assertEqual(code, 0, rule.name)
            self.assertTrue(out.startswith(f"{rule.name} (error {rule.number}): {rule.short}"), rule.name)
            self.assertIn(rule.long.split("\n", 1)[0].strip(), out, rule.name)


@req("REQ-0103")
class RulesAsData(unittest.TestCase):
    def test_every_rule_complete(self):
        for rule in rules.all_rules().values():
            self.assertRegex(rule.name, r"^[a-z]+(-[a-z]+)*$")
            self.assertTrue(rule.short and rule.long, rule.name)
            for part in ("Meaning:", "Reason:", "Typical cause:", "Remedy:"):
                self.assertIn(part, rule.long, rule.name)

    def test_names_unique(self):
        names = [r.name for r in rules.all_rules().values()]
        self.assertEqual(len(names), len(set(names)))

    def test_table_in_standard_agrees(self):
        text = STANDARD.read_text(encoding="utf-8")
        rows = re.findall(r"^\| (\d+) \| `([a-z-]+)` \|", text, re.M)
        self.assertEqual({int(n): name for n, name in rows},
                         {r.number: r.name for r in rules.all_rules().values()})
