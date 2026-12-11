"""Every ``validation.json`` shape written by translation, in one place.

Each report carries the same lists, so any step folder reads the same way:

- ``errors``: 🛑 structural failures (only in a failed step or an invalid graph);
- ``repairs``: 🔧 what code changed, and why;
- ``diagnostics``: 📝 doubts noted without changing anything;
- ``skipped_checks``: checks whose input was unavailable;
- ``status``: ``passed``, ``passed_with_findings``, ``failed``, ``blocked``,
  ``skipped`` or, for the assembled graph only, ``graph_invalid``.

| Builder | When |
| --- | --- |
| ``step_report`` | A step's output was checked and passed on |
| ``failed_step_report`` | A structural check stopped this step |
| ``blocked_by_report`` | An earlier step stopped, so this step never ran |
| ``skipped_report`` | The workflow skipped an optional call (no expansion targets) |
| ``assembly_report`` | The deterministic assembly after the last model call |
| ``candidate_report`` | ``05_final/candidate_validation.json``: the final SR is invalid |
"""

from __future__ import annotations

from typing import Any

from spo_legal.checks.policy import Findings
from spo_legal.errors import InputError


def _findings(findings: Findings | None) -> dict:
    findings = findings or Findings()
    return {"repairs": list(findings.repairs), "diagnostics": list(findings.diagnostics),
            "skipped_checks": list(findings.skipped_checks)}


def passed_status(findings: Findings | None) -> str:
    return "passed_with_findings" if findings is not None and findings.any() else "passed"


def consumed_handoff_report(output: Any) -> dict:
    """Base report for a checked step; the step may add its own counters."""
    return {"valid": True, "errors": [], "meaning_assessed": False,
            "issues": output.get("issues", []) if isinstance(output, dict) else []}


def step_report(report: dict, findings: Findings, mode: str) -> dict:
    return {**report, "status": passed_status(findings), "validation_mode": mode,
            **_findings(findings)}


def failed_step_report(error: InputError, findings: Findings, mode: str, *, path: str = "$") -> dict:
    """The stopping error, plus whatever this step had already recorded."""
    return {
        "valid": False, "status": "failed",
        "errors": getattr(error, "errors", [{"path": path, "code": str(error)}]),
        "validation_mode": mode, "meaning_assessed": False, **_findings(findings),
    }


def skipped_report(reason: str, mode: str) -> dict:
    return {"valid": True, "status": "skipped", "skipped": True, "reason": reason,
            "validation_mode": mode, "errors": [], "meaning_assessed": False,
            **_findings(None)}


def blocked_by_report(failed_stage: str, mode: str) -> dict:
    return {"valid": False, "status": "blocked", "blocked": True, "blocked_by": failed_stage,
            "validation_mode": mode, "errors": [], "meaning_assessed": False,
            **_findings(None)}


def assembly_report(final_structure: dict, mode: str, findings: Findings) -> dict:
    """Compile-time graph check plus every repair/diagnostic carried from the steps.

    The assembled SR always continues to acceptance, which gives the final verdict.
    """
    status = passed_status(findings) if final_structure["valid"] else "graph_invalid"
    return {**final_structure, "status": status, "validation_mode": mode, **_findings(findings)}


def candidate_report(structure: dict, findings: Findings, mode: str) -> dict:
    """The final SR failed its verdict: kept for inspection, never accepted."""
    return {**structure, "valid": False, "status": "graph_invalid", "candidate_only": True,
            "validation_mode": mode, "meaning_assessed": False, **_findings(findings)}
