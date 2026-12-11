"""SR formats: versions, JSON parsing, container access and the provider schema.

The structural validator lives in ``checks/final_sr/structure.py``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from spo_legal.errors import InputError

LEGACY_SCHEMA_VERSION = "0.1"
SECTION_SCHEMA_VERSION = "0.2"
# 0.3 (identity clusters) was retired on 22 November 2026: see deprecated/legacy_retire_20261122.
SECTION_SCHEMA_VERSIONS = (SECTION_SCHEMA_VERSION,)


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


def representation_version(value: Any) -> str | None:
    """Identify a candidate format without treating it as a valid representation."""
    if not isinstance(value, dict):
        return None
    if "sections" in value:
        return SECTION_SCHEMA_VERSION
    if "statements" in value or "groups" in value:
        return LEGACY_SCHEMA_VERSION
    return None


def core_sections(value: dict[str, Any]) -> list[dict[str, Any]]:
    """Read a well-shaped core's containers without changing its serialization."""
    return value["sections"] if "sections" in value else [value]


def core_records(value: dict[str, Any], container: str) -> list[dict[str, Any]]:
    """Collect records for technical checks; the original sections remain intact."""
    return [record for section in core_sections(value) for record in section[container]]


def provider_schema(version: str = SECTION_SCHEMA_VERSION) -> dict[str, Any]:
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
    return schema
