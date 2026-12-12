"""Spoke manifests: what a spoke adds to the model (ADR-0034, REQ-0094, REQ-0096).

A spoke brings `.spine/spokes/<name>.yaml` with its installation:

    name: security
    model: ">=1.0, <2.0"          # model versions it works with
    prefixes: {risk: [SEC]}        # ID prefixes it creates, per kind
    fields: {risk: [publish]}      # fields it adds, per kind
    values: {risk.severity: [info]}  # values it adds to a field of a kind
    writes:                        # what its commits (trailer "Spoke: <name>") may change (ADR-0036)
      create: {risk: [SEC]}        # create artifacts of a kind with these prefixes
      fields: {risk: [severity, status, source]}   # change these front-matter fields
      status: {risk: [open, superseded]}           # set these statuses
      text: {story: [criteria], adr: [body]}       # change the text of the specification
                                                   # (implementation US-0042); no spoke has it so far
    show:                          # fields shown next to the status of a story (US-0056)
      story:
        discovery:                 # the field; under it the labels of its values per language
          de: {drilled: gebohrt}   # a value without label is shown as it stands
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ._vendor import yaml

FOLDER = Path(".spine") / "spokes"


@dataclass
class Spoke:
    name: str
    path: Path
    model: str = ""
    prefixes: Dict[str, List[str]] = field(default_factory=dict)
    fields: Dict[str, List[str]] = field(default_factory=dict)
    values: Dict[str, List[str]] = field(default_factory=dict)
    writes: Dict[str, Dict[str, List[str]]] = field(default_factory=dict)
    show: Dict[str, Dict[str, Dict[str, Dict[str, str]]]] = field(default_factory=dict)


class ManifestError(Exception):
    pass


def load(root: Path) -> List[Spoke]:
    """Every manifest below .spine/spokes/, by file name."""
    folder = root / FOLDER
    if not folder.is_dir():
        return []
    spokes = []
    for path in sorted(folder.glob("*.yaml")):
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:
            raise ManifestError(f"{path.name}: not valid YAML: {exc}") from exc
        if not isinstance(data, dict):
            raise ManifestError(f"{path.name}: must be a mapping")
        spokes.append(Spoke(name=str(data.get("name") or path.stem), path=path, model=str(data.get("model") or ""),
                            prefixes={k: [str(v) for v in vs] for k, vs in (data.get("prefixes") or {}).items()},
                            fields={k: [str(v) for v in vs] for k, vs in (data.get("fields") or {}).items()},
                            values={k: [str(v) for v in vs] for k, vs in (data.get("values") or {}).items()},
                            writes={part: {k: [str(v) for v in vs] for k, vs in (spec or {}).items()}
                                    for part, spec in (data.get("writes") or {}).items()},
                            show=_show(path.name, data.get("show"))))
    return spokes


def _show(name: str, data) -> Dict[str, Dict[str, Dict[str, Dict[str, str]]]]:
    """`show` of a manifest: {kind: {field: {language: {value: label}}}}; a kind may also list its
    fields without labels."""
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ManifestError(f"{name}: show must be a mapping of kinds")
    result = {}
    for kind, fields in data.items():
        if isinstance(fields, list):
            fields = {f: None for f in fields}
        if not isinstance(fields, dict):
            raise ManifestError(f"{name}: show.{kind} must list fields or map them to labels")
        result[str(kind)] = {}
        for name_, labels in fields.items():
            if labels is not None and not (isinstance(labels, dict) and all(isinstance(v, dict) for v in labels.values())):
                raise ManifestError(f"{name}: show.{kind}.{name_} must map languages to labels of values")
            result[str(kind)][str(name_)] = {str(lang): {str(k): str(v) for k, v in vals.items()}
                                             for lang, vals in (labels or {}).items()}
    return result


def shown(spokes: List[Spoke], kind: str, values: Dict, language: str) -> List[str]:
    """The fields the spokes show next to the status of an artifact of a kind, as `field: label`
    in the language of the documentation, for each such field the artifact has (US-0056)."""
    out = []
    for s in spokes:
        for name, labels in s.show.get(kind, {}).items():
            value = values.get(name)
            if value is None or value == "":
                continue
            out.append(f"{name}: {labels.get(language, {}).get(str(value), str(value))}")
    return out


def _version(text: str) -> Tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", text))


def accepts(spec: str, version: str) -> bool:
    """Whether a range like ">=1.0, <2.0" includes the version; an empty range includes all."""
    for part in (p.strip() for p in spec.split(",")):
        if not part:
            continue
        m = re.match(r"^(>=|<=|==|>|<)?\s*([\d.]+)$", part)
        if not m:
            return False
        op, wanted = m.group(1) or "==", _version(m.group(2))
        have = _version(version)
        ok = {">=": have >= wanted, "<=": have <= wanted, ">": have > wanted,
              "<": have < wanted, "==": have == wanted}[op]
        if not ok:
            return False
    return True


def extra_fields(spokes: List[Spoke], kind: str) -> set:
    return {f for s in spokes for f in s.fields.get(kind, [])}


def extra_values(spokes: List[Spoke], kind: str, field_name: str) -> set:
    return {v for s in spokes for v in s.values.get(f"{kind}.{field_name}", [])}


def id_pattern(spokes: List[Spoke], kind: str) -> Optional["re.Pattern[str]"]:
    prefixes = sorted({p for s in spokes for p in s.prefixes.get(kind, [])})
    return re.compile(rf"^(?:{'|'.join(map(re.escape, prefixes))})-\d{{4}}$") if prefixes else None
