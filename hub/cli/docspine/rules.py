"""The rules of the checker: name, number, short text and long text (ADR-0035)."""

from __future__ import annotations

import pkgutil
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, Optional

from ._vendor import yaml


@dataclass(frozen=True)
class Rule:
    name: str
    number: int
    short: str
    long: str


@lru_cache(maxsize=1)
def _load() -> Dict[int, Rule]:
    # pkgutil reads the file also from inside the zipapp docspine.pyz
    data = yaml.safe_load(pkgutil.get_data(__package__, "rules.yaml").decode("utf-8"))
    return {entry["number"]: Rule(entry["name"], entry["number"], entry["short"], entry["long"].strip())
            for entry in data}


def all_rules() -> Dict[int, Rule]:
    return dict(_load())


def by_number(number: int) -> Optional[Rule]:
    return _load().get(number)


def find(key: str) -> Optional[Rule]:
    """A rule by its name or its number."""
    key = key.strip()
    if key.isdigit():
        return by_number(int(key))
    return next((r for r in _load().values() if r.name == key), None)


def label(number: int) -> str:
    """How a finding names its rule: `name (error N)`, or `error N` for an unknown number."""
    rule = by_number(number)
    return f"{rule.name} (error {number})" if rule else f"error {number}"
