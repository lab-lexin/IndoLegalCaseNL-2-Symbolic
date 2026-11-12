"""Selectable judge contracts, anchored evidence and deterministic local summaries."""

from __future__ import annotations

import json

from spo_legal.errors import InputError
from spo_legal.evaluation.schema import _evidence_text, _unique_object, _invalid_constant

JUDGE_STYLES = ("binary", "partial", "granular")
DIMENSIONS = ("completeness", "support")
VERDICTS = ("pass", "partial", "fail", "uncertain")
LOCAL_VERDICTS = (*VERDICTS, "not_applicable")
VALIDATION_VERSION = "element_units_v1"


def verdicts(style: str) -> tuple[str, ...]:
    if style not in JUDGE_STYLES:
        raise InputError("unknown_judge_style")
    return ("pass", "fail", "uncertain") if style == "binary" else VERDICTS


def response_schema(style: str) -> dict:
    """Generate a native schema for the selected style, without model routing logic."""
    allowed = verdicts(style)
    strings = {"type": "array", "items": {"type": "string"}}
    evidence = {
        "type": "object", "additionalProperties": False,
        "required": ["affects", "source_ids", "candidate_ids", "source_evidence", "candidate_evidence", "explanation"],
        "properties": {
            "affects": {"type": "array", "minItems": 1, "maxItems": 2,
                        "items": {"type": "string", "enum": list(DIMENSIONS)}},
            **{key: strings for key in ("source_ids", "candidate_ids", "source_evidence", "candidate_evidence")},
            "explanation": {"type": "string"},
        },
    }
    properties = {"element_id": {"type": "string"},
                  "findings": {"type": "array", "items": evidence},
                  "uncertainties": {"type": "array", "items": evidence}}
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


def combine_verdicts(values: list[str], *, strict: bool = False) -> str:
    """Retain uncertainty; partial describes a mixture, never a numerical half."""
    values = [value for value in values if value != "not_applicable"]
    if strict and "fail" in values:
        return "fail"
    if not values or "uncertain" in values:
        return "uncertain"
    if all(value == "pass" for value in values):
        return "pass"
    if all(value == "fail" for value in values):
        return "fail"
    return "partial"


def overall(judgment: dict) -> str:
    """A definite failed dimension takes priority in the combined diagnostic."""
    values = [judgment[key] for key in DIMENSIONS]
    return next((value for value in ("fail", "uncertain", "partial") if value in values), "pass")


def unit_counts(assessments: list[dict]) -> dict:
    counts = {key: sum(item["verdict"] == key for item in assessments) for key in LOCAL_VERDICTS}
    denominator = len(assessments) - counts["not_applicable"]
    return {"counts": counts, "assessed_units": denominator,
            "fully_preserved_or_supported_rate": counts["pass"] / denominator if denominator else None,
            "partial_weight": None}


def parse_element_judgment(raw: str, *, pair: dict, style: str) -> tuple[dict | None, dict]:
    """Check ownership, full unit inventories and evidence anchors, not semantic truth."""
    errors, normalized = [], []

    def fail(path: str, code: str) -> None:
        errors.append({"path": path, "code": code})

    def report() -> dict:
        return {"valid": not errors, "errors": errors, "interpretation_verified": False,
                "validation_version": VALIDATION_VERSION, "normalized_evidence_matches": normalized}

    try:
        value = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
    except (ValueError, TypeError, RecursionError):
        fail("$", "invalid_judgment_json")
        return None, report()
    schema = response_schema(style)
    if not isinstance(value, dict) or set(value) != set(schema["required"]):
        fail("$", "invalid_judgment_fields")
        return None, report()
    if value["element_id"] != pair["element_id"]:
        fail("element_id", "changed_element_id")
    source = {unit["id"]: unit["text"] for unit in pair["source_passages"]}
    candidate = {unit["id"]: unit["text"] for unit in pair["candidate_sentences"]}
    affected = {kind: {dimension: set() for dimension in DIMENSIONS}
                for kind in ("findings", "uncertainties")}
    evidence_fields = {"affects", "source_ids", "candidate_ids", "source_evidence", "candidate_evidence", "explanation"}
    for kind in affected:
        entries = value[kind]
        if not isinstance(entries, list):
            fail(kind, "expected_array")
            continue
        for index, entry in enumerate(entries):
            path = f"{kind}[{index}]"
            if not isinstance(entry, dict) or set(entry) != evidence_fields:
                fail(path, "invalid_evidence_fields")
                continue
            dims = entry["affects"]
            valid_dims = isinstance(dims, list) and bool(dims) and all(
                isinstance(item, str) and item in DIMENSIONS for item in dims
            )
            if not valid_dims or len(set(dims)) != len(dims):
                fail(path, "invalid_affected_dimensions")
                valid_dims = False
            if not isinstance(entry["explanation"], str) or not entry["explanation"].strip():
                fail(path, "missing_explanation")
            quoted = False
            for prefix, units, dimension in (("source", source, "completeness"), ("candidate", candidate, "support")):
                ids, quotes = entry[prefix + "_ids"], entry[prefix + "_evidence"]
                valid_ids = isinstance(ids, list) and all(isinstance(key, str) and key in units for key in ids)
                if not valid_ids or len(set(ids)) != len(ids):
                    fail(path + "." + prefix + "_ids", "invalid_or_cross_element_unit_id")
                    ids = []
                elif valid_dims and dimension in dims:
                    affected[kind][dimension].update(ids)
                if not isinstance(quotes, list):
                    fail(path, "invalid_quote_array")
                    continue
                for quote_index, quote in enumerate(quotes):
                    location = f"{path}.{prefix}_evidence[{quote_index}]"
                    if not isinstance(quote, str) or not quote.strip():
                        fail(location, "invalid_quote")
                    elif any(quote in units[key] for key in ids):
                        quoted = True
                    elif any(_evidence_text(quote) in _evidence_text(units[key]) for key in ids):
                        quoted = True
                        normalized.append({"path": location, "method": "casefold_nfc_whitespace"})
                    else:
                        fail(location, "quote_not_in_cited_units")
            if not quoted:
                fail(path, "missing_anchored_evidence")
            if valid_dims:
                for dimension in dims:
                    prefix = "source" if dimension == "completeness" else "candidate"
                    if not entry[prefix + "_ids"] or not entry[prefix + "_evidence"]:
                        fail(path, "missing_dimension_evidence")

    if style == "granular":
        for key, units, dimension in (("source_assessments", source, "completeness"),
                                      ("candidate_assessments", candidate, "support")):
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
                has_finding = item["id"] in affected["findings"][dimension]
                has_uncertainty = item["id"] in affected["uncertainties"][dimension]
                if verdict in {"partial", "fail"} and not has_finding:
                    fail(path, "defect_without_finding")
                if has_finding and verdict not in {"partial", "fail", "uncertain"}:
                    fail(path, "finding_verdict_conflict")
                if verdict == "uncertain" and not has_uncertainty:
                    fail(path, "uncertainty_without_evidence")
                if has_uncertainty and verdict in {"pass", "not_applicable"}:
                    fail(path, "uncertainty_verdict_conflict")
            if ids != list(units):
                fail(key, "missing_duplicate_or_reordered_unit_assessment")
        if errors:
            return None, report()
        for key, dimension in (("source_assessments", "completeness"), ("candidate_assessments", "support")):
            values = [item["verdict"] for item in value[key] if item["verdict"] != "not_applicable"]
            # Empty/organizational-only sides have no substantive assessment target.
            # Their unit rates remain null, never a fabricated 100%.
            value[dimension] = combine_verdicts(values) if values else "pass"
        value["reasons"] = {key: "Derived from local assessments; see unit verdicts." for key in DIMENSIONS}
        value["unit_summary"] = {"source": unit_counts(value["source_assessments"]),
                                 "candidate": unit_counts(value["candidate_assessments"])}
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
            if verdict in {"fail", "partial"} and not affected["findings"][dimension]:
                fail(dimension, "defect_without_finding")
            if affected["findings"][dimension] and verdict not in {"fail", "partial", "uncertain"}:
                fail(dimension, "finding_verdict_conflict")
            if style == "binary" and affected["findings"][dimension] and verdict != "fail":
                fail(dimension, "definite_binary_finding_requires_fail")
            if verdict == "uncertain" and not affected["uncertainties"][dimension]:
                fail(dimension, "uncertainty_without_evidence")
            if verdict == "pass" and affected["uncertainties"][dimension]:
                fail(dimension, "uncertainty_verdict_conflict")
    if errors:
        return None, report()
    value["style"] = style
    value["overall"] = overall(value)
    return value, report()
