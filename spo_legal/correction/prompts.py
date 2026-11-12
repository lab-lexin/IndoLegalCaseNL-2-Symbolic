"""Compile restricted repair instructions and selected source data."""

from __future__ import annotations

from typing import Any

from spo_legal.errors import InputError
from spo_legal.packets import translator_input
from spo_legal.prompts.common import CompiledPrompt, json_block, load_template
from spo_legal.representation.schema import (
    LEGACY_SCHEMA_VERSION,
    SECTION_SCHEMA_VERSIONS,
    core_records,
    core_sections,
    parse_json,
    representation_version,
)
from spo_legal.correction.edits import (
    REFERENCE_EDIT_FORMAT,
    reference_edit_schema,
    reference_edit_scope,
)

REFERENCE_CORRECTION_PROMPT_VERSION = "0.8"


def compile_reference_correction(
    packet: Any, original_raw: str, report: dict[str, Any]
) -> CompiledPrompt:
    """Request restricted edits against the current SR and freshly computed errors."""
    selected = translator_input(packet)
    current = parse_json(original_raw)
    version = representation_version(current)
    if version not in (LEGACY_SCHEMA_VERSION, *SECTION_SCHEMA_VERSIONS):
        raise InputError("invalid_representation")
    inventory = {
        "schema_version": version,
        "objects": current.get("objects", {}),
        "coreference_groups": current.get("coreference_groups", {}),
        "statement_ids": [item["id"] for item in core_records(current, "statements")],
        "group_ids": [item["id"] for item in core_records(current, "groups")],
        "editable_statement_or_group_ids": sorted(
            {error["record_id"] for error in report["errors"] if "record_id" in error}
        ),
        **reference_edit_scope(current, report),
    }
    if version in SECTION_SCHEMA_VERSIONS:
        inventory["sections"] = [
            {
                "id": section["id"],
                "heading": section["heading"],
                "statement_ids": [item["id"] for item in section["statements"]],
                "group_ids": [item["id"] for item in section["groups"]],
            }
            for section in core_sections(current)
        ]
    # Edits target the current core's format, independent of translation defaults.
    instructions, template_hash = load_template(__package__, "reference_correction.md")
    payload = (
        "# Selected source packet\n\n"
        + json_block(selected)
        + "\n\n# Current representation (data)\n\n"
        + json_block(current)
        + "\n\n# Declared IDs and editable records\n\n"
        + json_block(inventory)
        + "\n\n# Local validation errors\n\n"
        + json_block(report["errors"])
        + "\n"
    )
    return CompiledPrompt(
        instructions,
        payload,
        REFERENCE_CORRECTION_PROMPT_VERSION,
        template_hash,
        schema_version=version,
        response_schema=reference_edit_schema(),
        response_contract=REFERENCE_EDIT_FORMAT,
    )
