"""Shared config-value checks without model creation or workflow imports."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from spo_legal.errors import InputError


def require_fields(value: Any, *, required: set[str], optional: set[str]) -> dict:
    if (
        not isinstance(value, dict)
        or not required <= value.keys()
        or value.keys() - required - optional
    ):
        raise InputError("invalid_experiment_config_fields")
    return value


def choose(value: Any, choices: Any) -> str:
    if not isinstance(value, str) or value not in choices:
        raise InputError("invalid_experiment_config_value")
    return value


def boolean(value: Any) -> bool:
    if type(value) is not bool:
        raise InputError("invalid_experiment_config_value")
    return value


def project_path(value: Any, root: Path) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise InputError("invalid_experiment_config_path")
    return (root / value).resolve()


def unique_fields(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError("duplicate_experiment_config_field")
        result[key] = value
    return result


def fingerprint(path: Path) -> dict[str, str]:
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
