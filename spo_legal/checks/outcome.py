"""Turn check results into step statuses and the per-case translation outcome.

- **Step status** (``translation_stage_statuses`` in ``run.json``) is the
  ``status`` of that step's ``validation.json``: ``passed``,
  ``passed_with_findings``, ``failed``, ``blocked``, ``skipped`` or ``graph_invalid``.
- **Translation outcome** (``translation_report.outcome``): see ``TRANSLATION_OUTCOMES``.
  Only the two ``succeeded`` outcomes are reconstructed and judged.
"""

from __future__ import annotations

TRANSLATION_OUTCOMES = {
    "succeeded": "Succeeded: valid SR, no repairs or diagnostics",
    "succeeded_with_findings": "Succeeded: valid SR, with repairs and/or diagnostics",
    "failed_no_sr": "Failed: a step stopped before an SR existed",
    "failed_final_sr": "Failed: the final SR is invalid (kept as a candidate)",
}
SUCCEEDED_OUTCOMES = ("succeeded", "succeeded_with_findings")


def stage_status(report: dict) -> str:
    """Read one saved step report as the status shown in run metadata."""
    if "status" in report:
        return report["status"]
    # Reports written before the status field existed (layout v9 runs).
    if report.get("skipped"):
        return "skipped"
    if report.get("blocked"):
        return "blocked"
    if report["valid"]:
        return "passed_structure"
    return "continued_with_errors" if report.get("can_continue") else "failed"


def _codes(items: list[dict]) -> list[str]:
    return sorted({item["code"] for item in items})


def classify_translation(
    repairs: list[dict], diagnostics: list[dict], structure: dict, *, path: str,
) -> dict:
    """The outcome once an SR exists: only the final-SR verdict can fail it."""
    findings = [*repairs, *diagnostics]
    if not structure["valid"]:
        outcome = "failed_final_sr"
    else:
        outcome = "succeeded_with_findings" if findings else "succeeded"
    return {
        "outcome": outcome,
        "final_sr_validation": "passed" if structure["valid"] else "failed",
        "final_sr_structure_valid": structure["valid"],
        "final_sr_error_codes": _codes(structure["errors"]),
        "candidate_path": None if structure["valid"] else path,
        "repair_count": len(repairs),
        "diagnostic_count": len(diagnostics),
        "repair_codes": _codes(repairs),
        "diagnostic_codes": _codes(diagnostics),
        "finding_stages": list(dict.fromkeys(
            item["stage"] for item in findings if "stage" in item
        )),
    }


def no_candidate_report(stage: str, category: str) -> dict:
    """A step (or generation) stopped before any SR existed."""
    return {
        "outcome": "failed_no_sr",
        "final_sr_validation": "not_reached",
        "final_sr_structure_valid": None,
        "candidate_path": None,
        "failure_stage": stage,
        "failure_category": category,
    }
