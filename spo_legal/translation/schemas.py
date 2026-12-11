"""Provider response schemas for every translation call, in one place.

Keep the provider grammar portable. DeepInfra rejects ``propertyNames``; negation
and uniqueness constraints also stay local instead of relying on its backend.
Dictionary IDs, blank text and duplicate members are enforced by ``checks/``.
"""

from __future__ import annotations

from typing import Any

from spo_legal.checks.fields import ID_PATTERN


def obj(properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }


def array(items: dict[str, Any]) -> dict[str, Any]:
    return {"type": "array", "items": items}


TEXT = {"type": "string", "minLength": 1}
IDENTIFIER = {"type": "string", "minLength": 1, "pattern": ID_PATTERN}
OBJECT_LABELS = {"type": "object", "additionalProperties": TEXT}
TEXT_LIST = array(TEXT)


# ----- entities and references -----------------------------------------------

def entities_schema() -> dict[str, Any]:
    return obj({"entities": OBJECT_LABELS, "issues": TEXT_LIST}, ["entities"])


def references_schema() -> dict[str, Any]:
    passage = obj({"id": TEXT, "text": TEXT}, ["id", "text"])
    return obj(
        {
            "passages": array(passage),
            "issues": TEXT_LIST,
        },
        ["passages"],
    )


def entities_and_references_schema() -> dict[str, Any]:
    # Entities first: the grammar enforces property order, and the a2 prompt's
    # examples list the entities before the passages that use their IDs.
    schema = references_schema()
    schema["properties"] = {"entities": OBJECT_LABELS, **schema["properties"]}
    schema["required"] = ["entities", *schema["required"]]
    return schema


# ----- division ---------------------------------------------------------------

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


# ----- unpacking --------------------------------------------------------------

def unpacking_schema(*, allow_pending: bool = False) -> dict[str, Any]:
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
    if allow_pending:
        schema["$defs"]["target"]["anyOf"].append(obj({"pending": IDENTIFIER}, ["pending"]))
    return schema


def draft_unpacking_schema() -> dict:
    schema = unpacking_schema(allow_pending=True)
    declaration = obj(
        {"unit_id": IDENTIFIER, "source_fragment": fragment_schema()},
        ["unit_id", "source_fragment"],
    )
    schema["properties"]["pending_targets"] = {
        "type": "object", "additionalProperties": declaration,
    }
    schema["required"].append("pending_targets")
    return schema


def expand_targets_schema() -> dict:
    schema = obj({
        "expansions": {"type": "object", "additionalProperties": {"$ref": "#/$defs/target"}},
        "issues": TEXT_LIST,
    }, ["expansions"])
    schema["$defs"] = unpacking_schema()["$defs"]
    return schema


# ----- labels -----------------------------------------------------------------

def labels_schema() -> dict[str, Any]:
    """The model labels pending IDs; code owns all SPO/group serialization."""
    return obj({"new_objects": OBJECT_LABELS, "issues": TEXT_LIST}, ["new_objects"])


def unpacking_with_labels_schema() -> dict[str, Any]:
    schema = unpacking_schema()
    schema["properties"]["new_objects"] = OBJECT_LABELS
    schema["required"].append("new_objects")
    return schema


def direct_trees_schema() -> dict:
    tree = unpacking_schema()
    section = obj({"id": TEXT, "trees": tree["properties"]["trees"]}, ["id", "trees"])
    schema = obj({"objects": OBJECT_LABELS, "sections": array(section), "issues": TEXT_LIST},
                 ["objects", "sections"])
    schema["$defs"] = tree["$defs"]
    return schema
