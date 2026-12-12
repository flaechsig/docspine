"""accspine reads the acceptance criteria through the docspine checker (ADR-0020)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from unittest import mock

from support import STORY, ProjectTest, req

from accspine import __main__ as cli
from accspine import project

FENCED = """\
---
id: US-0018
title: Beispiel
epic: E-X
requirements: []
status: open
---

## Akzeptanzkriterien

- AC-1: Die Liste zeigt den Eintrag (REQ-0013).

```
- AC-9: steht nur im Beispiel
```
"""


@req("REQ-0044")
class CriteriaThroughChecker(ProjectTest):
    def docspine(self) -> list:
        run = subprocess.run([sys.executable, "-m", "docspine", "--root", str(self.root), "query", "story"],
                             env={**os.environ, "PYTHONPATH": os.environ[project.DOCSPINE_CLI]},
                             capture_output=True, text=True, check=True)
        return [(s["id"], c["id"], c["text"]) for s in json.loads(run.stdout) for c in s["criteria"]]

    def test_same_criteria_as_docspine(self):
        self.write({"docs/01-goals/stories/US-0018.md": FENCED})
        found = [(c.story, c.id, c.text) for c in project.criteria(self.root)]
        self.assertEqual(found, self.docspine())
        self.assertIn(("US-0018", "AC-1", "Die Liste zeigt den Eintrag (REQ-0013)."), found)
        self.assertNotIn("AC-9", [ac for _, ac, _ in found])

    def test_checker_of_the_project(self):
        self.write()
        pyz = self.root / ".spine/spine.pyz"
        pyz.write_text('import json, sys\nprint(json.dumps([{"id": "US-0001", "criteria": '
                       '[{"id": "AC-1", "text": "aus dem Projekt"}]}]))\n', encoding="utf-8")
        with mock.patch.dict(os.environ):
            os.environ.pop(project.DOCSPINE_CLI)
            self.assertEqual([(c.story, c.id, c.text) for c in project.criteria(self.root)],
                             [("US-0001", "AC-1", "aus dem Projekt")])

    def test_without_checker_a_message_instead_of_a_guess(self):
        self.write()
        with mock.patch.dict(os.environ):
            os.environ.pop(project.DOCSPINE_CLI)
            with self.assertRaises(project.DocspineMissing) as caught:
                project.criteria(self.root)
            self.assertIn("spine 0.24", str(caught.exception))
            with mock.patch("sys.stderr") as err:
                self.assertEqual(cli.main(["--root", str(self.root), "coverage"]), 2)
            self.assertIn("spine", "".join(c.args[0] for c in err.write.call_args_list))

    def test_no_parser_of_its_own(self):
        source = Path(project.__file__).read_text(encoding="utf-8")
        self.assertNotIn("Akzeptanzkriterien", source)
        self.assertNotIn("Acceptance criteria", source)
