"""Test helpers: requirement tags."""


def level(name: str):
    """The test level of a test class; without it a test is at level component (hub ADR-0043)."""
    def mark(cls):
        cls._level = name
        return cls
    return mark


def req(*ids: str):
    """Tag a test method or class with the requirement IDs it proves."""
    def mark(obj):
        obj._reqs = tuple(getattr(obj, "_reqs", ())) + ids
        return obj
    return mark


def criterion(story: str, *criteria: str):
    """Tag a test method or class with the acceptance criteria of a story it proves (as in the hub)."""
    return req(*(f"{story} {c}" for c in criteria))
