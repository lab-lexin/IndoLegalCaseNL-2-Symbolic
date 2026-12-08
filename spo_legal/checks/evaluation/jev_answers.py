"""Jev Choice answers: full question coverage, probability shape and top choice.

Valid answers are regrouped under their original element and unit IDs.
"""

from __future__ import annotations

import math

from spo_legal.evaluation.results import JEV_VERDICTS, summarize_units

VALIDATION_VERSION = "jev_choices_v3"  # v2: no not_applicable option; v3: no uncertain option


def _probability(value) -> bool:
    return type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 1


def parse_answers(
    value: dict, *, pairs: list[dict], mapping: list[dict],
) -> tuple[list[dict] | None, dict]:
    """Check typed decisions, not whether the chosen semantic interpretation is right."""
    report = {"valid": False, "errors": [], "interpretation_verified": False,
              "validation_version": VALIDATION_VERSION, "reason_available": False}
    errors = report["errors"]
    answers = value.get("answers")
    if not isinstance(answers, dict) or set(answers) != {item["question_id"] for item in mapping}:
        errors.append({"path": "answers", "code": "missing_or_unexpected_question_answer"})
        return None, report
    elements = {
        pair["element_id"]: {
            "element_id": pair["element_id"],
            "source_assessments": [],
            "candidate_assessments": [],
            "style": "granular",
        }
        for pair in pairs
    }
    for item in mapping:
        key = item["question_id"]
        answer = answers[key]
        if (not isinstance(answer, dict)
                or not {"type", "choice", "probabilities", "confidence"} <= answer.keys()
                or answer["type"] != "choice"):
            errors.append({"path": key, "code": "invalid_choice_answer"})
            continue
        probabilities, choice = answer["probabilities"], answer["choice"]
        if (not isinstance(probabilities, dict) or set(probabilities) != set(JEV_VERDICTS)
                or not all(_probability(p) for p in probabilities.values())
                or not math.isclose(sum(probabilities.values()), 1.0, abs_tol=0.001)):
            errors.append({"path": key, "code": "invalid_choice_probabilities"})
            continue
        if (not isinstance(choice, str) or choice not in probabilities
                or probabilities[choice] + 0.000001 < max(probabilities.values())):
            errors.append({"path": key, "code": "choice_not_highest_probability"})
            continue
        if not _probability(answer["confidence"]):
            errors.append({"path": key, "code": "invalid_choice_confidence"})
            continue
        elements[item["element_id"]][item["assessment_key"]].append({
            "id": item["unit_id"], "verdict": choice, "reason": None,
            "probabilities": probabilities, "confidence": answer["confidence"],
        })
    report["valid"] = not errors
    if errors:
        return None, report
    return [summarize_units(element) for element in elements.values()], report
