"""Resolve translation settings that depend on the selected workflow."""

from __future__ import annotations

from spo_legal.errors import InputError
from spo_legal.translation.registry import TRANSLATION_WORKFLOWS, workflow_default


def require_correction_off(enabled: object, budget: object) -> None:
    """a0's LLM reference correction is retired (``deprecated/``); configs may say off.

    Its job, declaring what an SR names but never declares, is now a code repair at
    acceptance (``checks/final_sr/repairs.py``) for every workflow.
    """
    if enabled not in (None, False) or budget not in (None, 0):
        raise InputError("reference_correction_retired")


def validate_validation_mode(mode: str, system: str) -> None:
    """observe (default): repair and record findings; strict: every finding stops."""
    if mode not in ("strict", "observe"):
        raise InputError("invalid_translation_validation_mode")
    if mode == "observe" and system not in TRANSLATION_WORKFLOWS:
        raise InputError("observation_requires_translation")


def stops_batch_on_failure(system: str) -> bool:
    """Default for ``execution.stop_on_failure`` when a config does not set it."""
    return workflow_default(system, "stops_batch_on_failure", False)
