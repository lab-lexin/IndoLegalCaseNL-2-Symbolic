"""Build one Decisions payload per element: shared rules + that element, one Choice per unit.

Jev answers every question independently against the same state, so each question
carries its own task, target ID and target text. The state holds only the matching
element, so other elements cannot be mistaken for support. Heading passages named
by the pair get no question; their text is kept only as ``element.heading`` so a
sentence naming the element can be supported. Options: pass/partial/fail/uncertain.
"""

from __future__ import annotations

import json

from spo_legal.errors import InputError
from spo_legal.checks.evaluation.pairs import validate_pairs
from spo_legal.evaluation.results import VERDICTS
from spo_legal.prompts.common import digest, load_template

QUESTION_VERSION = "7"

# side -> (unit list, assessment key, dimension, task for the target unit)
SIDES = {
    "source": (
        "source_passages", "source_assessments", "completeness",
        "Completeness: is every meaning of `target_text` still present, unchanged, "
        "in `element.candidate_sentences`? Extra claims there do not matter.",
    ),
    "candidate": (
        "candidate_sentences", "candidate_assessments", "support",
        "Support: is every claim of `target_text` stated, with the same meaning, "
        "in `element.source_passages`? Details it leaves out do not matter.",
    ),
}


def _valid_option(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def question_resources() -> tuple[str, dict, str]:
    """Load Jev's shared meaning rules and native Choice option definitions."""
    rules, _ = load_template(__package__, "reconstruction_judge.md")
    text, criteria_hash = load_template(__package__, "criteria.json")
    try:
        criteria = json.loads(text)
    except ValueError:
        raise InputError("invalid_jev_criteria") from None
    if not isinstance(criteria, dict) or set(criteria) != set(SIDES):
        raise InputError("invalid_jev_criteria")
    for options in criteria.values():
        if (not isinstance(options, dict) or set(options) != set(VERDICTS)
                or not all(_valid_option(value) for value in options.values())):
            raise InputError("invalid_jev_criteria")
    return rules, criteria, digest(rules + "\n" + criteria_hash)


def judged_element(pair: dict) -> dict:
    """The element as Jev sees it: headings moved out of the judged passages."""
    headings = set(pair.get("heading_passage_ids", ()))
    element = {"element_id": pair["element_id"]}
    titles = [unit["text"] for unit in pair["source_passages"] if unit["id"] in headings]
    if titles:
        element["heading"] = " ".join(titles)
    element["source_passages"] = [unit for unit in pair["source_passages"] if unit["id"] not in headings]
    element["candidate_sentences"] = pair["candidate_sentences"]
    return element


def compile_element(pair: dict, rules: str, criteria: dict) -> tuple[dict, list[dict]]:
    """One request body for one element; question keys restart per element."""
    element = judged_element(pair)
    questions, mapping = {}, []
    for side, (units, assessments, dimension, task) in SIDES.items():
        for unit in element[units]:
            key = f"q{len(mapping) + 1:04d}"
            questions[key] = {
                "type": "choice",
                "instructions": {
                    "task": task,
                    "target_id": unit["id"],
                    "target_text": unit["text"],
                },
                "criteria": criteria[side],
            }
            mapping.append({
                "question_id": key, "element_id": pair["element_id"],
                "assessment_key": assessments, "dimension": dimension,
                "unit_id": unit["id"],
            })
    state = {"rules": rules, "element": element}
    return {"state": state, "questions": questions}, mapping


def compile_questions(pairs: list[dict]) -> tuple[list[tuple[dict, list[dict]]], str]:
    """Return (payload, mapping) for every element, in element order."""
    pairs = validate_pairs(pairs)
    rules, criteria, template_hash = question_resources()
    return [compile_element(pair, rules, criteria) for pair in pairs], template_hash
