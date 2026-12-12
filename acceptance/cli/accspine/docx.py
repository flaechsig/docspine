"""Word documents (.docx) with the standard library only (ADR-0008): fill a template, read tables.

Placeholders in the template (`templates/protocol.docx`, ADR-0022) are written `{{name}}` in the
text of the document; layout, columns, fonts and borders stay in the template, the code only puts
values in:

- `{{name}}`, `{{label.name}}`, `{{section.name}}`, `{{row.name}}`: a value. A list as value
  repeats the paragraph once per item. A paragraph whose values (all but `label.*`) are empty is
  left out; a table cell keeps one empty paragraph.
- a paragraph `{{#sections}}` up to a paragraph `{{/sections}}`: the elements in between are
  repeated once per section, with the section as `section`.
- a table row with a `{{row.…}}` placeholder: repeated once per row of the section, as `row`.

A placeholder that a word processor split over several runs is joined again before filling.
"""

from __future__ import annotations

import copy
import io
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Tuple

W_URI = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = "{%s}" % W_URI
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
DOCUMENT = "word/document.xml"
PLACEHOLDER = re.compile(r"\{\{\s*([#/]?[\w.]+)\s*\}\}")
SECTIONS_START, SECTIONS_END = "#sections", "/sections"


class DocxError(Exception):
    pass


def _namespaces(data: bytes) -> List[Tuple[str, str]]:
    return [ns for _, ns in ET.iterparse(io.BytesIO(data), events=("start-ns",))]


def _serialize(root: ET.Element, namespaces: List[Tuple[str, str]]) -> bytes:
    """XML of the document part, with every namespace the original declared: Word refuses a part
    whose `mc:Ignorable` names a prefix that is not declared."""
    for prefix, uri in namespaces:
        if prefix:
            ET.register_namespace(prefix, uri)
    text = ET.tostring(root, encoding="unicode")
    end = text.index(">")
    head = text[:end]
    missing = "".join(f' xmlns:{p}="{u}"' for p, u in namespaces if p and f"xmlns:{p}=" not in head)
    text = head + missing + text[end:]
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + text).encode("utf-8")


def load(path: Path) -> Tuple[Dict[str, bytes], ET.Element]:
    try:
        with zipfile.ZipFile(path) as z:
            parts = {name: z.read(name) for name in z.namelist()}
    except (OSError, zipfile.BadZipFile) as exc:
        raise DocxError(f"{path}: not a Word document ({exc})")
    if DOCUMENT not in parts:
        raise DocxError(f"{path}: not a Word document (no {DOCUMENT})")
    try:
        return parts, ET.fromstring(parts[DOCUMENT])
    except ET.ParseError as exc:
        raise DocxError(f"{path}: {DOCUMENT} cannot be read ({exc})")


# ---- text --------------------------------------------------------------------------------------

def paragraph_text(p: ET.Element) -> str:
    out = []
    for el in p.iter():
        if el.tag == f"{W}t" and el.text:
            out.append(el.text)
        elif el.tag == f"{W}tab":
            out.append("\t")
        elif el.tag in (f"{W}br", f"{W}cr"):
            out.append("\n")
    return "".join(out)


def text(el: ET.Element) -> str:
    """The text of an element, a line per paragraph, without leading and trailing space."""
    if el.tag == f"{W}p":
        return paragraph_text(el).strip()
    lines = [paragraph_text(p) for p in el.iter(f"{W}p")]
    return "\n".join(line.strip() for line in lines).strip()


def body(root: ET.Element) -> ET.Element:
    found = root.find(f"{W}body")
    if found is None:
        raise DocxError("the document has no body")
    return found


def blocks(root: ET.Element) -> Iterator[ET.Element]:
    """Paragraphs and tables of the body in order, also inside content controls (w:sdt)."""
    def walk(parent):
        for el in parent:
            if el.tag in (f"{W}p", f"{W}tbl"):
                yield el
            elif el.tag == f"{W}sdt":
                content = el.find(f"{W}sdtContent")
                if content is not None:
                    yield from walk(content)
    yield from walk(body(root))


def _children(parent: ET.Element, tag: str) -> List[ET.Element]:
    """Direct children with this tag, also those wrapped in content controls (w:sdt)."""
    out = []
    for el in parent:
        if el.tag == tag:
            out.append(el)
        elif el.tag == f"{W}sdt":
            content = el.find(f"{W}sdtContent")
            if content is not None:
                out += _children(content, tag)
    return out


def rows(tbl: ET.Element) -> List[List[ET.Element]]:
    """The cells of each row of a table."""
    return [_children(tr, f"{W}tc") for tr in _children(tbl, f"{W}tr")]


def style(p: ET.Element) -> str:
    el = p.find(f"{W}pPr/{W}pStyle")
    return el.get(f"{W}val", "") if el is not None else ""


def heading_styles(parts: Dict[str, bytes]) -> Dict[str, str]:
    """Style ID -> "title" or "heading" for the paragraph styles of a document, by their names and
    outline levels: word processors give their own IDs ("H2", "berschrift2") to the same styles."""
    out: Dict[str, str] = {}
    try:
        root = ET.fromstring(parts.get("word/styles.xml", b""))
    except ET.ParseError:
        return out
    based: Dict[str, str] = {}
    for st in root.iter(f"{W}style"):
        sid = st.get(f"{W}styleId", "")
        name_el = st.find(f"{W}name")
        name = (name_el.get(f"{W}val", "") if name_el is not None else "").lower()
        base = st.find(f"{W}basedOn")
        if base is not None:
            based[sid] = base.get(f"{W}val", "")
        if name in ("title", "titel"):
            out[sid] = "title"
        elif (name.startswith(("heading", "überschrift")) or re.fullmatch(r"h[1-6]", name)
              or st.find(f"{W}pPr/{W}outlineLvl") is not None) and name not in ("heading", "überschrift"):
            out[sid] = "heading"
    return out


def kind(p: ET.Element, styles: Optional[Dict[str, str]] = None) -> str:
    """"title", "heading" or "" for a paragraph."""
    sid = style(p)
    if styles and sid in styles:
        return styles[sid]
    low = sid.lower()
    if low in ("title", "titel"):
        return "title"
    if p.find(f"{W}pPr/{W}outlineLvl") is not None or low.startswith(("heading", "berschrift", "überschrift")):
        return "heading"
    return ""


# ---- filling -----------------------------------------------------------------------------------

def _join_split_placeholders(p: ET.Element) -> None:
    """A word processor may split `{{row.check}}` over several runs; join it into the first."""
    texts = [t for t in p.iter(f"{W}t")]
    i = 0
    while i < len(texts):
        t = texts[i]
        value = t.text or ""
        if value.rfind("{{") > value.rfind("}}"):
            j = i + 1
            while j < len(texts) and "}}" not in value[value.rfind("{{"):]:
                value += texts[j].text or ""
                texts[j].text = ""
                j += 1
            t.text = value
            i = j
        else:
            i += 1


def _lookup(name: str, context: dict):
    value = context
    for part in name.split("."):
        if not isinstance(value, dict) or part not in value:
            return ""
        value = value[part]
    return value


def _names(p: ET.Element) -> List[str]:
    return PLACEHOLDER.findall("".join(t.text or "" for t in p.iter(f"{W}t")))


def _fill_paragraph(p: ET.Element, context: dict, parent: ET.Element) -> None:
    _join_split_placeholders(p)
    names = _names(p)
    if not names:
        return
    values = {n: _lookup(n, context) for n in names}
    lists = [n for n, v in values.items() if isinstance(v, list)]
    data = [v for n, v in values.items() if not n.startswith("label.")]
    if data and all(v in ("", None, []) for v in data):
        parent.remove(p)
        return
    if lists:
        items = values[lists[0]]
        index = list(parent).index(p)
        parent.remove(p)
        for k, item in enumerate(items):
            clone = copy.deepcopy(p)
            _replace(clone, {**values, lists[0]: item})
            parent.insert(index + k, clone)
        return
    _replace(p, values)


def _replace(p: ET.Element, values: dict) -> None:
    for t in p.iter(f"{W}t"):
        if t.text and "{{" in t.text:
            t.text = PLACEHOLDER.sub(lambda m: str(values.get(m.group(1), "") or ""), t.text)
            t.set(XML_SPACE, "preserve")


def _fill_tree(parent: ET.Element, context: dict) -> None:
    for el in list(parent):
        if el.tag == f"{W}p":
            _fill_paragraph(el, context, parent)
        elif el.tag == f"{W}tr" and any(n.startswith("row.") for p in el.iter(f"{W}p") for n in _names(p)):
            index = list(parent).index(el)
            parent.remove(el)
            for k, row in enumerate(_lookup("section.rows", context) or []):
                clone = copy.deepcopy(el)
                _fill_tree(clone, {**context, "row": row})
                parent.insert(index + k, clone)
        else:
            _fill_tree(el, context)
    if parent.tag == f"{W}tc" and parent.find(f"{W}p") is None:
        ET.SubElement(parent, f"{W}p")   # a cell needs a paragraph


def _sections(container: ET.Element, context: dict) -> None:
    for p in container.iter(f"{W}p"):
        _join_split_placeholders(p)
    items = list(container)
    starts = [i for i, el in enumerate(items) if el.tag == f"{W}p" and _names(el) == [SECTIONS_START]]
    if not starts:
        return
    start = starts[0]
    ends = [i for i, el in enumerate(items) if i > start and el.tag == f"{W}p" and _names(el) == [SECTIONS_END]]
    if not ends:
        raise DocxError("the template opens {{#sections}} but does not close it")
    end = ends[0]
    block = items[start + 1:end]
    for el in items[start:end + 1]:
        container.remove(el)
    index = start
    for section in context.get("sections", []):
        for el in block:
            clone = copy.deepcopy(el)
            holder = ET.Element("holder")
            holder.append(clone)
            _fill_tree(holder, {**context, "section": section})
            for done in list(holder):
                container.insert(index, done)
                index += 1


def fill(template: Path, context: dict) -> bytes:
    """The document from the template with the values of `context` (see the module docstring)."""
    parts, root = load(template)
    namespaces = _namespaces(parts[DOCUMENT])
    container = body(root)
    _sections(container, context)
    _fill_tree(container, context)
    parts[DOCUMENT] = _serialize(root, namespaces)
    core = "docProps/core.xml"
    if core in parts and b"{{" in parts[core]:
        title = re.sub(r"[<&>]", "", str(context.get("title", "")))
        parts[core] = PLACEHOLDER.sub(lambda m: title if m.group(1) == "title" else "",
                                      parts[core].decode("utf-8")).encode("utf-8")
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        names = sorted(parts, key=lambda n: (n != "[Content_Types].xml", n))
        for name in names:
            z.writestr(name, parts[name])
    return out.getvalue()


def placeholders_left(data: bytes) -> Optional[str]:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        m = PLACEHOLDER.search(z.read(DOCUMENT).decode("utf-8"))
    return m.group(0) if m else None
