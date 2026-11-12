"""Apply reference repairs atomically, without giving the model a whole-core rewrite."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from spo_legal.representation.schema import core_sections, provider_schema, validate

REFERENCE_EDIT_FORMAT = "reference_edits_v1"
REFERENCE_ERRORS = {"undeclared_reference", "expected_statement_or_group_reference"}
EDIT_FIELDS = {
    "add_objects",
    "replace_statements",
    "replace_groups",
    "add_statements",
    "add_groups",
}


def reference_edit_scope(
    core: dict[str, Any], report: dict[str, Any]
) -> dict[str, Any]:
    """Derive editable records and addition locations from local validation errors."""
    flagged = {error["record_id"] for error in report["errors"] if "record_id" in error}
    scope: dict[str, Any] = {
        "editable_statement_ids": [],
        "editable_group_ids": [],
        "allowed_addition_section_ids": [],
    }
    for section in core_sections(core):
        affected = False
        for container, key in (
            ("statements", "editable_statement_ids"),
            ("groups", "editable_group_ids"),
        ):
            identifiers = [record["id"] for record in section[container]]
            editable = [
                identifier for identifier in identifiers if identifier in flagged
            ]
            scope[key].extend(editable)
            affected = affected or bool(editable)
        if affected:
            scope["allowed_addition_section_ids"].append(section.get("id"))
    return scope


def reference_edit_schema() -> dict[str, Any]:
    """The response contains edits; the SR schema still validates the assembled core."""
    properties = provider_schema()["properties"]
    result = {
        "type": "object",
        "required": [
            "add_objects",
            "replace_statements",
            "replace_groups",
            "add_statements",
            "add_groups",
        ],
        "additionalProperties": False,
        "properties": {"add_objects": properties["objects"]},
    }
    for container in ("statements", "groups"):
        record = properties[container]["items"]
        addition = deepcopy(record)
        addition["required"].append("section_id")
        addition["properties"]["section_id"] = {
            "anyOf": [{"type": "string"}, {"type": "null"}]
        }
        result["properties"]["replace_" + container] = {
            "type": "array",
            "items": record,
        }
        result["properties"]["add_" + container] = {
            "type": "array",
            "items": addition,
        }
    return result


def apply_reference_edits(
    previous: dict[str, Any], edits: Any, report: dict[str, Any]
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Reject an entire out-of-scope edit response before assembling a copy.

    This checks shape and editing authority. References and cycles are checked on
    the assembled SR by the caller; source support still needs semantic review.
    """
    errors: list[dict[str, Any]] = []

    def fail(path: str, code: str, **details: Any) -> None:
        errors.append({"path": path, "code": code, **details})

    def result(
        candidate: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any] | None, dict[str, Any]]:
        return candidate, {
            "valid": not errors,
            "edit_format": REFERENCE_EDIT_FORMAT,
            "errors": errors,
            "meaning_assessed": False,
        }

    current_report = validate(previous)
    if (
        not current_report["errors"]
        or any(
            error["code"] not in REFERENCE_ERRORS for error in current_report["errors"]
        )
        or current_report["errors"] != report.get("errors")
    ):
        fail("$", "invalid_reference_edit_context")
        return result()
    if not isinstance(edits, dict) or set(edits) != EDIT_FIELDS:
        fail("$", "expected_exact_edit_fields")
        return result()

    scope = reference_edit_scope(previous, current_report)
    existing_ids = set(previous["objects"]) | set(previous.get("coreference_groups", {}))
    for section in core_sections(previous):
        for container in ("statements", "groups"):
            existing_ids.update(record["id"] for record in section[container])
    addition_ids: set[str] = set()

    def register_addition(identifier: Any, path: str) -> None:
        if not isinstance(identifier, str) or not identifier.strip():
            return  # The record/label shape check supplies the detailed error.
        if identifier in existing_ids or identifier in addition_ids:
            fail(path, "addition_id_already_used", record_id=identifier)
        addition_ids.add(identifier)

    def check_shape(value: dict[str, Any], prefix: str, original: str) -> None:
        # Reuse the SR grammar; references may depend on other proposed additions.
        deferred = REFERENCE_ERRORS | {"cyclic_statement_or_group_reference"}
        for error in validate(value)["errors"]:
            if error["code"] not in deferred:
                errors.append(
                    {**error, "path": error["path"].replace(original, prefix, 1)}
                )

    objects = edits["add_objects"]
    check_shape(
        {"objects": objects, "statements": [], "groups": []},
        "$.add_objects",
        "$.objects",
    )
    if isinstance(objects, dict):
        for identifier in objects:
            register_addition(identifier, "$.add_objects")

    for operation in ("replace", "add"):
        for container in ("statements", "groups"):
            field = operation + "_" + container
            records = edits[field]
            if not isinstance(records, list):
                fail("$." + field, "expected_array")
                continue
            seen: set[str] = set()
            for index, record in enumerate(records):
                path = f"$.{field}[{index}]"
                if not isinstance(record, dict):
                    fail(path, "expected_object")
                    continue
                normalized = dict(record)
                if operation == "add":
                    section_id = normalized.pop("section_id", None)
                    if (
                        "section_id" not in record
                        or section_id not in scope["allowed_addition_section_ids"]
                    ):
                        fail(path + ".section_id", "addition_section_not_allowed")
                scratch = {"objects": {}, "statements": [], "groups": []}
                scratch[container] = [normalized]
                check_shape(scratch, path, f"$.{container}[0]")
                identifier = record.get("id")
                if not isinstance(identifier, str) or not identifier.strip():
                    continue
                if operation == "add":
                    register_addition(identifier, path + ".id")
                else:
                    key = "editable_" + (
                        "statement_ids" if container == "statements" else "group_ids"
                    )
                    if identifier not in scope[key]:
                        fail(path + ".id", "record_not_editable", record_id=identifier)
                    if identifier in seen:
                        fail(
                            path + ".id", "duplicate_replacement", record_id=identifier
                        )
                    seen.add(identifier)

    if errors:
        return result()

    candidate = deepcopy(previous)
    candidate["objects"].update(deepcopy(objects))
    for section in core_sections(candidate):
        for container in ("statements", "groups"):
            replacements = {
                record["id"]: record for record in edits["replace_" + container]
            }
            section[container] = [
                deepcopy(replacements.get(record["id"], record))
                for record in section[container]
            ]
            section[container].extend(
                deepcopy(
                    {key: value for key, value in record.items() if key != "section_id"}
                )
                for record in edits["add_" + container]
                if record["section_id"] == section.get("id")
            )
    return result(candidate)
