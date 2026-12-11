"""Explicit optional generation controls, independent of serving and prompt construction."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from spo_legal.errors import InputError

GENERATION_CONTROLS = {
    "thinking",
    "thinking_level",
    "reasoning_effort",
    "top_p",
    "top_k",
    "min_p",
    "presence_penalty",
    "frequency_penalty",
    "repetition_penalty",
    "seed",
}


def validate_generation_controls(value: Any) -> dict[str, Any]:
    """Validate neutral values; the selected adapter separately checks support."""
    if not isinstance(value, dict) or value.keys() - GENERATION_CONTROLS:
        raise InputError("invalid_generation_controls")
    for name, item in value.items():
        if name == "thinking":
            valid = type(item) is bool
        elif name == "thinking_level":
            valid = isinstance(item, str) and item in {"minimal", "low", "medium", "high"}
        elif name == "reasoning_effort":
            valid = isinstance(item, str) and item in {
                "none", "minimal", "low", "medium", "high", "xhigh", "max"
            }
        elif name in {"seed", "top_k"}:
            valid = type(item) is int and (
                (0 <= item <= 2**31 - 1)
                if name == "seed"
                else (item == -1 or 1 <= item <= 2**31 - 1)
            )
        else:
            valid = type(item) in (float, int) and math.isfinite(item)
            if valid:
                low, high = (0, 1) if name in {"top_p", "min_p"} else (-2, 2)
                if name == "repetition_penalty":
                    low, high = 0.01, 10
                valid = low <= item <= high
                if name == "top_p":
                    valid = valid and item > 0
        if not valid:
            raise InputError("invalid_generation_controls")
    return dict(value)


def read_generation_controls(path: Path | None) -> dict[str, Any]:
    if path is None:
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError):
        raise InputError("unreadable_generation_config") from None
    return validate_generation_controls(value)


def validate_stage_generation_controls(value: Any) -> dict[str, dict[str, Any]]:
    """Validate explicit per-stage overrides; callers merge them over global controls."""
    if not isinstance(value, dict) or any(
        not isinstance(stage, str) or not stage.strip() for stage in value
    ):
        raise InputError("invalid_stage_generation_controls")
    return {stage: validate_generation_controls(controls)
            for stage, controls in value.items()}
