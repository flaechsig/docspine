"""`protocol`: the run protocol from the JUnit XML of a run (ADR-0002, ADR-0009, ADR-0018, ADR-0019).

    protocol <first attempt.xml> [<repetition.xml> ...]

The first file holds the results of the first attempt, the others those of the repetitions in
order (REQ-0012). Version and environment come from the properties "Versionsstand" and
"Umgebung" of the JUnit XML (ADR-0006).
"""

from __future__ import annotations

import datetime as _dt
import json
import re
import xml.etree.ElementTree as ElementTree
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import project

RUNS = "acceptance/runs"
RESULTS = "req-results.json"   # read by docspine (ADR-0019)
STABLE_AFTER = 5  # clean runs until a flaky test counts as stable again (ADR-0009)
_COMMIT = re.compile(r"^[0-9a-f]{7,40}$")
_RELEASE = re.compile(r"^v?\d+(?:\.\d+)+(?:[-+.][0-9A-Za-z.]+)?$")
_ENV_NAME = re.compile(r"[^\w.-]+")

TEXTS = {
    "de": {
        "result": "Ergebnis", "green": "grün", "red": "rot", "incomplete": "unvollständig", "of": "von",
        "confirmed_criteria": "Akzeptanzkriterien bestätigt", "time": "Zeitpunkt",
        "version": "Versionsstand", "environment": "Umgebung", "criterion": "Akzeptanzkriterium",
        "test": "Testfall", "confirmed": "bestätigt", "error": "Fehler", "flaky": "wackelig",
        "repeated": "wiederholt", "missing": "fehlende Abdeckung", "unclear": "Akzeptanzkriterium unklar",
        "not_executable": "nicht ausführbar", "lacks": "fehlt", "not_run": "nicht gelaufen",
        "skipped": "übersprungen", "stable_since": "stabil seit", "runs_title": "Läufe",
        "latest": "Letzter Lauf je Umgebung", "run": "Lauf",
        "unknown": "unbekanntes Akzeptanzkriterium",
        "without_test": "ohne Testfall", "criteria": "Kriterien", "foreign": "Fremdsystem",
    },
    "en": {
        "result": "Result", "green": "green", "red": "red", "incomplete": "incomplete", "of": "of",
        "confirmed_criteria": "acceptance criteria confirmed", "time": "Time",
        "version": "Version", "environment": "Environment", "criterion": "Acceptance criterion",
        "test": "Test case", "confirmed": "confirmed", "error": "error", "flaky": "flaky",
        "repeated": "repeated", "missing": "missing coverage", "unclear": "acceptance criterion unclear",
        "not_executable": "not executable", "lacks": "lacks", "not_run": "not run",
        "skipped": "skipped", "stable_since": "stable for", "runs_title": "Runs",
        "latest": "Latest run per environment", "run": "Run",
        "unknown": "unknown acceptance criterion",
        "without_test": "without test case", "criteria": "criteria", "foreign": "Foreign system",
    },
}


class ProtocolError(Exception):
    pass


@dataclass
class Attempt:
    properties: Dict[str, str] = field(default_factory=dict)
    status: Dict[str, str] = field(default_factory=dict)   # criterion key -> passed, failed, skipped
    names: Dict[str, str] = field(default_factory=dict)    # criterion key -> test case name


def read_junit(path: Path) -> Attempt:
    try:
        root = ElementTree.parse(path).getroot()
    except (OSError, ElementTree.ParseError) as exc:
        raise ProtocolError(f"{path}: cannot be read ({exc})")
    attempt = Attempt()
    for prop in root.iter("property"):
        if prop.get("name") and prop.get("value") is not None:
            attempt.properties.setdefault(prop.get("name"), prop.get("value"))
    for case in root.iter("testcase"):
        m = project.REFERENCE.search(case.get("name", ""))
        if not m:
            continue
        key = f"{m.group(1)} {m.group(2)}"
        if case.find("failure") is not None or case.find("error") is not None:
            status = "failed"
        elif case.find("skipped") is not None:
            status = "skipped"
        else:
            status = "passed"
        # several test cases for one criterion: one failure makes it fail
        previous = attempt.status.get(key)
        if previous is None or (previous != "failed" and status == "failed") or previous == "skipped":
            attempt.status[key] = status
        attempt.names.setdefault(key, case.get("name", ""))
    return attempt


@dataclass
class Row:
    key: str
    kind: str          # confirmed, error, flaky, missing, unclear, not_executable, not_run, unknown
    text: str
    test: str = ""


def valid_version(version: str) -> bool:
    return bool(_COMMIT.match(version) or _RELEASE.match(version))


def build(root: Path, attempts: List[Attempt], now: Optional[_dt.datetime] = None) -> Tuple[Path, str, str, list]:
    """Return (protocol path, protocol text, merge message, rows). Raises ProtocolError (REQ-0007, REQ-0020)."""
    if not attempts:
        raise ProtocolError("no results given")
    first, repetitions = attempts[0], attempts[1:]
    version = first.properties.get("Versionsstand", "").strip()
    environment = first.properties.get("Umgebung", "").strip()
    missing = [n for n, v in (("Versionsstand", version), ("Umgebung", environment)) if not v]
    if missing:
        raise ProtocolError("no run protocol: the results name no " + " and no ".join(missing))
    if not valid_version(version):
        raise ProtocolError(f"no run protocol: version '{version}' is neither a commit hash nor a release version")

    t = TEXTS.get(project.language(root), TEXTS["en"])
    now = now or _dt.datetime.now()
    tests = project.by_key(project.test_cases(root))
    caps = project.capabilities(root, environment)
    history = _history(root, environment, t)

    criteria = project.criteria(root)
    ran = set().union(*(a.status for a in attempts))
    rows: List[Row] = []
    without = 0
    for c in criteria:
        row = _row(c, first, repetitions, tests.get(c.key, []), caps, history.get(c.key, []), t)
        # US-0017: only criteria with a test case count, in the run or in the test code (then it did not
        # run, REQ-0040, or could not, REQ-0006); the others are named in one line
        if c.key in ran or tests.get(c.key):
            rows.append(row)
        else:
            without += 1
    # results for criteria that do not exist must not vanish (REQ-0028)
    known = {c.key for c in criteria}
    for key in sorted(set().union(*(a.status for a in attempts)) - known):
        statuses = [a.status[key] for a in attempts if key in a.status]
        rows.append(Row(key, "unknown", f"{t['unknown']} ({', '.join(statuses)})", first.names.get(key, "")))
    # a run with criteria of kind test names the foreign system and its version (US-0019 AC-2)
    foreign = first.properties.get("Fremdsystem", "").strip()
    of_test = sorted(c.key for c in criteria if c.kind == "test" and c.key in {r.key for r in rows})
    if of_test and not foreign:
        raise ProtocolError(f"no run protocol: the run holds criteria of kind test ({', '.join(of_test[:3])}"
                            f"{', …' if len(of_test) > 3 else ''}), but its results name no Fremdsystem, the foreign "
                            f"system and its version (such as 'Claude Code 2.1.287, Modell haiku')")
    confirmed = sum(1 for r in rows if r.kind == "confirmed")
    if any(r.kind in ("error", "flaky", "unknown") for r in rows):   # REQ-0056, REQ-0028
        result = t["red"]
    elif rows and all(r.kind == "confirmed" for r in rows):           # REQ-0056
        result = t["green"]
    else:                                                             # REQ-0054
        result = t["incomplete"]

    total = len(rows)
    lines = [f"{t['result']}: {result}, {confirmed} {t['of']} {total} {t['confirmed_criteria']}", "",
             f"- {t['time']}: {now:%Y-%m-%d %H:%M}", f"- {t['version']}: {version}",
             f"- {t['environment']}: {environment}",
             *([f"- {t['foreign']}: {foreign}"] if foreign else []),
             *([f"- {t['without_test']}: {without} {t['criteria']}"] if without else []), "",
             f"| {t['criterion']} | {t['result']} | {t['test']} |", "|---|---|---|"]
    lines += [f"| {r.key} | {r.text} | {r.test} |" for r in rows]
    name = f"{now:%Y-%m-%d-%H%M}-{_ENV_NAME.sub('-', environment)}.md"
    message = f"acc: Lauf {now:%Y-%m-%d} {environment} – {result} ({confirmed}/{total})"   # REQ-0008
    return root / RUNS / name, "\n".join(lines) + "\n", message, rows


def _row(c: project.Criterion, first: Attempt, repetitions: List[Attempt], tests: list,
         caps: Optional[set], history: List[str], t: Dict[str, str]) -> Row:
    test = first.names.get(c.key) or (tests[0].name if tests else "")
    if c.unclear:
        return Row(c.key, "unclear", t["unclear"])
    if not tests and c.key not in first.status:
        return Row(c.key, "missing", t["missing"])
    status = first.status.get(c.key)
    if status in (None, "skipped"):
        needed = sorted({n for tc in tests for n in tc.needs})
        lacking = [n for n in needed if caps is not None and n not in caps]
        if lacking:   # REQ-0006
            return Row(c.key, "not_executable", f"{t['not_executable']} ({t['lacks']}: {', '.join(lacking)})", test)
        # nothing lacking, it was left out or broke off (REQ-0040)
        text = f"{t['not_run']} ({t['skipped']})" if status == "skipped" else t["not_run"]
        return Row(c.key, "not_run", text, test)
    if status == "failed":
        tried = [r.status[c.key] for r in repetitions if c.key in r.status]
        if "passed" in tried:   # REQ-0009
            return Row(c.key, "flaky", f"{t['flaky']} ({t['repeated']})", test)
        return Row(c.key, "error", f"{t['error']} ({t['repeated']}: {len(tried)}×)", test)   # REQ-0010
    # passed in the first attempt: still flaky until STABLE_AFTER clean runs (REQ-0011)
    streak = 1
    for kind in history:   # newest first
        if kind == "confirmed":
            streak += 1
            continue
        if kind == "flaky" and streak < STABLE_AFTER:
            return Row(c.key, "flaky", f"{t['flaky']} ({t['stable_since']} {streak}/{STABLE_AFTER})", test)
        break
    return Row(c.key, "confirmed", t["confirmed"], test)


def _history(root: Path, environment: str, t: Dict[str, str]) -> Dict[str, List[str]]:
    """Per criterion the kinds of earlier runs in the same environment, newest first."""
    out: Dict[str, List[str]] = {}
    env_line = re.compile(r"^- (?:Umgebung|Environment): (.+)$", re.M)
    flaky_words = {TEXTS["de"]["flaky"], TEXTS["en"]["flaky"]}
    clean_words = {TEXTS["de"]["confirmed"], TEXTS["en"]["confirmed"]}
    for path in sorted((root / RUNS).glob("*.md"), reverse=True):
        if path.name == "README.md":
            continue
        text = path.read_text(encoding="utf-8")
        m = env_line.search(text)
        if not m or m.group(1).strip() != environment:
            continue
        for row in re.finditer(r"^\| (US-\d{4} AC-\d+) \| ([^|]*) \|", text, re.M):
            result = row.group(2).strip()
            repeated = any(TEXTS[l]["repeated"] in result for l in TEXTS)
            if result in clean_words:
                kind = "confirmed"
            elif result.split(" ")[0] in flaky_words:
                # "flaky (repeated)" is a flaky run; "flaky (stable for n/5)" passed without repetition
                kind = "flaky" if repeated else "confirmed"
            else:
                kind = "other"
            out.setdefault(row.group(1), []).append(kind)
    return out


def overview(root: Path) -> str:
    """acceptance/runs/README.md: the latest run per environment (REQ-0005)."""
    t = TEXTS.get(project.language(root), TEXTS["en"])
    env_line = re.compile(r"^- (?:Umgebung|Environment): (.+)$", re.M)
    latest: Dict[str, Tuple[str, str]] = {}
    for path in sorted((root / RUNS).glob("*.md")):
        if path.name == "README.md":
            continue
        text = path.read_text(encoding="utf-8")
        m = env_line.search(text)
        if m:
            latest[m.group(1).strip()] = (path.name, text.splitlines()[0])
    lines = ["<!-- generated by spine acceptance · do not edit -->", "", f"# {t['runs_title']}", "",
             f"## {t['latest']}", "", f"| {t['environment']} | {t['run']} | {t['result']} |", "|---|---|---|"]
    lines += [f"| {env} | [{name}]({name}) | {first} |" for env, (name, first) in sorted(latest.items())]
    return "\n".join(lines) + "\n"


_DOCSPINE_RESULT = {"confirmed": "passed", "error": "failed", "flaky": "failed"}


def results(root: Path, environment: str, rows: List[Row]) -> str:
    """acceptance/runs/req-results.json: the latest result per criterion and environment (REQ-0055).

    Only criteria with a test case in the run get a new entry; the earlier one of the others stays.

    Entries of other environments stay, and so do manual verdicts of every environment (ADR-0022,
    US-0012 AC-17); those whose criterion no longer exists are dropped, so that docspine does not
    report a test for a criterion that was renamed meanwhile."""
    path = root / RUNS / RESULTS
    known = {c.key for c in project.criteria(root)}
    try:
        old = json.loads(path.read_text(encoding="utf-8")).get("results", [])
    except (OSError, ValueError, AttributeError):
        old = []
    prefix = f"{environment}: "
    fresh = {r.key for r in rows}
    kept = [{**e, "level": "acceptance"} for e in old
            if isinstance(e, dict)
            and (e.get("execution") == "manual" or not str(e.get("test", "")).startswith(prefix)
                 or f"{e.get('story')} {e.get('criterion')}" not in fresh)
            and f"{e.get('story')} {e.get('criterion')}" in known]
    new = []
    for r in rows:
        if r.key not in known:   # unknown criteria are in the protocol, red (REQ-0028)
            continue
        story, criterion = r.key.split(" ")
        # level acceptance: counts for validated, never in the gate (hub ADR-0041, REQ-0048)
        new.append({"story": story, "criterion": criterion,
                    "result": _DOCSPINE_RESULT.get(r.kind, "skipped"),
                    "test": prefix + (r.test or r.key), "level": "acceptance"})
    entries = sorted(kept + new, key=lambda e: (e["test"].split(": ")[0], e["story"], e["criterion"]))
    return json.dumps({"results": entries}, ensure_ascii=False, indent=2) + "\n"


def run(root: Path, files: List[Path], now: Optional[_dt.datetime] = None) -> Tuple[Path, str]:
    """Write the protocol, the overview and the results for docspine; return (protocol path, merge message)."""
    attempts = [read_junit(f) for f in files]
    path, text, message, rows = build(root, attempts, now)
    environment = attempts[0].properties["Umgebung"].strip()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    (path.parent / "README.md").write_text(overview(root), encoding="utf-8")
    (path.parent / RESULTS).write_text(results(root, environment, rows), encoding="utf-8")
    return path, message
