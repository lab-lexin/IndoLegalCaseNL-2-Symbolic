"""Judge response contract and mechanical evidence/consistency checks."""

from __future__ import annotations

import json
import unicodedata
from typing import Any

DIMENSIONS = ("completeness", "support")
VERDICTS = ("pass", "fail", "uncertain")
VALIDATION_VERSION = "0.2"


def _evidence_text(text: str) -> str:
    """Allow case/whitespace differences, preserving words, punctuation and digits."""
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())

EVIDENCE_SCHEMA = {
    "type": "object",
    "properties": {
        "affects": {"type": "array", "minItems": 1, "maxItems": 2,
                    "items": {"type": "string", "enum": list(DIMENSIONS)}},
        "source_evidence": {"type": "array", "items": {"type": "string"}},
        "candidate_evidence": {"type": "array", "items": {"type": "string"}},
        "explanation": {"type": "string"},
    },
    "required": ["affects", "source_evidence", "candidate_evidence", "explanation"],
    "additionalProperties": False,
}
JUDGMENT_SCHEMA = {
    "type": "object",
    "properties": {
        **{name: {"type": "string", "enum": list(VERDICTS)} for name in DIMENSIONS},
        "reasons": {
            "type": "object",
            "properties": {name: {"type": "string"} for name in DIMENSIONS},
            "required": list(DIMENSIONS), "additionalProperties": False,
        },
        "findings": {"type": "array", "items": EVIDENCE_SCHEMA},
        "uncertainties": {"type": "array", "items": EVIDENCE_SCHEMA},
    },
    "required": [*DIMENSIONS, "reasons", "findings", "uncertainties"],
    "additionalProperties": False,
}


def _unique_object(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_field")
        result[key] = value
    return result


def _invalid_constant(value: str) -> None:
    raise ValueError("non_finite_json_number")


def overall_verdict(judgment: dict) -> str:
    values = [judgment[name] for name in DIMENSIONS]
    return next((value for value in ("fail", "uncertain", "partial") if value in values), "pass")


def parse_judgment(raw: str, *, source_text: str, candidate_text: str) -> tuple[Any, dict]:
    """Check quoted evidence with audited cosmetic tolerance, not its interpretation."""
    errors = []
    normalized_matches = []

    def fail(path: str, code: str) -> None:
        errors.append({"path": path, "code": code})

    def report() -> dict:
        return {
            "valid": not errors, "errors": errors, "interpretation_verified": False,
            "validation_version": VALIDATION_VERSION,
            "normalized_evidence_matches": normalized_matches,
        }

    try:
        value = json.loads(raw, object_pairs_hook=_unique_object,
                           parse_constant=_invalid_constant)
    except (ValueError, TypeError, RecursionError):
        fail("$", "invalid_judgment_json")
        return None, report()
    required = {*DIMENSIONS, "reasons", "findings", "uncertainties"}
    if not isinstance(value, dict) or set(value) != required:
        fail("$", "invalid_judgment_fields")
        return value, report()
    for name in DIMENSIONS:
        if value[name] not in VERDICTS:
            fail(name, "invalid_verdict")
    reasons = value["reasons"]
    if (not isinstance(reasons, dict) or set(reasons) != set(DIMENSIONS)
            or any(not isinstance(reasons.get(n), str) or not reasons[n].strip() for n in DIMENSIONS)):
        fail("reasons", "invalid_reasons")
    affected = {"findings": set(), "uncertainties": set()}
    for kind in affected:
        if not isinstance(value[kind], list):
            fail(kind, "expected_array")
            continue
        for index, item in enumerate(value[kind]):
            path = f"{kind}[{index}]"
            if not isinstance(item, dict) or set(item) != set(EVIDENCE_SCHEMA["required"]):
                fail(path, "invalid_evidence_fields")
                continue
            dims = item["affects"]
            if (not isinstance(dims, list) or not dims
                    or any(not isinstance(d, str) or d not in DIMENSIONS for d in dims)):
                fail(path + ".affects", "invalid_dimensions")
            elif len(dims) != len(set(dims)):
                fail(path + ".affects", "duplicate_dimensions")
            else:
                affected[kind].update(dims)
            if not isinstance(item["explanation"], str) or not item["explanation"].strip():
                fail(path, "missing_explanation")
            has_evidence = False
            for field, text in (("source_evidence", source_text), ("candidate_evidence", candidate_text)):
                quotes = item[field]
                if not isinstance(quotes, list):
                    fail(path + "." + field, "expected_array")
                    continue
                for quote_index, quote in enumerate(quotes):
                    if not isinstance(quote, str) or not quote.strip():
                        fail(path + "." + field, "quote_not_in_input")
                    elif quote in text:
                        has_evidence = True
                    elif _evidence_text(quote) in _evidence_text(text):
                        has_evidence = True
                        normalized_matches.append({
                            "path": f"{path}.{field}[{quote_index}]",
                            "method": "casefold_nfc_whitespace",
                        })
                    else:
                        fail(path + "." + field, "quote_not_in_input")
            if not has_evidence:
                fail(path, "missing_evidence")
    for name in DIMENSIONS:
        if value[name] == "fail" and name not in affected["findings"]:
            fail(name, "failure_without_finding")
        if value[name] != "fail" and name in affected["findings"]:
            fail(name, "finding_verdict_conflict")
        if value[name] == "uncertain" and name not in affected["uncertainties"]:
            fail(name, "uncertainty_without_explanation")
        if value[name] == "pass" and name in affected["uncertainties"]:
            fail(name, "unresolved_uncertainty_with_pass")
    return value, report()
