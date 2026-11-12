"""Explicit observation policy for checks that leave the next handoff consumable."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Iterator


@dataclass
class ValidationAudit:
    """Failures and unavailable checks retained for one consumable handoff."""

    errors: list[dict] = field(default_factory=list)
    skipped_checks: list[dict] = field(default_factory=list)


_observations: ContextVar[ValidationAudit | None] = ContextVar(
    "translation_observations", default=None,
)


@contextmanager
def validation_scope(mode: str) -> Iterator[ValidationAudit]:
    """Collect eligible failures within one handoff; isolate concurrent case workers."""
    audit = ValidationAudit()
    token = _observations.set(audit if mode == "observe" else None)
    try:
        yield audit
    finally:
        _observations.reset(token)


def observe_failure(error: dict) -> bool:
    """Retain the original error without repairing, normalizing or suppressing it."""
    observations = _observations.get()
    if observations is None:
        return False
    observations.errors.append(error)
    return True


def skip_check(check: str, path: str, reason: str, **details) -> None:
    """Unavailable checks are neither successful nor additional invented failures."""
    observations = _observations.get()
    if observations is not None:
        entry = {"check": check, "path": path, "status": "not_checked",
                 "reason": reason, **details}
        if entry not in observations.skipped_checks:
            observations.skipped_checks.append(entry)
