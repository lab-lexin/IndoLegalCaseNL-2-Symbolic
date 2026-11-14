"""Simple judge records and deterministic summaries; semantic reasons stay with verdicts."""

from __future__ import annotations

import json

from spo_legal.errors import InputError
from spo_legal.evaluation.llm.legacy_schema import _unique_object, _invalid_constant
from spo_legal.evaluation.results import (
    DIMENSIONS, JUDGE_STYLES, LOCAL_VERDICTS, VERDICTS, overall, summarize_units,
)

VALIDATION_VERSION = "document_element_reasons_v1"


def verdicts(style: str) -> tuple[str, ...]:
    if style not in JUDGE_STYLES:
        raise InputError("unknown_judge_style")
    return ("pass", "fail", "uncertain") if style == "binary" else VERDICTS


def response_schema(style: str) -> dict:
    """One document response containing the ordered judgments for all elements."""
    return {
        "type": "object", "additionalProperties": False, "required": ["elements"],
        "properties": {"elements": {
            "type": "array", "minItems": 1, "items": _element_response_schema(style),
        }},
    }


def _element_response_schema(style: str) -> dict:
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


def parse_element_judgment(raw: str, *, pair: dict, style: str) -> tuple[dict | None, dict]:
    """Check record shape, exact unit inventory and reasons, not semantic truth."""
    errors = []

    def fail(path: str, code: str) -> None:
        errors.append({"path": path, "code": code})

    def report() -> dict:
        return {"valid": not errors, "errors": errors, "interpretation_verified": False,
                "validation_version": VALIDATION_VERSION}

    try:
        value = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
    except (ValueError, TypeError, RecursionError):
        fail("$", "invalid_judgment_json")
        return None, report()
    schema = _element_response_schema(style)
    if not isinstance(value, dict) or set(value) != set(schema["required"]):
        fail("$", "invalid_judgment_fields")
        return None, report()
    if value["element_id"] != pair["element_id"]:
        fail("element_id", "changed_element_id")
    source = {unit["id"]: unit["text"] for unit in pair["source_passages"]}
    candidate = {unit["id"]: unit["text"] for unit in pair["candidate_sentences"]}
    if style == "granular":
        for key, units in (("source_assessments", source), ("candidate_assessments", candidate)):
            assessments = value[key]
            if not isinstance(assessments, list):
                fail(key, "expected_array")
                continue
            ids = []
            for index, item in enumerate(assessments):
                path = f"{key}[{index}]"
                if not isinstance(item, dict) or set(item) != {"id", "verdict", "reason"}:
                    fail(path, "invalid_assessment")
                    continue
                ids.append(item["id"])
                verdict = item["verdict"]
                if not isinstance(verdict, str) or verdict not in LOCAL_VERDICTS:
                    fail(path, "invalid_verdict")
                    continue
                if not isinstance(item["reason"], str) or not item["reason"].strip():
                    fail(path, "missing_reason")
                if not isinstance(item["id"], str):
                    fail(path, "invalid_unit_id")
                    continue
            if ids != list(units):
                fail(key, "missing_duplicate_or_reordered_unit_assessment")
        if errors:
            return None, report()
        summarize_units(value)
    else:
        reasons = value["reasons"]
        if not isinstance(reasons, dict) or set(reasons) != set(DIMENSIONS):
            fail("reasons", "invalid_reasons")
        for dimension in DIMENSIONS:
            verdict = value[dimension]
            if not isinstance(verdict, str) or verdict not in verdicts(style):
                fail(dimension, "invalid_verdict")
                continue
            if isinstance(reasons, dict) and (not isinstance(reasons.get(dimension), str) or not reasons[dimension].strip()):
                fail(dimension, "missing_reason")
    if errors:
        return None, report()
    value["style"] = style
    value["overall"] = overall(value)
    return value, report()


def parse_document_judgment(raw: str, *, pairs: list[dict], style: str) -> tuple[list[dict] | None, dict]:
    """Validate one response with a complete ordered report for every element."""
    report = {"valid": False, "errors": [], "elements": [],
              "interpretation_verified": False, "validation_version": VALIDATION_VERSION}
    try:
        value = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
    except (ValueError, TypeError, RecursionError):
        report["errors"].append({"path": "$", "code": "invalid_judgment_json"})
        return None, report
    if (not isinstance(value, dict) or set(value) != {"elements"}
            or not isinstance(value["elements"], list)):
        report["errors"].append({"path": "$", "code": "invalid_document_judgment_fields"})
        return None, report
    expected = [pair["element_id"] for pair in pairs]
    actual = [item.get("element_id") if isinstance(item, dict) else None for item in value["elements"]]
    if actual != expected:
        report["errors"].append({"path": "elements", "code": "missing_duplicate_or_reordered_element_judgment"})
        return None, report
    judgments = []
    for index, (item, pair) in enumerate(zip(value["elements"], pairs)):
        judgment, local = parse_element_judgment(
            json.dumps(item, ensure_ascii=False), pair=pair, style=style,
        )
        report["elements"].append({"element_id": pair["element_id"], **local})
        report["errors"].extend(
            {**error, "path": f"elements[{index}].{error['path']}"} for error in local["errors"]
        )
        if judgment is not None:
            judgments.append(judgment)
    report["valid"] = not report["errors"]
    return (judgments if report["valid"] else None), report
