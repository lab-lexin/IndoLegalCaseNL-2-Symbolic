"""Shared verdict categories, unit counts and deterministic rollups."""

from __future__ import annotations

JUDGE_STYLES = ("binary", "partial", "granular")
DIMENSIONS = ("completeness", "support")
VERDICTS = ("pass", "partial", "fail", "uncertain")
# Jev v8 offers three options only; doubt is "not pass" (see the rules' Choosing section).
JEV_VERDICTS = ("pass", "partial", "fail")
LOCAL_VERDICTS = (*VERDICTS, "not_applicable")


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


def summarize_units(value: dict) -> dict:
    """Derive granular element summaries without interpreting reasons or probabilities."""
    for key, dimension in (("source_assessments", "completeness"), ("candidate_assessments", "support")):
        values = [item["verdict"] for item in value[key] if item["verdict"] != "not_applicable"]
        value[dimension] = combine_verdicts(values) if values else "pass"
    value["unit_summary"] = {"source": unit_counts(value["source_assessments"]),
                             "candidate": unit_counts(value["candidate_assessments"])}
    if any("heading" in item for item in value["source_assessments"]):
        # Jev v10 labels title-line passages; completeness is also counted without them.
        value["unit_summary"]["source_excluding_headings"] = unit_counts(
            [item for item in value["source_assessments"] if not item["heading"]])
    value["overall"] = overall(value)
    return value
