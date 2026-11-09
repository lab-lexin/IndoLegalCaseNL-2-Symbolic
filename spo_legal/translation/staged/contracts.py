"""Small intermediate contracts and structural helpers, without meaning assessment."""

from __future__ import annotations

import re
from typing import Any

from ...errors import InputError
from ..contracts import TranslationStageError

STAGED_VERSION = "0.18"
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
ID_PATTERN = r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$"
READABLE_ID = re.compile(ID_PATTERN)
# These standalone links require an endpoint. This is not a complete Indonesian
# connective inventory, nor a classifier of their meaning/attachment.
LINK_WORDS = (
    "untuk", "karena", "sebab", "sehingga", "lalu", "kemudian", "selanjutnya",
    "sebelum", "sesudah", "setelah", "dan", "atau", "ke", "dari", "kepada",
    "oleh", "berdasarkan", "sebagai", "terhadap", "mengenai", "di", "dengan",
)
LINK_PATTERN = r"^\s*(?:" + "|".join(
    "".join(f"[{letter.lower()}{letter.upper()}]" for letter in word)
    for word in LINK_WORDS
) + r")\s*$"
RELATIONAL_LINK = re.compile(LINK_PATTERN)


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


def requires_target(predicate: str) -> bool:
    return RELATIONAL_LINK.search(predicate) is not None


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


def obj(properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }


def array(items: dict[str, Any]) -> dict[str, Any]:
    return {"type": "array", "items": items}


# Keep the provider grammar portable. DeepInfra rejects propertyNames; negation
# and uniqueness constraints also remain local instead of relying on its backend.
# Local checks enforce dictionary IDs, blank text, duplicate members and link arity.
TEXT = {"type": "string", "minLength": 1}
IDENTIFIER = {"type": "string", "minLength": 1, "pattern": ID_PATTERN}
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
    fragments = {**array(fragment_schema()), "minItems": 1}
    description = obj({"description": TEXT, "source_fragments": fragments},
                      ["description", "source_fragments"])
    section = obj({"id": TEXT, "descriptions": {**array(description), "minItems": 1}},
                  ["id", "descriptions"])
    return obj({"sections": {**array(section), "minItems": 1}, "issues": TEXT_LIST}, ["sections"])


def unpacking_schema() -> dict[str, Any]:
    target = {"$ref": "#/$defs/target"}
    # Null is structurally available for unary predicates; local validation rejects
    # it for known relational connectors. Do not send unsupported schema negation.
    edge = {"type": "array", "minItems": 2, "maxItems": 2, "prefixItems": [
        TEXT, {"anyOf": [target, {"type": "null"}]},
    ]}
    node = obj({"id": IDENTIFIER, "note": TEXT, "edges": array(edge)}, ["id", "edges"])
    content = {"$ref": "#/$defs/content"}
    conjunctions = [
        obj({operator: {"type": "array", "items": content, "minItems": 2}}, [operator])
        for operator in ("and", "or")
    ]
    schema = obj({
        "trees": {"type": "object", "additionalProperties": {
            "anyOf": [{"$ref": "#/$defs/node"}, *conjunctions, {"type": "null"}]}},
        "issues": TEXT_LIST,
    }, ["trees"])
    schema["$defs"] = {
        "node": node,
        "content": {"anyOf": [
            {"$ref": "#/$defs/node"}, *conjunctions,
            obj({"ref": IDENTIFIER}, ["ref"]),
        ]},
        "target": {"anyOf": [IDENTIFIER, {"$ref": "#/$defs/node"},
                             obj({"value": TEXT}, ["value"]),
                             obj({"and": {**array(target), "minItems": 2}}, ["and"]),
                             obj({"or": {**array(target), "minItems": 2}}, ["or"])]},
    }
    return schema


def encoding_schema() -> dict[str, Any]:
    """The model labels pending IDs; code owns all SPO/group serialization."""
    return obj({"new_objects": LABELS, "issues": TEXT_LIST}, ["new_objects"])


