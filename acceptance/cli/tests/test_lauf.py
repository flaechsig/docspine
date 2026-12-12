"""The run script `acceptance/lauf.sh` from the integration robot-browser (REQ-0012).

The script is taken from integrations/robot-browser.md as projects copy it. A stand-in for
robot records its arguments and writes the files robot writes: an output XML and a JUnit XML,
red or green as the test asks.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

from support import level, req

INTEGRATION = Path(__file__).resolve().parents[2] / "integrations" / "robot-browser.md"
LAUF = re.search(r"```sh\n(.*?)```", INTEGRATION.read_text(encoding="utf-8"), re.S).group(1)

# stand-in for robot: FAKE_MODE green | red | flaky (red first, green on repetition)
FAKE_ROBOT = textwrap.dedent('''\
    #!/usr/bin/env python3
    import json, os, sys
    args = sys.argv[1:]
    with open(os.environ["FAKE_LOG"], "a", encoding="utf-8") as log:
        log.write(json.dumps(args) + "\\n")
    def value(name):
        return args[args.index(name) + 1] if name in args else None
    mode = os.environ.get("FAKE_MODE", "green")
    red = mode == "red" or (mode == "flaky" and value("--rerunfailed") is None)
    out = value("--outputdir")
    case = '<testcase classname="Tests.US-0001" name="US-0001 AC-1: Etwas">%s</testcase>' % (
        "<failure message='x'/>" if red else "")
    open(os.path.join(out, value("--xunit")), "w").write(
        '<?xml version="1.0"?><testsuite name="Tests">%s</testsuite>' % case)
    open(os.path.join(out, value("--output")), "w").write("<robot/>")
    sys.exit(1 if red else 0)
    ''')


@level("system")  # runs the script of a run
class LaufScript(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        acc = self.root / "acceptance"
        (acc / "umgebungen").mkdir(parents=True)
        (acc / "tests").mkdir()
        (acc / "umgebungen" / "lokal.py").write_text('UMGEBUNG = "lokal"\nFAEHIGKEITEN = {}\n', encoding="utf-8")
        (acc / "tests" / "US-0001.robot").write_text("*** Test Cases ***\nUS-0001 AC-1: Etwas\n    No Operation\n",
                                                     encoding="utf-8")
        self.lauf = acc / "lauf.sh"
        self.lauf.write_text(LAUF, encoding="utf-8")
        self.lauf.chmod(0o755)
        self.robot = self.root / "fake-robot"
        self.robot.write_text(FAKE_ROBOT, encoding="utf-8")
        self.robot.chmod(0o755)
        self.log = self.root / "args.log"
        self.out = self.root / "out"

    def tearDown(self):
        self._tmp.cleanup()

    def run_lauf(self, mode: str, *options: str, robot_env: bool = True) -> list:
        env = dict(os.environ, FAKE_MODE=mode, FAKE_LOG=str(self.log))
        if robot_env:
            env["ROBOT"] = str(self.robot)
        subprocess.run([str(self.lauf), "lokal", "2.7.1", str(self.out), *options],
                       cwd=self.root, env=env, check=True, capture_output=True, text=True)
        return [json.loads(l) for l in self.log.read_text(encoding="utf-8").splitlines()]

    def junit(self) -> list:
        return sorted(p.name for p in self.out.glob("junit*.xml"))

    @req("REQ-0012")
    def test_red_is_repeated_twice(self):
        calls = self.run_lauf("red")
        self.assertEqual(len(calls), 3)
        self.assertEqual(self.junit(), ["junit0.xml", "junit1.xml", "junit2.xml"])
        self.assertIn("--rerunfailed", calls[1])

    @req("REQ-0012")
    def test_flaky_is_repeated_once(self):
        self.assertEqual(len(self.run_lauf("flaky")), 2)
        self.assertEqual(self.junit(), ["junit0.xml", "junit1.xml"])

    @req("REQ-0012")
    def test_green_is_not_repeated(self):
        self.assertEqual(len(self.run_lauf("green")), 1)
        self.assertFalse((self.out / "robot1.txt").exists())

    def test_options_with_spaces_stay_whole(self):
        calls = self.run_lauf("red", "--test", "US-0017 AC-1*")
        for call in calls:
            i = call.index("--test")
            self.assertEqual(call[i + 1], "US-0017 AC-1*")

    def test_version_and_environment_as_metadata(self):
        call = self.run_lauf("green")[0]
        self.assertIn("Versionsstand:2.7.1", call)
        self.assertIn("Umgebung:lokal", call)

    def test_robot_from_project_venv(self):
        venv = self.root / ".venv-acceptance" / "bin"
        venv.mkdir(parents=True)
        (venv / "robot").write_text(FAKE_ROBOT, encoding="utf-8")
        (venv / "robot").chmod(0o755)
        self.assertEqual(len(self.run_lauf("green", robot_env=False)), 1)
