"""Validate each small handoff and derive inspection artifacts without semantic repair."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from .contracts import STAGES, issues, object_labels, readable_id, record, require, string
from .decomposition import inspect_decomposition, walk_units
from .references import resolve_references
from .scopes import section_layout
from .trees import declare_values, inspect_trees


def _skeleton(sections: list[dict]) -> dict:
    """Project inspection nodes into the existing span/section checker."""
    def project(unit: dict) -> dict:
        return {
            "id": unit["id"], "source_fragments": deepcopy(unit["source_fragments"]),
            "statements": [], "groups": [],
            "parts": [project(child) for child in unit["parts"]],
        }

    return {"new_objects": {}, "sections": [
        {"id": section["id"], "units": [project(unit) for unit in section["units"]]}
        for section in sections
    ]}


def _inventory(output: Any, data: dict) -> tuple[dict, dict]:
    record(output, {"entities"}, {"issues"}, "$")
    object_labels(output["entities"], "$.entities")
    for identifier in output["entities"]:
        readable_id(identifier, "$.entities")
    result = deepcopy(data)
    result["referents"] = {
        identifier: {"kind": "entity", "label": label}
        for identifier, label in output["entities"].items()
    }
    result["issues"] = issues(output)
    return result, {}


def _references(output: Any, data: dict) -> tuple[dict, dict]:
    record(output, {"passages"}, {"issues"}, "$")
    resolved, audit = resolve_references(
        {**output, "referents": data["referents"]}, data,
    )
    # Original text remains inspection evidence, not another downstream model input.
    resolved["issues"] = [*data.get("issues", []), *issues(output)]
    return resolved, {"resolved.json": resolved, "rewrite_audit.json": audit}


def _division(output: Any, data: dict) -> tuple[dict, dict]:
    record(output, {"sections"}, {"issues"}, "$")
    expected = section_layout(data)
    require(isinstance(output["sections"], list) and len(output["sections"]) == len(expected),
            "changed_section_count")
    sections = []
    for section, prepared in zip(output["sections"], expected):
        record(section, {"id", "descriptions"}, set(), "$.sections[]")
        require(section["id"] == prepared["id"], "changed_section_order_or_id")
        descriptions = section["descriptions"]
        require(isinstance(descriptions, list) and bool(descriptions), "empty_description_list")
        units = []
        for index, description in enumerate(descriptions, 1):
            record(description, {"description", "source_fragments"}, set(), "$.descriptions[]")
            string(description["description"], "$.descriptions[].description")
            units.append({"id": f"d_{prepared['id']}_{index}",
                          "description": description["description"],
                          "source_fragments": deepcopy(description["source_fragments"]),
                          "parts": []})
        sections.append({"id": prepared["id"], "units": units})
    inspection = inspect_decomposition(_skeleton(sections), data)
    require(not inspection["uncovered_fragments"], "description_source_gap")
    ends: dict[str, int] = {}
    for locations in inspection["source_locations"].values():
        for location in locations:
            identifier = location["passage_id"]
            require(location["start"] >= ends.get(identifier, 0), "overlapping_descriptions")
            ends[identifier] = location["end"]
    result = deepcopy(data)
    result["division"] = {"sections": sections}
    result["issues"] = [*data.get("issues", []), *issues(output)]
    return result, {"source_links.json": inspection, "tree.json": result["division"]}


def _unpacking(output: Any, data: dict) -> tuple[dict, dict]:
    inspection = inspect_trees(output, data)
    result = deepcopy(data)
    result['unpacking'] = deepcopy(output)
    result['tree_objects'] = inspection['objects']
    result['issues'] = [*data.get('issues', []), *issues(output)]
    return result, {'source_links.json': inspection, 'tree.json': output}


def _encoding(output: Any, data: dict) -> tuple[dict, dict]:
    record(output, {"new_objects", "placements"}, {"issues"}, "$")
    encoded = _skeleton(data["division"]["sections"])
    object_labels(output["new_objects"], "$.new_objects")
    known_objects = set(data["referents"]) | set(data["tree_objects"])
    require(not known_objects.intersection(output["new_objects"]), "redeclared_object")
    encoded["new_objects"] = {**deepcopy(data["tree_objects"]), **deepcopy(output["new_objects"])}
    nodes = {unit["id"]: unit for section in encoded["sections"]
             for unit in walk_units(section["units"])}
    require(isinstance(output["placements"], list), "expected_placements_array")
    seen = set()
    for placement in output["placements"]:
        record(placement, {"unit_id", "statements", "groups"}, set(), "$.placements[]")
        identifier = placement["unit_id"]
        require(isinstance(identifier, str) and identifier in nodes, "unknown_placement_unit")
        require(identifier not in seen, "duplicate_placement_unit")
        seen.add(identifier)
        nodes[identifier]["statements"] = deepcopy(placement["statements"])
        nodes[identifier]["groups"] = deepcopy(placement["groups"])
    require(seen == set(nodes), "missing_placement_unit")
    encoded["issues"] = [*data.get("issues", []), *issues(output)]
    # Check record shape before touching triples; the shared validator judges closure.
    inspection = inspect_decomposition(encoded, data)
    reserved = set(data["referents"]) | set(encoded["new_objects"])
    for unit in nodes.values():
        reserved.update(item["id"] for item in [*unit["statements"], *unit["groups"]])
    declarations = declare_values(encoded, reserved)
    result = deepcopy(data)
    result["encoded"] = encoded
    result["encoding_inspection"] = inspection
    return result, {"source_links.json": inspection, "tree.json": encoded,
                    "declarations.json": {"values": declarations, "identity_grouping": "deferred"}}


CONSUMERS = dict(zip(STAGES, (_inventory, _references, _division, _unpacking, _encoding)))


def advance(stage: str, output: Any, data: dict) -> tuple[dict, dict]:
    """Apply one stage's structural contract, including its reported uncertainties."""
    if isinstance(output, dict):
        issues(output)
    return CONSUMERS[stage](output, data)
