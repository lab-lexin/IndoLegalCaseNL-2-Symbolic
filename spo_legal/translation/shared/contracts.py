"""Portable provider response schemas; local checks live in translation/checks."""

from __future__ import annotations

from typing import Any

from spo_legal.translation.checks.structure import ID_PATTERN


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
# Local checks enforce dictionary IDs, blank text and duplicate members.
TEXT = {"type": "string", "minLength": 1}
IDENTIFIER = {"type": "string", "minLength": 1, "pattern": ID_PATTERN}
LABELS = {"type": "object", "additionalProperties": TEXT}
TEXT_LIST = array(TEXT)


def unpacking_schema() -> dict[str, Any]:
    target = {"$ref": "#/$defs/target"}
    # Arity is supplied by the model. Code checks shape, not lexical connector rules.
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


