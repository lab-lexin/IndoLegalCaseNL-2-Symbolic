"""Basic structure guards and explicit, consumable consistency checks."""

from __future__ import annotations

import re
from typing import Any

from spo_legal.errors import InputError
from spo_legal.translation.checks.policy import observe_failure

ID_PATTERN = r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$"
READABLE_ID = re.compile(ID_PATTERN)


class ContractError(InputError):
    """A safe category and JSON path retained in the stage validation report."""

    def __init__(self, code: str, path: str = "$", *, details: dict | None = None):
        super().__init__(code)
        self.path = path
        self.errors = [{"path": path, "code": code, **(details or {})}]


def require(condition: bool, code: str, path: str = "$", **details: Any) -> None:
    """Reject unusable structure; error names never change this decision."""
    if not condition:
        raise ContractError(code, path, details=details)


def audit_check(condition: bool, code: str, path: str = "$", **details: Any) -> bool:
    """A guarded audit failure may continue; the caller must handle False safely."""
    if condition:
        return True
    if observe_failure({"path": path, "code": code, **details}):
        return False
    raise ContractError(code, path, details=details)


def record(value: Any, required: set[str], optional: set[str], path: str) -> None:
    require(isinstance(value, dict), "expected_object", path)
    require(required <= value.keys(), "missing_fields", path,
            missing_fields=sorted(required - value.keys()))
    require(value.keys() <= required | optional, "unexpected_fields", path,
            unexpected_fields=sorted(value.keys() - required - optional))


def string(value: Any, path: str, *, empty: bool = False) -> None:
    require(isinstance(value, str), "expected_string", path)
    require(empty or bool(value.strip()), "empty_string", path)


def readable_id(value: Any, path: str) -> None:
    """Readable lowercase identifiers are preserved, not renamed or merged."""
    string(value, path)
    require(bool(READABLE_ID.fullmatch(value)), "invalid_readable_id", path)


def object_labels(value: Any, path: str = "$.objects") -> None:
    require(isinstance(value, dict), "expected_object_dictionary", path)
    for identifier, label in value.items():
        readable_id(identifier, f"{path}.{identifier}")
        string(label, f"{path}.{identifier}")


def issues(value: Any) -> list[str]:
    result = value.get("issues", [])
    require(isinstance(result, list), "expected_issues_array", "$.issues")
    for item in result:
        string(item, "$.issues[]")
    return result


def locate(text: str, quote: str, occurrence: Any, path: str) -> tuple[int, int]:
    """Resolve a 1-based exact occurrence without normalizing source characters."""
    string(quote, path)
    require(type(occurrence) is int and occurrence > 0, "invalid_occurrence", path)
    start = -1
    for _ in range(occurrence):
        start = text.find(quote, start + 1)
        require(start >= 0, "source_quote_not_found", path)
    return start, start + len(quote)
