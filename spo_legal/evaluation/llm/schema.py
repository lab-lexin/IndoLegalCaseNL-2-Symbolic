"""The generative judge's response schema: one ordered result per element.

The response check lives in ``checks/evaluation/llm_judgment.py``.
"""

from __future__ import annotations

from spo_legal.errors import InputError
from spo_legal.evaluation.results import DIMENSIONS, JUDGE_STYLES, LOCAL_VERDICTS, VERDICTS


def verdicts(style: str) -> tuple[str, ...]:
    if style not in JUDGE_STYLES:
        raise InputError("unknown_judge_style")
    return ("pass", "fail", "uncertain") if style == "binary" else VERDICTS


def response_schema(style: str) -> dict:
    """One document response containing the ordered judgments for all elements."""
    return {
        "type": "object", "additionalProperties": False, "required": ["elements"],
        "properties": {"elements": {
            "type": "array", "minItems": 1, "items": element_response_schema(style),
        }},
    }


def element_response_schema(style: str) -> dict:
    """Keep the chosen assessment granularity inside each element result."""
    allowed = verdicts(style)
    properties = {"element_id": {"type": "string"}}
    if style == "granular":
        assessment = {
            "type": "object", "additionalProperties": False,
            "required": ["id", "verdict", "reason"],
            "properties": {"id": {"type": "string"}, "reason": {"type": "string"},
                           "verdict": {"type": "string", "enum": list(LOCAL_VERDICTS)}},
        }
        properties.update({key: {"type": "array", "items": assessment}
                           for key in ("source_assessments", "candidate_assessments")})
    else:
        properties.update({key: {"type": "string", "enum": list(allowed)} for key in DIMENSIONS})
        properties["reasons"] = {
            "type": "object", "additionalProperties": False, "required": list(DIMENSIONS),
            "properties": {key: {"type": "string"} for key in DIMENSIONS},
        }
    return {"type": "object", "properties": properties,
            "required": list(properties), "additionalProperties": False}
