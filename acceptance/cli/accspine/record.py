"""Verdicts per criterion without a protocol document (US-0013).

    uat-record --input FILE|- [--dry-run]

A tool that shows the person the criteria of a story and collects a verdict per criterion passes
them as JSON:

    {"story": "US-0001", "tester": "…", "environment": "…", "date": "YYYY-MM-DD" (optional),
     "criteria": [{"id": "AC-1", "verdict": "ok", "note": "…" (optional), "criterion_hash": "…"}],
     "story_verdict": {"verdict": "ok", "note": "…" (optional)} (optional)}

`story_verdict` is the verdict of the walkthrough, on the story as a whole (hub ADR-0056, US-0013
AC-8); `criteria` may then be empty or missing. It is transferred like the row of the walkthrough
in `uat-read --write`: "nicht geprüft" changes nothing.

The verdict is one of the words of the protocol (ok, nicht ok, unsicher, nicht geprüft, in any
spelling `uat-read` knows). `criterion_hash` is the fingerprint `query story` gives for the text
the person saw; a criterion whose fingerprint is missing or not that of today's text refuses the
whole call. `uat-record` writes a protocol in Markdown under `acceptance/protocols/` and transfers
the verdicts by the rules of `uat-read --write`, with the same function. It sets no status and does
not commit: it names the files and the commit message, without the trailer `Spoke:`, for the tool
that writes as the person's scribe (METHOD 3.4). The status follows with `decide validate` of the
hub (hub US-0099).
"""

from __future__ import annotations

import datetime as _dt
import re
from pathlib import Path
from typing import Dict, List, Optional

from . import project, uat

_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

TEXTS = {
    "de": {"title": "Abnahme {story} — {name}", "commit": "Stand", "date": "Datum", "tester": "Prüfer",
           "environment": "Umgebung", "verdicts": "Urteile", "columns": ("Kriterium", "Text", "Fingerabdruck",
                                                                            "Ergebnis", "Anmerkung"),
           "words": {uat.OK: "ok", uat.NOT_OK: "nicht ok", uat.UNSURE: "unsicher", uat.NOT_CHECKED: "nicht geprüft"},
           "source": "Aufgenommen mit `uat-record`: je Kriterium das Urteil zu dem Text, den die Person sah.",
           "whole": "die ganze Story (Rundgang)", "whole_message": "; Story {word}",
           "message": "acc: Abnahme {story} {date} übertragen ({ok} ok, {not_ok} nicht ok, {unsure} unsicher{whole})"},
    "en": {"title": "Acceptance {story} — {name}", "commit": "Version", "date": "Date", "tester": "Tester",
           "environment": "Environment", "verdicts": "Verdicts", "columns": ("Criterion", "Text", "Fingerprint",
                                                                              "Result", "Note"),
           "words": {uat.OK: "ok", uat.NOT_OK: "not ok", uat.UNSURE: "unsure", uat.NOT_CHECKED: "not checked"},
           "source": "Recorded with `uat-record`: per criterion the verdict on the text the person saw.",
           "whole": "the whole story (walkthrough)", "whole_message": "; story {word}",
           "message": "acc: acceptance of {story} on {date} transferred ({ok} ok, {not_ok} not ok, {unsure} unsure{whole})"},
}


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _cell(value: str) -> str:
    return " ".join(value.split()).replace("|", "\\|")


def _check(stories: List[dict], data: dict) -> tuple:
    """(story, today's criteria by ID, the verdicts in order); raises UatError on any fault."""
    if not isinstance(data, dict):
        raise uat.UatError("the input is a JSON object")
    ident = _text(data.get("story"))
    story = next((s for s in stories if s.get("id") == ident), None)
    if story is None:
        raise uat.UatError(f"no story {ident or '(none given)'}")
    if story.get("status") not in ("verified", "validated"):
        raise uat.UatError(f"{ident} is {story.get('status')}: only a verified or validated story is accepted")
    for key in ("tester", "environment"):
        if not _text(data.get(key)):
            raise uat.UatError(f"no {key} given")
    date = _text(data.get("date"))
    if date and not _DATE.match(date):
        raise uat.UatError(f"date {date} is not YYYY-MM-DD")
    today = {c["id"]: c for c in story.get("criteria", []) if c.get("id")}
    given = data.get("criteria")
    whole = _story_verdict(data.get("story_verdict"))
    if given is None:
        given = []
    if not isinstance(given, list) or (not given and whole is None):
        raise uat.UatError("no criteria given and no story_verdict")
    seen, unknown, doubled, unclear, changed, verdicts = set(), [], [], [], [], []
    for item in given:
        item = item if isinstance(item, dict) else {}
        ac = _text(item.get("id"))
        if ac not in today:
            unknown.append(ac or "(no id)")
            continue
        if ac in seen:
            doubled.append(ac)
            continue
        seen.add(ac)
        word = uat.verdict(_text(item.get("verdict")))
        if word == uat.UNKNOWN:
            unclear.append(f"{ac}: „{_text(item.get('verdict'))}“")
        current = str(today[ac].get("criterion_hash") or "")
        if _text(item.get("criterion_hash")) != current:
            changed.append({"criterion": ac, "text": today[ac].get("text", ""), "criterion_hash": current,
                            "given": _text(item.get("criterion_hash"))})
        verdicts.append((ac, word, _text(item.get("note"))))
    if unknown:
        raise uat.UatError(f"{ident} has no criterion {', '.join(unknown)}")
    if doubled:
        raise uat.UatError(f"criterion given twice: {', '.join(doubled)}")
    if unclear:
        raise uat.UatError(f"verdict not one of ok, nicht ok, unsicher, nicht geprüft: {'; '.join(unclear)}")
    if changed:
        raise uat.TextChanged(changed)
    return story, today, verdicts, whole


def _story_verdict(given) -> tuple:
    """(word, note) of the verdict on the story as a whole, or None when none is given (US-0013 AC-8)."""
    if given is None:
        return None
    if not isinstance(given, dict):
        raise uat.UatError("story_verdict is an object with verdict and note")
    word = uat.verdict(_text(given.get("verdict")))
    if word == uat.UNKNOWN:
        raise uat.UatError(f"verdict not one of ok, nicht ok, unsicher, nicht geprüft: story_verdict: "
                           f"„{_text(given.get('verdict'))}“")
    return word, _text(given.get("note"))


def _path(root: Path, date: str, ident: str) -> Path:
    base = root / uat.PROTOCOLS / f"{date}-acceptance-{ident}"
    path, n = base.with_suffix(".md"), 1
    while path.exists():
        n += 1
        path = base.parent / f"{base.name}-{n}.md"
    return path


def _protocol(t: dict, story: dict, today: Dict[str, dict], verdicts: List[tuple], header: dict,
              whole: Optional[tuple] = None) -> str:
    lines = [f"# {t['title'].format(story=story['id'], name=story.get('front_matter', {}).get('title', ''))}", "",
             f"| {t['commit']} | {_cell(header['commit']) or '—'} |", "| --- | --- |"]
    for key in ("date", "tester", "environment"):
        lines.append(f"| {t[key]} | {_cell(header[key])} |")
    lines += ["", t["source"], "", f"## {t['verdicts']}", "", "| " + " | ".join(t["columns"]) + " |",
              "| --- | --- | --- | --- | --- |"]
    for ac, word, note in verdicts:
        c = today[ac]
        lines.append(f"| {story['id']} {ac} | {_cell(c.get('text', ''))} | `{c.get('criterion_hash', '')}` "
                     f"| {t['words'][word]} | {_cell(note)} |")
    if whole is not None:
        lines.append(f"| {story['id']} | {t['whole']} | — | {t['words'][whole[0]]} | {_cell(whole[1])} |")
    return "\n".join(lines) + "\n"


def record(root: Path, data: dict, dry_run: bool = False) -> dict:
    """Write the protocol and transfer the verdicts; with `dry_run` only say what would be written.
    Raises UatError (TextChanged for a changed text) and writes nothing when the input is refused."""
    stories = project.query_stories(root)
    story, today, verdicts, whole = _check(stories, data)
    t = TEXTS.get(project.language(root), TEXTS["en"])
    date = _text(data.get("date")) or _dt.date.today().isoformat()
    header = {"commit": _commit(root), "date": date, "tester": _text(data["tester"]),
              "environment": _text(data["environment"])}
    path = _path(root, date, story["id"])
    rel = path.relative_to(root).as_posix()
    read_back = {"protocol": rel, "header": header, "unclear": [],
                 "sections": [{"title": story["id"], "note": "", "rows": [
                     {"label": f"{story['id']} {ac}", "criteria": [f"{story['id']} {ac}"], "result": word,
                      "written": t["words"][word], "note": note} for ac, word, note in verdicts]}]}
    if whole is not None:   # the row of the walkthrough, as uat-read reads it (US-0013 AC-8)
        read_back["sections"][0]["rows"].append(
            {"label": f"{story['id']} — {t['whole']}", "criteria": [], "story": story["id"], "result": whole[0],
             "written": t["words"][whole[0]], "note": whole[1]})
    if not dry_run:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_protocol(t, story, today, verdicts, header, whole), encoding="utf-8")
    transferred = uat.transfer(root, read_back, header["environment"], write=not dry_run)
    count = lambda kind: sum(1 for _, word, _ in verdicts if word == kind)
    message = t["message"].format(story=story["id"], date=date, ok=count(uat.OK), not_ok=count(uat.NOT_OK),
                                  unsure=count(uat.UNSURE),
                                  whole=t["whole_message"].format(word=t["words"][whole[0]]) if whole else "")
    return {"protocol": rel, "transfer": transferred, "files": [rel, uat.RESULTS], "message": message,
            "written": not dry_run}


def _commit(root: Path) -> str:
    return uat._commit(root)
