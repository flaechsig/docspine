"""The guided user acceptance test (ADR-0022, US-0012).

    uat-protocol [--story US-NNNN ...] [--retest] [--all] [--plan] [--input PLAN.json] [header options]
    uat-read <protocol.docx> [--write] [--environment NAME]
    uat-rehash <US-NNNN> <AC-n> [<AC-n> ...] [--write]

`uat-protocol` fills the delivered template (`templates/protocol.docx`, next to the checker) to a
protocol under `acceptance/protocols/`: `<date>-acceptance.docx`, or `<date>-retest-<n>.docx` for a
retest. Its input is a plan (JSON): header values and sections with rows; `--plan` prints the plan
it proposes instead of writing, so that a skill can order and word it and pass it back with
`--input`. A plan row names its criteria (`"criteria": ["US-0001 AC-2"]`), a story for the verdict
on the story as a whole (`"story": "US-0001"`, the walkthrough, US-0019 AC-4) or a `label` for a row
without criterion, and may give `check`, `expected` and `finding`; the criterion texts come from
the stories. Rows per criterion are only for criteria of kind person (hub ADR-0056); a story with
criteria of kind gate or test gets one walkthrough row, whose verdict is transferred as a result
for the story without criterion.

`uat-read` reads a filled protocol back: per row the criteria and the result as one of ok, not ok,
unsure, not checked; the notes per row, per section and in general. With `--write` it transfers
the verdicts to `acceptance/runs/req-results.json` (level acceptance, execution manual, test
`<environment>: <path of the protocol>`): per criterion and environment the latest verdict counts,
unsure replaces an older verdict by none, not checked changes nothing. Each verdict carries
`criterion_hash`, the fingerprint of the criterion's text the checker of the hub gives (hub US-0045):
a verdict whose fingerprint is not that of today's text proves nothing.

`uat-rehash` lists the manual verdicts of criteria whose fingerprint differs from today's text; with
`--write` it writes today's fingerprint to them. That is only for a correction of the wording, after
the person has approved it: a criterion whose content changed gets a new ID instead (STANDARD 3.3).
"""

from __future__ import annotations

import datetime as _dt
import json
import re
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import docx, project

PROTOCOLS = "acceptance/protocols"
RESULTS = "acceptance/runs/req-results.json"
OK, NOT_OK, UNSURE, NOT_CHECKED, UNKNOWN = "ok", "not ok", "unsure", "not checked", "unknown"
_DATE = re.compile(r"(\d{4}-\d{2}-\d{2})")
_RETEST = re.compile(r"-retest-(\d+)\.docx$")
_TOKENS = re.compile(r"US-\d{4}|AC-\d+")
# a row for the story as a whole: its ID and no criterion, "US-0001 — die ganze Story (Rundgang)"
_STORY_ONLY = re.compile(r"^(US-\d{4})(?![\s\S]*AC-\d)")

TEXTS = {
    "de": {
        "label": {"commit": "Stand", "date": "Datum", "tester": "Prüfer", "environment": "Umgebung",
                  "instructions": "Anleitung", "criterion": "Kriterium", "check": "So prüfst du (bisheriger Befund)",
                  "result": "Ergebnis", "note": "Anmerkung", "expected": "Erwartet",
                  "section_note": "Anmerkung zum Abschnitt", "general_notes": "Allgemeine Anmerkungen"},
        "instructions": [
            "Geh die Abschnitte der Reihe nach durch; jeder baut auf dem vorigen auf.",
            "Trag in jeder Zeile unter „Ergebnis“ eines dieser Worte ein: ok, nicht ok, unsicher oder nicht "
            "geprüft. Was dir auffällt, schreib unter „Anmerkung“; was einen Abschnitt betrifft, in das Feld "
            "darunter, und was das Ganze betrifft, unter „Allgemeine Anmerkungen“.",
            "Während der Abnahme wird im Projekt nicht gebaut. Die Anwendung läuft aus einer Kopie in der "
            "Abnahme-Umgebung.",
            "Wirkt etwas langsam oder seltsam, schreib es auf: Bevor es als Fehler der Anwendung gilt, wird "
            "zuerst die Umgebung geprüft.",
        ],
        "title_acceptance": "Abnahme", "title_retest": "Nachtest {n}",
        "finding_never": "bisher nicht geprüft", "finding_ok": "bisher ok", "finding_not_ok": "bisher nicht ok",
        "finding_changed": "bisher ok, Text seither geändert",
        "whole_story": "die ganze Story (Rundgang)",
        "walkthrough": "Geh die Story einmal als Ganzes durch, so wie du sie nutzen würdest.",
        "date": "%d.%m.%Y",
    },
    "en": {
        "label": {"commit": "Version", "date": "Date", "tester": "Tester", "environment": "Environment",
                  "instructions": "Instructions", "criterion": "Criterion", "check": "How to check (finding so far)",
                  "result": "Result", "note": "Note", "expected": "Expected",
                  "section_note": "Note on this section", "general_notes": "General notes"},
        "instructions": [
            "Go through the sections in order; each builds on the one before.",
            "In each row, write one of these words under “Result”: ok, not ok, unsure or not checked. Write "
            "what you notice under “Note”; what concerns a section into the box below it, and what concerns "
            "the whole under “General notes”.",
            "Nothing is built in the project during the acceptance test. The application runs from a copy in "
            "the acceptance environment.",
            "If something seems slow or odd, write it down: before it counts as a defect of the application, "
            "the environment is checked first.",
        ],
        "title_acceptance": "Acceptance test", "title_retest": "Retest {n}",
        "finding_never": "not checked so far", "finding_ok": "ok so far", "finding_not_ok": "not ok so far",
        "finding_changed": "ok so far, text changed since",
        "whole_story": "the whole story (walkthrough)",
        "walkthrough": "Walk through the story once as a whole, as you would use it.",
        "date": "%Y-%m-%d",
    },
}

WORDS = {
    OK: {"ok", "okay", "o k", "in ordnung", "passt", "bestanden", "erfüllt", "passed", "ja", "yes", "✓", "✔"},
    NOT_OK: {"nicht ok", "nicht okay", "nok", "n ok", "not ok", "nicht in ordnung", "nicht erfüllt", "fehler",
             "failed", "nein", "no", "✗", "✘"},
    UNSURE: {"unsicher", "unsure", "unklar", "fraglich", "uncertain", "?"},
    NOT_CHECKED: {"", "nicht geprüft", "nicht getestet", "ungeprüft", "not checked", "not tested", "-", "–", "—",
                  "n/a", "entfällt"},
}


class UatError(Exception):
    pass


class TextChanged(UatError):
    """Verdicts given for another text of a criterion than today's (US-0013 AC-4)."""

    def __init__(self, changed: List[dict]):
        self.changed = changed
        super().__init__("the text of " + ", ".join(c["criterion"] for c in changed) + " is not the text the "
                         "verdict was given for; show today's text and ask again; nothing written")


def texts(root: Path) -> dict:
    return TEXTS.get(project.language(root), TEXTS["en"])


def template_path() -> Path:
    """The template next to the checker: `.spine/acceptance/templates/` in a project, `templates/`
    in the working copy of acceptance."""
    return Path(__file__).resolve().parents[2] / "templates" / "protocol.docx"


def verdict(written: str) -> str:
    """The result word of a row, tolerant of case, dots and spaces: ok, not ok, unsure, not checked,
    or unknown."""
    s = re.sub(r"[.\s_]+", " ", written.strip().lower()).strip(" !:;,")
    for kind, words in WORDS.items():
        if s in words:
            return kind
    return UNKNOWN


# ---- results -----------------------------------------------------------------------------------

def load_results(root: Path) -> List[dict]:
    try:
        data = json.loads((root / RESULTS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    found = data.get("results", []) if isinstance(data, dict) else []
    return [e for e in found if isinstance(e, dict)]


def _key(entry: dict) -> str:
    return f"{entry.get('story')} {entry.get('criterion')}"


def environment_of(entry: dict) -> str:
    test = str(entry.get("test", ""))
    return test.split(": ", 1)[0] if ": " in test else ""


def _date_of(entry: dict) -> str:
    m = _DATE.search(str(entry.get("test", "")).split(": ", 1)[-1])
    return m.group(1) if m else ""


def _manual(entry: dict) -> bool:
    return entry.get("execution") == "manual"


def latest_manual(entries: List[dict], key: str, environment: Optional[str] = None) -> Optional[dict]:
    """The latest manual verdict of a criterion: latest date in the protocol's name, then later in the file."""
    found = [(i, e) for i, e in enumerate(entries) if _manual(e) and _key(e) == key
             and (environment is None or environment_of(e) == environment)]
    if not found:
        return None
    return max(found, key=lambda pair: (_date_of(pair[1]), pair[0]))[1]


def stale(entry: dict, hashes: Dict[str, str]) -> bool:
    """The result was given for another text of its criterion: its criterion_hash is not the
    fingerprint of today's text (hub US-0045). Without either, it counts as before."""
    current = hashes.get(_key(entry), "")
    return bool(entry.get("criterion_hash") and current and entry["criterion_hash"] != current)


def hashes_of(stories: List[dict]) -> Dict[str, str]:
    """Criterion key -> fingerprint of today's text, as the checker of the hub gives it."""
    return {c.key: c.hash for c in project.criteria(None, stories)}


def proven(entries: List[dict], key: str, hashes: Optional[Dict[str, str]] = None) -> bool:
    """Proven in acceptance (ADR-0022 point 6, US-0012 AC-23): a passing result and none failed;
    manual verdicts are only the latest per environment, since older ones are replaced. A result
    given for another text of the criterion proves nothing and makes it not proven (hub US-0045)."""
    mine = [e for e in entries if _key(e) == key]
    if any(stale(e, hashes or {}) for e in mine):
        return False
    return any(e.get("result") == "passed" for e in mine) and not any(e.get("result") == "failed" for e in mine)


def _for_person(criterion: dict) -> bool:
    """The criterion is judged by a person (hub ADR-0056): kind person, or no kind from an older
    checker, which knows none (then every criterion is, as before)."""
    return criterion.get("acceptance_kind") in (None, "", "person")


def needs_walkthrough(story: dict) -> bool:
    """A person judges the story as a whole when it has criteria a person does not judge one by one
    (gate or test, hub ADR-0056); when a person judges every criterion, those verdicts suffice."""
    return any(c.get("id") and not _open(c) and not _for_person(c) for c in story.get("criteria", []))


def story_proven(entries: List[dict], story_id: str) -> bool:
    """A person accepted the story as a whole: the latest verdicts by hand without criterion pass."""
    mine = [e for e in entries if e.get("story") == story_id and not e.get("criterion") and _manual(e)]
    return any(e.get("result") == "passed" for e in mine) and not any(e.get("result") == "failed" for e in mine)


def missing_for(story: dict, entries: List[dict], hashes: Dict[str, str]) -> List[str]:
    """What a person still has to accept of the story (hub ADR-0056, US-0019 AC-4): its criteria of
    kind person without verdict, every criterion with a failing result, and the story as a whole. A story whose every criterion is accepted
    needs no verdict on the whole, as before."""
    keys = [f"{story['id']} {c['id']}" for c in story.get("criteria", []) if c.get("id") and not _open(c)]
    if keys and all(proven(entries, k, hashes) for k in keys):
        return []
    person = [f"{story['id']} {c['id']}" for c in story.get("criteria", [])
              if c.get("id") and not _open(c) and _for_person(c)]
    failed = [k for k in keys if any(_key(e) == k and e.get("result") == "failed" and not stale(e, hashes)
                                     for e in entries)]   # a not ok stands, whatever the kind (US-0019 AC-5)
    missing = [k.split(" ", 1)[1] for k in keys if k in failed or (k in person and not proven(entries, k, hashes))]
    if needs_walkthrough(story) and not story_proven(entries, story["id"]):
        missing.append(story["id"])
    return missing


def _open(criterion: dict) -> bool:
    """An open question, or a criterion another story supersedes (hub US-0101): neither is accepted."""
    return (bool(criterion.get("open")) or str(criterion.get("text", "")).startswith("UNKNOWN")
            or bool(criterion.get("superseded_by")))


# ---- plan --------------------------------------------------------------------------------------

def next_retest(root: Path) -> int:
    numbers = [int(m.group(1)) for p in (root / PROTOCOLS).glob("*-retest-*.docx") for m in [_RETEST.search(p.name)] if m]
    return max(numbers, default=0) + 1


def plan(root: Path, stories: List[str], retest: bool = False, everything: bool = False,
         environment: Optional[str] = None) -> dict:
    """The rows a protocol proposes (ADR-0022 points 1, 2 and 6).

    A first acceptance takes every criterion of the stories, except those whose latest manual
    verdict was ok and whose automated acceptance tests are all green (`--all` takes them too).
    A retest takes only the open points: criteria without an ok as latest manual verdict (not ok,
    unsure, newly worded, never checked manually)."""
    data = project.query_stories(root)
    by_id = {s["id"]: s for s in data}
    missing = [s for s in stories if s not in by_id]
    if missing:
        raise UatError(f"no such story: {', '.join(missing)}")
    if stories:
        chosen = [by_id[s] for s in stories]
    else:
        wanted = ("verified", "validated") if retest else ("verified",)
        chosen = [s for s in data if s.get("status") in wanted]
    t = texts(root)
    entries = load_results(root)
    hashes = hashes_of(data)
    sections, left_out = [], []
    for story in chosen:
        rows = []
        for c in story.get("criteria", []):
            if not c.get("id") or _open(c) or not _for_person(c):
                continue   # gate and test need no verdict of a person (hub ADR-0056, US-0019 AC-4)
            key = f"{story['id']} {c['id']}"
            last = latest_manual(entries, key, environment if retest else None)
            if last is not None and stale(last, hashes):
                last = None   # a verdict on another text of the criterion is no verdict on this one (hub US-0045)
            if retest and last is not None and last.get("result") == "passed":
                left_out.append({"criterion": key, "reason": "accepted"})
                continue
            automated = [e for e in entries if _key(e) == key and not _manual(e)]
            if (not retest and not everything and last is not None and last.get("result") == "passed"
                    and automated and all(e.get("result") == "passed" for e in automated)):
                left_out.append({"criterion": key, "reason": "automated"})
                continue
            rows.append({"criteria": [key], "check": "", "expected": c.get("text", ""),
                         "finding": _finding(entries, key, t, hashes)})
        # one walkthrough per story: the verdict on the story as a whole (US-0019 AC-4)
        if needs_walkthrough(story) and not (retest and story_proven(entries, story["id"])):
            rows.append({"story": story["id"], "criteria": [], "check": t["walkthrough"], "expected": story.get("sentence", ""),
                         "finding": t["finding_ok"] if story_proven(entries, story["id"]) else t["finding_never"]})
        if rows:
            sections.append({"title": f"{story['id']} — {story.get('front_matter', {}).get('title', story.get('title', ''))}",
                             "intro": "", "rows": rows})
    in_progress = [s["id"] for s in data if s.get("status") == "validated" and missing_for(s, entries, hashes)]
    return {"kind": "retest" if retest else "acceptance", "title": "", "commit": "", "date": "", "tester": "",
            "environment": environment or "", "preparation": [], "sections": sections, "left_out": left_out,
            "in_progress": in_progress}


def _finding(entries: List[dict], key: str, t: dict, hashes: Optional[Dict[str, str]] = None) -> str:
    last = latest_manual(entries, key)
    if last is None:
        return t["finding_never"]
    if stale(last, hashes or {}):
        return t["finding_changed"]
    return t["finding_ok"] if last.get("result") == "passed" else t["finding_not_ok"]


# ---- protocol ----------------------------------------------------------------------------------

def _commit(root: Path) -> str:
    try:
        run = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True)
    except OSError:
        return ""
    return run.stdout.strip() if run.returncode == 0 else ""


def _label(keys: List[str]) -> str:
    """`US-0002 AC-1, AC-2` for criteria of one story, `US-0001 AC-1, US-0002 AC-3` across stories."""
    parts, current = [], None
    for key in keys:
        story, crit = key.split(" ", 1)
        parts.append(crit if story == current else key)
        current = story
    return ", ".join(parts)


def parse_criteria(cell: str) -> List[str]:
    """The criteria a row names: `US-0021 AC-3, AC-4` gives both."""
    out, story = [], None
    for token in _TOKENS.findall(cell):
        if token.startswith("US-"):
            story = token
        elif story:
            out.append(f"{story} {token}")
    return list(dict.fromkeys(out))


def _as_list(value) -> List[str]:
    if value in (None, ""):
        return []
    return [str(v) for v in value] if isinstance(value, list) else [str(value)]


def write_protocol(root: Path, data: dict, template: Optional[Path] = None,
                   today: Optional[_dt.date] = None) -> Path:
    t = texts(root)
    kind = data.get("kind") or "acceptance"
    if kind not in ("acceptance", "retest"):
        raise UatError(f"kind must be acceptance or retest, not {kind}")
    try:
        date = _dt.date.fromisoformat(data["date"]) if data.get("date") else (today or _dt.date.today())
    except ValueError:
        raise UatError(f"date must be YYYY-MM-DD, not {data.get('date')}")
    number = next_retest(root) if kind == "retest" else 0
    name = f"{date.isoformat()}-retest-{number}.docx" if kind == "retest" else f"{date.isoformat()}-acceptance.docx"
    path = root / PROTOCOLS / name
    if path.exists():
        raise UatError(f"{PROTOCOLS}/{name} exists already; a filled protocol is the evidence and is never overwritten")
    commit = data.get("commit") or _commit(root)
    if not commit:
        raise UatError("no version for the head: the project is no Git repository; give --commit")
    found = project.criteria(root)
    texts_by_key = {c.key: c.text for c in found}
    hashes = {c.key: c.hash for c in found}
    sections = []
    for section in data.get("sections", []):
        rows = []
        for row in section.get("rows", []):
            keys = [k for c in _as_list(row.get("criteria") or row.get("criterion")) for k in parse_criteria(c)]
            unknown = [k for k in keys if k not in texts_by_key]
            if unknown:
                raise UatError(f"no such acceptance criterion: {', '.join(unknown)}")
            whole = row.get("story")
            if whole and whole not in {c.story for c in found}:
                raise UatError(f"no such story: {whole}")
            label = row.get("label") or _label(keys) or (f"{whole} — {t['whole_story']}" if whole else "")
            if not label:
                raise UatError("a row needs criteria, a story or a label")
            criterion_texts = [texts_by_key[k] for k in keys]
            rows.append({"label": label, "text": _as_list(row.get("text")) or criterion_texts,
                         "check": _as_list(row.get("check")),
                         "expected": row.get("expected") or " / ".join(criterion_texts),
                         "finding": row["finding"] if "finding" in row else (
                             _finding(load_results(root), keys[0], t, hashes) if len(keys) == 1 else "")})
            if whole and not keys and not rows[-1]["text"]:
                rows[-1]["text"] = [t["whole_story"]]
        if rows:
            sections.append({"title": section.get("title", ""), "intro": _as_list(section.get("intro")), "rows": rows})
    if not sections:
        raise UatError("nothing to check: the protocol would have no row")
    title = data.get("title") or (t["title_retest"].format(n=number) if kind == "retest" else t["title_acceptance"])
    context = {"title": title, "commit": commit, "date": date.strftime(t["date"]), "tester": data.get("tester", ""),
               "environment": data.get("environment", ""), "label": t["label"], "instructions": t["instructions"],
               "preparation": _as_list(data.get("preparation")), "sections": sections}
    try:
        content = docx.fill(template or template_path(), context)
    except docx.DocxError as exc:
        raise UatError(str(exc))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


# ---- reading back ------------------------------------------------------------------------------

def _labels(key: str) -> set:
    return {TEXTS[lang]["label"][key].lower() for lang in TEXTS}


def read(root: Path, path: Path) -> dict:
    """What a filled protocol says: header, rows with criteria and result, notes (US-0012 AC-16)."""
    parts, xml = docx.load(path)
    styles = docx.heading_styles(parts)
    header_keys = {label: key for key in ("commit", "date", "tester", "environment") for label in _labels(key)}
    general_labels = _labels("general_notes")
    header: Dict[str, str] = {"title": ""}
    sections: List[dict] = []
    heading = ""
    for block in docx.blocks(xml):
        if block.tag == f"{docx.W}p":
            kind = docx.kind(block, styles)
            if kind == "title" and not header["title"]:
                header["title"] = docx.text(block)
            elif kind and docx.text(block):
                heading = docx.text(block)
            continue
        table = [r for r in docx.rows(block) if r]
        if not table:
            continue
        width = max(len(r) for r in table)
        if width == 2:
            for cells in table:
                key = header_keys.get(docx.text(cells[0]).lower().rstrip(":").strip())
                if key and len(cells) > 1:
                    header[key] = docx.text(cells[1])
        elif width >= 4:
            sections.append({"title": heading, "rows": _rows(table), "note": ""})
        elif width == 1:
            label = docx.text(table[0][0]).lower().rstrip(":").strip()
            content = "\n".join(docx.text(r[0]) for r in table[1:]).strip()
            if label in general_labels:
                header.setdefault("general_notes", "")
                header["general_notes"] = "\n".join(x for x in (header["general_notes"], content) if x)
            elif sections:
                sections[-1]["note"] = "\n".join(x for x in (sections[-1]["note"], content) if x)
    general = header.pop("general_notes", "")
    for key in ("commit", "date", "tester", "environment"):
        header.setdefault(key, "")
    return {"protocol": _relative(root, path), "header": header, "sections": sections, "general_notes": general,
            "unclear": [{"row": r["label"], "written": r["written"]}
                        for s in sections for r in s["rows"] if r["result"] == UNKNOWN]}


def _rows(table: List[list]) -> List[dict]:
    first = [docx.text(c).lower() for c in table[0]]
    columns = {key: next((i for i, c in enumerate(first) if c in _labels(key)), None)
               for key in ("criterion", "result", "note")}
    has_header = any(v is not None for v in columns.values())
    crit = columns["criterion"] if columns["criterion"] is not None else 0
    res = columns["result"] if columns["result"] is not None else 2
    note = columns["note"] if columns["note"] is not None else 3
    out = []
    for cells in table[1 if has_header else 0:]:
        if len(cells) <= max(crit, res):
            continue
        first_cell = docx.text(cells[crit])
        label = first_cell.split("\n", 1)[0].strip()
        written = docx.text(cells[res])
        story = _STORY_ONLY.match(label)
        out.append({"label": label, "criteria": parse_criteria(label), "story": story.group(1) if story else None,
                    "result": verdict(written),
                    "written": written, "note": docx.text(cells[note]) if note < len(cells) else ""})
    return out


def _relative(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return ""


# ---- transfer ----------------------------------------------------------------------------------

_RANK = {NOT_OK: 3, UNSURE: 2, OK: 1}


def transfer(root: Path, read_back: dict, environment: str, write: bool = True) -> dict:
    """Write the verdicts of a read protocol to acceptance/runs/req-results.json (ADR-0022 point 3);
    with `write` false only say what would be written (US-0013)."""
    rel = read_back["protocol"]
    if not rel:
        raise UatError("the protocol does not lie in the project; the filled document is the evidence and "
                       "belongs under acceptance/protocols/")
    if read_back["unclear"]:
        rows = "; ".join(f"{u['row']}: „{u['written']}“" for u in read_back["unclear"])
        raise UatError(f"result not one of ok, nicht ok, unsicher, nicht geprüft: {rows}; nothing written")
    if not environment:
        raise UatError("the protocol names no environment; give --environment")
    stories = project.query_stories(root)
    hashes = hashes_of(stories)
    known = set(hashes)
    verdicts: Dict[str, str] = {}
    whole: Dict[str, str] = {}   # story -> the verdict on the story as a whole (US-0019 AC-4)
    story_ids = {s["id"] for s in stories}
    unknown, without = [], []
    for section in read_back["sections"]:
        for row in section["rows"]:
            if not row["criteria"] and row.get("story") in story_ids:
                if row["result"] != NOT_CHECKED and _RANK[row["result"]] > _RANK.get(whole.get(row["story"], ""), 0):
                    whole[row["story"]] = row["result"]
                continue
            if not row["criteria"]:
                without.append(row["label"])
                continue
            if row["result"] == NOT_CHECKED:
                continue
            for key in row["criteria"]:
                if key not in known:
                    unknown.append(key)
                    continue
                # one criterion in several rows: the worst verdict counts
                if _RANK[row["result"]] > _RANK.get(verdicts.get(key, ""), 0):
                    verdicts[key] = row["result"]
    test = f"{environment}: {rel}"
    m = _DATE.search(Path(rel).name)
    this_date = m.group(1) if m else ""
    old = load_results(root)
    kept, dropped, kept_newer, replaced = [], [], [], []
    for e in old:
        key = _key(e)
        if not e.get("criterion") and e.get("story") in story_ids and e.get("story") not in whole:
            kept.append(e)   # a verdict on the story as a whole stays until the story is judged again (US-0019 AC-4)
            continue
        if key not in known:
            dropped.append(key)   # a newly worded criterion has a new ID; the old verdicts go (ADR-0022 point 5)
            continue
        if (_manual(e) and environment_of(e) == environment and not e.get("criterion")
                and e.get("story") in whole):
            replaced.append(str(e.get("story")))
            continue
        if _manual(e) and environment_of(e) == environment and key in verdicts:
            if this_date and _date_of(e) > this_date:
                kept_newer.append(key)
                kept.append(e)
                continue
            replaced.append(key)
            continue
        kept.append(e)
    new = []
    for key, result in verdicts.items():
        if key in kept_newer or result not in (OK, NOT_OK):
            continue
        story, crit = key.split(" ", 1)
        entry = {"story": story, "criterion": crit, "result": "passed" if result == OK else "failed",
                 "test": test, "level": "acceptance", "execution": "manual"}
        if hashes.get(key):   # the text the verdict was given for (hub US-0045)
            entry["criterion_hash"] = hashes[key]
        new.append(entry)
    for story_id, result in whole.items():
        if result in (OK, NOT_OK):
            new.append({"story": story_id, "result": "passed" if result == OK else "failed", "test": test,
                        "level": "acceptance", "execution": "manual"})
    entries = sorted(kept + new, key=lambda e: (environment_of(e), str(e.get("story")), str(e.get("criterion")),
                                                str(e.get("test"))))
    if write:
        (root / RESULTS).parent.mkdir(parents=True, exist_ok=True)
        (root / RESULTS).write_text(json.dumps({"results": entries}, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")

    touched = list(dict.fromkeys([*(k.split(" ", 1)[0] for k in verdicts), *whole]))
    ready, not_ready = [], {}
    for story in stories:
        if story["id"] not in touched:
            continue
        missing = missing_for(story, entries, hashes)
        if missing:
            not_ready[story["id"]] = missing
        elif story.get("status") == "verified":
            ready.append(story["id"])
    return {"environment": environment, "test": test,
            "passed": [k for k, v in verdicts.items() if v == OK and k not in kept_newer],
            "failed": [k for k, v in verdicts.items() if v == NOT_OK and k not in kept_newer],
            "unsure": [k for k, v in verdicts.items() if v == UNSURE],
            "replaced": sorted(set(replaced)), "kept_newer": sorted(set(kept_newer)), "dropped": sorted(set(dropped)),
            "unknown_criteria": sorted(set(unknown)), "without_criterion": without,
            "stories": {s: ("passed" if r == OK else "failed" if r == NOT_OK else r) for s, r in whole.items()},
            "ready": ready, "not_ready": not_ready}


# ---- renewing the fingerprint -------------------------------------------------------------------

def rehash(root: Path, keys: List[str], write: bool = False) -> dict:
    """The manual verdicts of the criteria `keys` whose fingerprint is not that of today's text;
    with `write`, today's fingerprint is written to them (hub US-0045 AC-3). Only for a correction
    of the wording, after the person approved it; a change of content gets a new ID instead."""
    stories = project.query_stories(root)
    found = {c.key: c for c in project.criteria(root, stories)}
    unknown = [k for k in keys if k not in found]
    if unknown:
        raise UatError(f"no such acceptance criterion: {', '.join(unknown)}")
    missing = [k for k in keys if not found[k].hash]
    if missing:
        raise UatError("the checker of spine gives no fingerprint of the criteria; acceptance needs spine 0.28 or newer")
    hashes = {k: found[k].hash for k in keys}
    entries = load_results(root)
    stale_ones = [e for e in entries if _key(e) in hashes and _manual(e) and stale(e, hashes)]
    report = {"stale": [{"criterion": _key(e), "test": e.get("test", ""), "result": e.get("result"),
                         "criterion_hash": e.get("criterion_hash"), "today": hashes[_key(e)],
                         "text": found[_key(e)].text} for e in stale_ones],
              "unchanged": sorted({k for k in keys if not any(_key(e) == k for e in stale_ones)}),
              "written": False}
    if write and stale_ones:
        for e in stale_ones:
            e["criterion_hash"] = hashes[_key(e)]
        (root / RESULTS).write_text(json.dumps({"results": entries}, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
        report["written"] = True
    return report
