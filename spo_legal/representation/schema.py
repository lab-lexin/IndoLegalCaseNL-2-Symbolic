"""Structural checks for flat/sectioned cores and v0.3 identity clusters."""

from __future__ import annotations

import copy
import json
import math
from pathlib import Path
from typing import Any

from spo_legal.errors import InputError
from spo_legal.representation.identity import coreference_errors, coreference_schema

LEGACY_SCHEMA_VERSION = "0.1"
SECTION_SCHEMA_VERSION = "0.2"
COREFERENCE_SCHEMA_VERSION = "0.3"
SECTION_SCHEMA_VERSIONS = (SECTION_SCHEMA_VERSION, COREFERENCE_SCHEMA_VERSION)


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


def representation_version(value: Any) -> str | None:
    """Identify a candidate format without treating it as a valid representation."""
    if not isinstance(value, dict):
        return None
    if "sections" in value:
        return COREFERENCE_SCHEMA_VERSION if "coreference_groups" in value else SECTION_SCHEMA_VERSION
    if "statements" in value or "groups" in value:
        return LEGACY_SCHEMA_VERSION
    return None


def core_sections(value: dict[str, Any]) -> list[dict[str, Any]]:
    """Read a well-shaped core's containers without changing its serialization."""
    return value["sections"] if "sections" in value else [value]


def core_records(value: dict[str, Any], container: str) -> list[dict[str, Any]]:
    """Collect records for technical checks; the original sections remain intact."""
    return [record for section in core_sections(value) for record in section[container]]


def validate(value: Any, *, expected_version: str | None = None) -> dict[str, Any]:
    """Check supported formats and judgment-wide references, not source meaning."""
    errors: list[dict[str, Any]] = []
    version = representation_version(value)

    def fail(path: str, code: str, **details: Any) -> None:
        errors.append({"path": path, "code": code, **details})

    if not isinstance(value, dict):
        fail("$", "expected_object")
        return {"valid": False, "schema_version": version, "errors": errors}
    section_based = version in SECTION_SCHEMA_VERSIONS
    fields = (
        {"objects", "sections"}
        if section_based
        else {"objects", "statements", "groups"}
    )
    if version == COREFERENCE_SCHEMA_VERSION:
        fields.add("coreference_groups")
    if set(value) != fields:
        fail("$", "expected_exact_core_fields")
    if expected_version is not None and version != expected_version:
        fail(
            "$", "unexpected_schema_version", expected=expected_version, actual=version
        )
    objects = value.get("objects")
    if not isinstance(objects, dict):
        fail("$.objects", "expected_object")
        objects = {}

    collections = [("$", value)]
    section_count = 0
    section_ids: set[str] = set()
    if section_based:
        collections = []
        sections = value.get("sections")
        if not isinstance(sections, list) or not sections:
            fail("$.sections", "expected_nonempty_array")
        if isinstance(sections, list):
            section_count = len(sections)
            for index, section in enumerate(sections):
                path = f"$.sections[{index}]"
                if not isinstance(section, dict):
                    fail(path, "expected_object")
                    continue
                if set(section) != {"id", "heading", "statements", "groups"}:
                    fail(path, "expected_exact_section_fields")
                identifier = section.get("id")
                if not _nonempty(identifier):
                    fail(path + ".id", "expected_nonempty_id")
                elif identifier in section_ids:
                    fail(path + ".id", "duplicate_section_id")
                else:
                    section_ids.add(identifier)
                if not _nonempty(section.get("heading")):
                    fail(path + ".heading", "expected_nonempty_heading")
                collections.append((path, section))

    statements: list[tuple[str, Any]] = []
    groups: list[tuple[str, Any]] = []
    for path, collection in collections:
        for container, records in (("statements", statements), ("groups", groups)):
            items = collection.get(container)
            if not isinstance(items, list):
                fail(path + "." + container, "expected_array")
                continue
            records.extend(
                (f"{path}.{container}[{index}]", record)
                for index, record in enumerate(items)
            )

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
    for path, record in statements:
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
    for path, record in groups:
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

    if version == COREFERENCE_SCHEMA_VERSION:
        errors.extend(coreference_errors(
            value.get("coreference_groups"), objects, reserved_ids=ids | section_ids,
        ))

    for path, record in statements:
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
                        f"{path}.spo[{position}]",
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
    for path, record in groups:
        if not isinstance(record, dict) or not isinstance(record.get("members"), list):
            continue
        for member_index, member in enumerate(record["members"]):
            if not _nonempty(member):
                continue
            if member not in statement_ids | group_ids:
                fail(
                    f"{path}.members[{member_index}]",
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
    counts = {
        "objects": len(objects),
        "statements": len(statements),
        "groups": len(groups),
    }
    if section_based:
        counts["sections"] = section_count
    if version == COREFERENCE_SCHEMA_VERSION:
        clusters = value.get("coreference_groups")
        counts["coreference_groups"] = len(clusters) if isinstance(clusters, dict) else 0
    return {
        "valid": not errors,
        "schema_version": version,
        "errors": errors,
        "counts": counts,
        "meaning_assessed": False,
    }


def semantic_core(value: Any) -> dict[str, Any]:
    """Only an exact, valid core may enter the verbalizer; extras are rejected."""
    if not validate(value)["valid"]:
        raise InputError("invalid_representation")
    return copy.deepcopy(value)


def provider_schema(version: str = LEGACY_SCHEMA_VERSION) -> dict[str, Any]:
    """JSON Schema for constrained generation; references/cycles stay local checks."""
    if version not in (LEGACY_SCHEMA_VERSION, *SECTION_SCHEMA_VERSIONS):
        raise InputError("unsupported_schema_version")
    schema = {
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
    if version in SECTION_SCHEMA_VERSIONS:
        properties = schema["properties"]
        section_properties = {
            "id": {"type": "string", "minLength": 1},
            "heading": {"type": "string", "minLength": 1},
            "statements": properties.pop("statements"),
            "groups": properties.pop("groups"),
        }
        schema["required"] = ["objects", "sections"]
        properties["sections"] = {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["id", "heading", "statements", "groups"],
                "additionalProperties": False,
                "properties": section_properties,
            },
        }
    if version == COREFERENCE_SCHEMA_VERSION:
        schema["required"].append("coreference_groups")
        schema["properties"]["coreference_groups"] = coreference_schema()
    return schema
