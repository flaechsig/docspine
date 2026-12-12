"""The model of the hub, read from model.yaml (ADR-0034): kinds, fields, values, statuses,
status transitions and relations. Everything the checker knows about artifacts comes from here.
"""

from __future__ import annotations

import contextlib
import pkgutil
import re
from functools import lru_cache
from typing import Dict, Iterator, List, Optional, Tuple

from ._vendor import yaml

_override: Optional[dict] = None


@lru_cache(maxsize=1)
def _bundled() -> dict:
    # pkgutil reads the file also from inside the zipapp docspine.pyz
    return yaml.safe_load(pkgutil.get_data(__package__, "model.yaml").decode("utf-8"))


def _data() -> dict:
    return _override if _override is not None else _bundled()


@contextlib.contextmanager
def override(data: dict) -> Iterator[None]:
    """Use another model for the duration of a block (tests)."""
    global _override
    previous, _override = _override, data
    try:
        yield
    finally:
        _override = previous


def bundled() -> dict:
    """A fresh copy of the bundled model, to change in tests."""
    return yaml.safe_load(pkgutil.get_data(__package__, "model.yaml").decode("utf-8"))


def version() -> str:
    return str(_data()["version"])


def kinds() -> Dict[str, dict]:
    return _data()["kinds"]


def folders() -> Dict[str, str]:
    """Kind -> folder below docs/."""
    return {kind: spec["folder"] for kind, spec in kinds().items()}


def id_kinds() -> Tuple[str, ...]:
    """The kinds whose artifacts carry an ID."""
    return tuple(kind for kind, spec in kinds().items() if "id" in spec)


def id_pattern(kind: str) -> "re.Pattern[str]":
    return re.compile(f"^(?:{kinds()[kind]['id']})$")


def statuses(kind: str) -> List[str]:
    """The statuses of a kind, in the order of the model; [] for a kind without status."""
    return list(kinds()[kind].get("status", {}))


def transitions(kind: str) -> Dict[str, List[str]]:
    return {status: list(targets or []) for status, targets in kinds()[kind].get("status", {}).items()}


def schema(kind: str) -> Tuple[List[str], Dict[str, set], List[str]]:
    """(required fields, {field: permitted values}, list fields); `status` is among the
    permitted values when the kind has statuses."""
    fields = kinds()[kind].get("fields", {})
    permitted = {field: {str(v) for v in values} for field, values in (fields.get("values") or {}).items()}
    if statuses(kind):
        permitted["status"] = set(statuses(kind))
    return list(fields.get("required", [])), permitted, list(fields.get("lists", []))


def reserved(kind: str) -> Dict[str, List[str]]:
    """Status -> the spokes that alone may set it (ADR-0036)."""
    return {status: list(names or []) for status, names in (kinds()[kind].get("reserved") or {}).items()}


def optional(kind: str) -> List[str]:
    return list(kinds()[kind].get("fields", {}).get("optional", []))


def relations(kind: str) -> Dict[str, List[str]]:
    """Field -> the kinds it may refer to."""
    out = {}
    for field, target in (kinds()[kind].get("relations") or {}).items():
        out[field] = list(target) if isinstance(target, list) else [target]
    return out
