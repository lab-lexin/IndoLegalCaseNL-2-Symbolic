"""Shared SR graph contract: exact fields, IDs, declarations, references and cycles.

``validate`` returns a report and never raises; it checks structure, not meaning.
"""

from __future__ import annotations

import copy
import math
from typing import Any

from spo_legal.errors import InputError
from spo_legal.representation.schema import (
    SECTION_SCHEMA_VERSIONS,
    representation_version,
)


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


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
