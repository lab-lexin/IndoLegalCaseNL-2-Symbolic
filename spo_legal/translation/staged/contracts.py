"""Small intermediate contracts and structural helpers, without meaning assessment."""

from __future__ import annotations

import re
from typing import Any

from ...errors import InputError
from ...representation.schema import SECTION_SCHEMA_VERSION, provider_schema
from ..contracts import TranslationStageError

STAGED_VERSION = "0.15"
StagedTranslationError = TranslationStageError
STAGES = (
    "translation_entities",
    "translation_references",
    "translation_division",
    "translation_unpacking",
    "translation_encoding",
)
ASSEMBLY_STAGE = "translation_assembly"
PROMPT_VERSIONS = dict.fromkeys(STAGES, STAGED_VERSION)
READABLE_ID = re.compile(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*\Z")


class ContractError(InputError):
    """A safe category and JSON path retained in the stage validation report."""

    def __init__(self, code: str, path: str = "$", *, details: dict | None = None):
        super().__init__(code)
        self.path = path
        self.errors = [{"path": path, "code": code, **(details or {})}]


def require(condition: bool, code: str, path: str = "$", **details: Any) -> None:
    if not condition:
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
LABELS = {"type": "object", "additionalProperties": TEXT}
TEXT_LIST = array(TEXT)


def reference_schema() -> dict[str, Any]:
    passage = obj({"id": TEXT, "text": TEXT}, ["id", "text"])
    return obj(
        {
            "passages": array(passage),
            "issues": TEXT_LIST,
        },
        ["passages"],
    )


def entity_schema() -> dict[str, Any]:
    return obj({"entities": LABELS, "issues": TEXT_LIST}, ["entities"])


def fragment_schema() -> dict[str, Any]:
    return obj({"passage_id": TEXT, "text": TEXT,
                "occurrence": {"type": "integer", "minimum": 1}},
               ["passage_id", "text"])


def division_schema() -> dict[str, Any]:
    description = obj({"description": TEXT, "source_fragments": array(fragment_schema())},
                      ["description", "source_fragments"])
    section = obj({"id": TEXT, "descriptions": array(description)}, ["id", "descriptions"])
    return obj({"sections": array(section), "issues": TEXT_LIST}, ["sections"])


def unpacking_schema() -> dict[str, Any]:
    target = {"$ref": "#/$defs/target"}
    edge = {"type": "array", "minItems": 2, "maxItems": 2,
            "prefixItems": [TEXT, target]}
    node = obj({"id": TEXT, "note": TEXT, "edges": array(edge)}, ["id", "edges"])
    schema = obj({
        "trees": {"type": "object", "additionalProperties": {
            "anyOf": [{"$ref": "#/$defs/node"}, {"type": "null"}]}},
        "issues": TEXT_LIST,
    }, ["trees"])
    schema["$defs"] = {
        "node": node,
        "target": {"anyOf": [TEXT, {"type": "null"}, {"$ref": "#/$defs/node"},
                             obj({"value": TEXT}, ["value"]),
                             obj({"and": array(target)}, ["and"]),
                             obj({"or": array(target)}, ["or"])]},
    }
    return schema


def encoding_schema() -> dict[str, Any]:
    core = provider_schema(SECTION_SCHEMA_VERSION)["properties"]["sections"]["items"]
    records = core["properties"]
    target = records["statements"]["items"]["properties"]["spo"]["prefixItems"][2]
    target["anyOf"].append(obj({"value": TEXT}, ["value"]))
    placement = obj({"unit_id": TEXT, "statements": records["statements"],
                     "groups": records["groups"]}, ["unit_id", "statements", "groups"])
    return obj({"new_objects": LABELS, "placements": array(placement),
                "issues": TEXT_LIST}, ["new_objects", "placements"])


