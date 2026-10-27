"""Small intermediate contracts and structural helpers, without meaning assessment."""

from __future__ import annotations

from typing import Any

from ...errors import InputError
from ...schema import SECTION_SCHEMA_VERSION, provider_schema

STAGED_VERSION = "0.1"
STAGES = ("translation_references", "translation_decomposition", "translation_graph")


class ContractError(InputError):
    """A safe category and JSON path retained in the stage validation report."""

    def __init__(self, code: str, path: str = "$"):
        super().__init__(code)
        self.path = path


class StagedTranslationError(InputError):
    """Keep a failed internal stage identifiable to the outer run controller."""

    def __init__(self, stage: str, code: str):
        super().__init__(code)
        self.stage = stage


def require(condition: bool, code: str, path: str = "$") -> None:
    if not condition:
        raise ContractError(code, path)


def record(value: Any, required: set[str], optional: set[str], path: str) -> None:
    require(isinstance(value, dict), "expected_object", path)
    require(required <= value.keys(), "missing_fields", path)
    require(value.keys() <= required | optional, "unexpected_fields", path)


def string(value: Any, path: str, *, empty: bool = False) -> None:
    require(isinstance(value, str), "expected_string", path)
    require(empty or bool(value.strip()), "empty_string", path)


def object_labels(value: Any, path: str = "$.objects") -> None:
    require(isinstance(value, dict), "expected_object_dictionary", path)
    for identifier, label in value.items():
        string(identifier, path)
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


def obj(properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }


def array(items: dict[str, Any]) -> dict[str, Any]:
    return {"type": "array", "items": items}


TEXT = {"type": "string"}
NULLABLE_TEXT = {"anyOf": [TEXT, {"type": "null"}]}
LABELS = {"type": "object", "additionalProperties": TEXT}
TEXT_LIST = array(TEXT)
ID_LISTS = {"type": "object", "additionalProperties": TEXT_LIST}


def reference_schema() -> dict[str, Any]:
    resolution = obj(
        {
            "area": {"type": "string", "enum": ["passages", "context"]},
            "passage_id": TEXT,
            "source_text": TEXT,
            "occurrence": {"type": "integer", "minimum": 1},
            "operation": {
                "type": "string",
                "enum": ["replace_mention", "resolve_suffix_nya"],
            },
            "referent_id": TEXT,
        },
        ["passage_id", "source_text", "occurrence", "operation", "referent_id"],
    )
    return obj(
        {"objects": LABELS, "resolutions": array(resolution), "issues": TEXT_LIST},
        ["objects", "resolutions"],
    )


def decomposition_schema() -> dict[str, Any]:
    argument = obj(
        {"role": TEXT, "referent_id": TEXT}, ["role", "referent_id"]
    )
    unit = obj(
        {
            "id": TEXT,
            "text": TEXT,
            "passage_id": TEXT,
            "occurrence": {"type": "integer", "minimum": 1},
            "source": {"type": "string", "enum": ["original", "resolved"]},
            "parent_id": NULLABLE_TEXT,
            "connector": TEXT,
            "about": TEXT,
            "arguments": array(argument),
        },
        ["id", "text", "passage_id", "parent_id", "connector"],
    )
    section = obj(
        {"id": TEXT, "heading": TEXT, "units": array(unit)},
        ["id", "heading", "units"],
    )
    occurrence = obj({"id": TEXT, "unit_ids": TEXT_LIST}, ["id", "unit_ids"])
    return obj(
        {
            "sections": array(section),
            "shared_occurrences": array(occurrence),
            "issues": TEXT_LIST,
        },
        ["sections", "shared_occurrences"],
    )


def graph_schema() -> dict[str, Any]:
    core_section = provider_schema(SECTION_SCHEMA_VERSION)["properties"]["sections"][
        "items"
    ]
    properties = core_section["properties"]
    section = obj(
        {key: properties[key] for key in ("id", "statements", "groups")},
        ["id", "statements", "groups"],
    )
    return obj(
        {
            "new_objects": LABELS,
            "sections": array(section),
            "unit_statements": ID_LISTS,
            "occurrence_objects": LABELS,
            "issues": TEXT_LIST,
        },
        ["new_objects", "sections", "unit_statements", "occurrence_objects"],
    )
