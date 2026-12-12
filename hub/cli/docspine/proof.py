"""Command `proof`: which tests prove the criteria of a story in the gate (US-0067).

The gate column says whether a criterion is proven; this says by what: for every criterion its
own tests and those of the requirements it names, with result, level and report. A criterion
without any test says so, with the forms a test name must take to count.

    proof US-NNNN
"""

from __future__ import annotations

from typing import List

from .project import ID_FORMS, Project


class ProofError(Exception):
    pass


def lines(project: Project, story_id: str) -> List[str]:
    from .check import FAILED, LOW, NO_TEST, PROVEN, _REQ_REF, acceptance_criteria, criteria_status
    story = project.by_id("story").get(story_id)
    if story is None:
        raise ProofError(f"proof: no story {story_id}")
    status = criteria_status(project, story)
    words = {PROVEN: "proven", FAILED: "failed", NO_TEST: "no test",
             LOW: f"proven only below level {project.criterion_level()}"}
    out = []
    criteria = [(ac, text) for ac, text in acceptance_criteria(project, story) if ac]
    if not criteria:
        return [f"{story_id}: no acceptance criteria"]
    for ac, text in criteria:
        gate = status.get(ac, {}).get("gate", NO_TEST)
        out.append(f"{story_id} {ac}: {words.get(gate, gate)}")
        tests = [("", r) for r in project.acceptance
                 if r.story == story_id and r.criterion == ac and r.in_gate]
        refs = list(dict.fromkeys(_REQ_REF.findall(text)))
        tests += [(f"via {r.req}: ", r) for ref in refs for r in project.results if r.req == ref and r.in_gate]
        for via, r in tests:
            out.append(f"  {via}{r.result:7} {r.level or 'no level':11} {r.test}  ({r.path})")
        if not tests:
            out.append(f"  no test names {story_id} {ac}"
                       + (f" or {', '.join(refs)}" if refs else "")
                       + f"; permitted in a test name: {ID_FORMS}")
    return out
