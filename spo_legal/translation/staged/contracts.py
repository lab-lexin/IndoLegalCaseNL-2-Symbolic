"""Small intermediate contracts and structural helpers, without meaning assessment."""

from __future__ import annotations

from typing import Any

from ...errors import InputError
from ...representation.schema import SECTION_SCHEMA_VERSION, provider_schema
from ..contracts import TranslationStageError

STAGED_VERSION = "0.8"
StagedTranslationError = TranslationStageError
STAGES = ("translation_references", "translation_decomposition", "translation_graph")
PROMPT_VERSIONS = dict.fromkeys(STAGES, "0.8")


class ContractError(InputError):
    """A safe category and JSON path retained in the stage validation report."""

    def __init__(self, code: str, path: str = "$"):
        super().__init__(code)
        self.path = path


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
    passage = obj({"id": TEXT, "text": TEXT}, ["id", "text"])
    antecedent = obj(
        {
            "passage_id": TEXT,
            "text": TEXT,
            "area": {"type": "string", "enum": ["passages", "context"]},
            "occurrence": {"type": "integer", "minimum": 1},
        },
        ["passage_id", "text"],
    )
    referent = {
        "anyOf": [
            obj(
                {"kind": {"type": "string", "enum": ["entity"]},
                 "label": TEXT, "antecedents": array(antecedent)},
                ["kind", "label"],
            ),
            obj(
                {"kind": {"type": "string", "enum": ["event", "claim"]},
                 "label": TEXT, "antecedents": {**array(antecedent), "minItems": 1}},
                ["kind", "label", "antecedents"],
            ),
        ]
    }
    return obj(
        {
            "referents": {"type": "object", "additionalProperties": referent},
            "passages": array(passage),
            "context": array(passage),
            "issues": TEXT_LIST,
        },
        ["referents", "passages"],
    )


def decomposition_schema() -> dict[str, Any]:
    fragment = obj(
        {
            "passage_id": TEXT,
            "text": TEXT,
            "occurrence": {"type": "integer", "minimum": 1},
        },
        ["passage_id", "text"],
    )
    argument = {
        "anyOf": [
            obj({"role": TEXT, "referent_id": TEXT}, ["role", "referent_id"]),
            obj({"role": TEXT, "unit_id": TEXT}, ["role", "unit_id"]),
        ]
    }
    unit = obj(
        {
            "id": TEXT,
            "source_fragments": array(fragment),
            "parent_id": NULLABLE_TEXT,
            "connector": TEXT,
            "predicate": NULLABLE_TEXT,
            "about": TEXT,
            "arguments": array(argument),
        },
        ["id", "source_fragments", "parent_id", "connector", "predicate"],
    )
    section = obj(
        {"id": TEXT, "heading": TEXT, "units": array(unit)},
        ["id", "heading", "units"],
    )
    occurrence = obj(
        {"id": TEXT, "unit_ids": TEXT_LIST, "referent_id": TEXT},
        ["id", "unit_ids"],
    )
    connection = obj(
        {"id": TEXT, "from": TEXT, "relation": TEXT, "to": TEXT, "cue": TEXT},
        ["id", "from", "relation", "to", "cue"],
    )
    return obj(
        {
            "sections": array(section),
            "shared_occurrences": array(occurrence),
            "connections": array(connection),
            "issues": TEXT_LIST,
        },
        ["sections", "shared_occurrences", "connections"],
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
            "connection_statements": ID_LISTS,
            "occurrence_objects": LABELS,
            "referent_bindings": LABELS,
            "issues": TEXT_LIST,
        },
        [
            "new_objects", "sections", "unit_statements",
            "connection_statements", "occurrence_objects", "referent_bindings",
        ],
    )
