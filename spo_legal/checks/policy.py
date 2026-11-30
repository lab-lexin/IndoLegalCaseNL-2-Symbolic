"""What a failed check does: stop, repair, or diagnose.

Every translation check uses one of these calls. The kind is decided at the call
site, never by an error-name list.

| Call | Kind | Observe mode (default) | Strict mode |
| --- | --- | --- | --- |
| ``require(...)`` | 🛑 structural | stop this step; later steps are blocked | same |
| ``repair(...)`` | 🔧 repair | code changes the data deterministically, records what it did, continues | stop |
| ``diagnose(...)`` | 📝 diagnostic | data kept exactly as it is, finding recorded, continues | stop |
| ``skip_check(...)`` | not checked | recorded: the check's input was unavailable | same |

The difference between a repair and a diagnostic: a repair *changes* what the
next step receives (a dropped unit, a label made from its ID); a diagnostic never
changes anything, it only notes a doubt for the analysis (a quote not found).

Neither repairs nor diagnostics make an SR a candidate. Only the final-SR verdict
does (``final_sr/verdict.py``); meaning is judged by the evaluation.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any, Iterator

from spo_legal.errors import InputError

FINAL_SR_BOUNDARY = "final_sr"


@dataclass
class Findings:
    """What one step recorded while its checks ran (observe mode only)."""

    repairs: list[dict] = field(default_factory=list)
    diagnostics: list[dict] = field(default_factory=list)
    skipped_checks: list[dict] = field(default_factory=list)

    def any(self) -> bool:
        return bool(self.repairs or self.diagnostics)


_findings: ContextVar[Findings | None] = ContextVar("check_findings", default=None)


@contextmanager
def validation_scope(mode: str) -> Iterator[Findings]:
    """Collect one step's findings; strict mode collects nothing, so findings stop.

    The ContextVar keeps concurrent case workers apart.
    """
    findings = Findings()
    token = _findings.set(findings if mode == "observe" else None)
    try:
        yield findings
    finally:
        _findings.reset(token)


class ContractError(InputError):
    """A failed check: its code and JSON path, saved in the step's validation.json."""

    def __init__(self, code: str, path: str = "$", *, details: dict | None = None):
        super().__init__(code)
        self.path = path
        self.errors = [{"path": path, "code": code, **(details or {})}]


# ----- 🛑 structural -----------------------------------------------------------

def require(condition: bool, code: str, path: str = "$", **details: Any) -> None:
    """Stop: without this structure the next step or the compiler cannot work."""
    if not condition:
        raise ContractError(code, path, details=details)


# ----- 🔧 repair ---------------------------------------------------------------

def repair(code: str, path: str = "$", *, action: str, **details: Any) -> None:
    """Record a deterministic fix the caller is about to apply.

    Call it *before* changing the data: in strict mode it stops instead, so
    nothing is changed. ``action`` says what code does, e.g. ``"unit_dropped"``.
    """
    findings = _findings.get()
    if findings is None:
        raise ContractError(code, path, details=details)
    _add(findings.repairs, {"path": path, "code": code, "action": action, **details})


def repair_failure(error: ContractError, *, action: str, **details: Any) -> None:
    """Turn a failure already raised by ``require`` into a repair (e.g. drop the unit)."""
    findings = _findings.get()
    if findings is None:
        raise error
    _add(findings.repairs, {**error.errors[0], "action": action, **details})


def _add(items: list[dict], entry: dict) -> None:
    """A response read twice (e.g. its ``issues``) records each finding once."""
    if entry not in items:
        items.append(entry)


# ----- 📝 diagnostic -----------------------------------------------------------

def diagnose(condition: bool, code: str, path: str = "$", **details: Any) -> bool:
    """Note a doubt without changing anything; the caller handles ``False`` safely."""
    if condition:
        return True
    findings = _findings.get()
    if findings is None:
        raise ContractError(code, path, details=details)
    _add(findings.diagnostics, {"path": path, "code": code, **details})
    return False


def diagnose_failure(error: ContractError) -> None:
    """Turn a failure already raised by ``require`` into a diagnostic.

    For a caller with a safe fallback, e.g. Division keeps an unresolved source link.
    """
    findings = _findings.get()
    if findings is None:
        raise error
    _add(findings.diagnostics, error.errors[0])


# ----- not checked -------------------------------------------------------------

def skip_check(check: str, path: str, reason: str, **details) -> None:
    """A check whose input is unavailable is neither passed nor failed."""
    findings = _findings.get()
    if findings is not None:
        entry = {"check": check, "path": path, "status": "not_checked",
                 "reason": reason, **details}
        if entry not in findings.skipped_checks:
            findings.skipped_checks.append(entry)
