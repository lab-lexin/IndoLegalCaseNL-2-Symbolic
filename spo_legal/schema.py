"""Strict, provisional v0.1 structural checks; these do not assess meaning."""

from __future__ import annotations

import copy
import json
import math
from pathlib import Path
from typing import Any


class InputError(ValueError):
    """A safe category, without source content or credentials in the message."""


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise InputError("duplicate_json_key")
        result[key] = value
    return result


def parse_json(text: str) -> Any:
    try:
        return json.loads(text, object_pairs_hook=_unique_pairs)
    except InputError:
        raise
    except (ValueError, TypeError, RecursionError):
        raise InputError("invalid_json") from None


def read_json(path: Path) -> Any:
    try:
        return parse_json(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError):
        raise InputError("input_file_unavailable") from None


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate(value: Any) -> dict[str, Any]:
    """Check the v0.1 shape and dependency graph without judging legal meaning."""
    errors: list[dict[str, Any]] = []

    def fail(path: str, code: str, **details: Any) -> None:
        errors.append({"path": path, "code": code, **details})

    if not isinstance(value, dict):
        fail("$", "expected_object")
        return {"valid": False, "schema_version": "0.1", "errors": errors}
    if set(value) != {"objects", "statements", "groups"}:
        fail("$", "expected_exact_core_fields")
    objects = value.get("objects")
    statements = value.get("statements")
    groups = value.get("groups")
    if not isinstance(objects, dict):
        fail("$.objects", "expected_object")
        objects = {}
    if not isinstance(statements, list):
        fail("$.statements", "expected_array")
        statements = []
    if not isinstance(groups, list):
        fail("$.groups", "expected_array")
        groups = []

    ids: set[str] = set()
    statement_ids: set[str] = set()
    group_ids: set[str] = set()
    graph: dict[str, list[str]] = {}

    def register(identifier: Any, path: str) -> bool:
        if not _nonempty(identifier):
            fail(path, "expected_nonempty_id")
            return False
        if identifier in ids:
            fail(path, "duplicate_id")
            return False
        ids.add(identifier)
        return True

    for identifier, label in objects.items():
        register(identifier, "$.objects")
        if not _nonempty(label):
            fail("$.objects", "expected_nonempty_label")
    for index, record in enumerate(statements):
        path = f"$.statements[{index}]"
        if not isinstance(record, dict):
            fail(path, "expected_object")
            continue
        if set(record) != {"id", "spo"}:
            fail(path, "expected_exact_statement_fields")
        identifier = record.get("id")
        if register(identifier, path + ".id"):
            statement_ids.add(identifier)
            graph[identifier] = []
        triple = record.get("spo")
        if not isinstance(triple, list) or len(triple) != 3:
            fail(path + ".spo", "expected_three_item_array")
            continue
        subject, relation, target = triple
        if not _nonempty(subject):
            fail(path + ".spo[0]", "expected_id")
        if not _nonempty(relation):
            fail(path + ".spo[1]", "expected_nonempty_relation")
        if target is not None and not isinstance(target, str):
            if type(target) not in (int, float):
                fail(path + ".spo[2]", "expected_id_number_or_null")
            elif isinstance(target, float) and not math.isfinite(target):
                fail(path + ".spo[2]", "nonfinite_number")
        elif isinstance(target, str) and not _nonempty(target):
            fail(path + ".spo[2]", "expected_id")
    for index, record in enumerate(groups):
        path = f"$.groups[{index}]"
        if not isinstance(record, dict):
            fail(path, "expected_object")
            continue
        if set(record) != {"id", "operator", "members"}:
            fail(path, "expected_exact_group_fields")
        identifier = record.get("id")
        if register(identifier, path + ".id"):
            group_ids.add(identifier)
            graph[identifier] = []
        if record.get("operator") not in ("AND", "OR"):
            fail(path + ".operator", "expected_AND_or_OR")
        members = record.get("members")
        if not isinstance(members, list) or not members:
            fail(path + ".members", "expected_nonempty_array")
        elif any(not _nonempty(member) for member in members):
            fail(path + ".members", "expected_ids")
        elif len(set(members)) != len(members):
            fail(path + ".members", "duplicate_member")

    for index, record in enumerate(statements):
        if not isinstance(record, dict):
            continue
        triple = record.get("spo")
        if not isinstance(triple, list) or len(triple) != 3:
            continue
        for position in (0, 2):
            reference = triple[position]
            if isinstance(reference, str) and _nonempty(reference):
                if reference not in ids:
                    fail(
                        f"$.statements[{index}].spo[{position}]",
                        "undeclared_reference",
                        record_id=record.get("id"),
                        reference=reference,
                        expected="declared_id",
                    )
                elif (
                    _nonempty(record.get("id"))
                    and record["id"] in graph
                    and reference in graph
                ):
                    graph[record["id"]].append(reference)
    for index, record in enumerate(groups):
        if not isinstance(record, dict) or not isinstance(record.get("members"), list):
            continue
        for member_index, member in enumerate(record["members"]):
            if not _nonempty(member):
                continue
            if member not in statement_ids | group_ids:
                fail(
                    f"$.groups[{index}].members[{member_index}]",
                    "expected_statement_or_group_reference",
                    record_id=record.get("id"),
                    reference=member,
                    expected="statement_or_group_id",
                )
            elif _nonempty(record.get("id")) and record["id"] in graph:
                graph[record["id"]].append(member)

    # Iterative DFS avoids recursion limits for otherwise valid long graphs.
    state: dict[str, int] = {}
    cycle = False
    for start in graph:
        if state.get(start):
            continue
        stack: list[tuple[str, bool]] = [(start, False)]
        while stack:
            node, leaving = stack.pop()
            if leaving:
                state[node] = 2
                continue
            if state.get(node) == 1:
                cycle = True
                break
            if state.get(node) == 2:
                continue
            state[node] = 1
            stack.append((node, True))
            stack.extend((child, False) for child in reversed(graph[node]))
        if cycle:
            fail("$", "cyclic_statement_or_group_reference")
            break
    return {
        "valid": not errors,
        "schema_version": "0.1",
        "errors": errors,
        "counts": {
            "objects": len(objects),
            "statements": len(statements),
            "groups": len(groups),
        },
        "meaning_assessed": False,
    }


def semantic_core(value: Any) -> dict[str, Any]:
    """Only an exact, valid core may enter the verbalizer; extras are rejected."""
    if not validate(value)["valid"]:
        raise InputError("invalid_representation")
    return copy.deepcopy(value)


def provider_schema() -> dict[str, Any]:
    """JSON Schema for constrained generation; references/cycles stay local checks."""
    return {
        "type": "object",
        "required": ["objects", "statements", "groups"],
        "additionalProperties": False,
        "properties": {
            "objects": {"type": "object", "additionalProperties": {"type": "string"}},
            "statements": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["id", "spo"],
                    "additionalProperties": False,
                    "properties": {
                        "id": {"type": "string"},
                        "spo": {
                            "type": "array",
                            "minItems": 3,
                            "maxItems": 3,
                            "prefixItems": [
                                {"type": "string"},
                                {"type": "string"},
                                {
                                    "anyOf": [
                                        {"type": "string"},
                                        {"type": "number"},
                                        {"type": "null"},
                                    ]
                                },
                            ],
                        },
                    },
                },
            },
            "groups": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["id", "operator", "members"],
                    "additionalProperties": False,
                    "properties": {
                        "id": {"type": "string"},
                        "operator": {"type": "string", "enum": ["AND", "OR"]},
                        "members": {
                            "type": "array",
                            "minItems": 1,
                            "items": {"type": "string"},
                        },
                    },
                },
            },
        },
    }
