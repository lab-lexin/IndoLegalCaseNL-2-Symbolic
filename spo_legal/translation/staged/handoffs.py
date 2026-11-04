"""Validate each small handoff and derive inspection artifacts without semantic repair."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from .contracts import STAGES, issues, object_labels, readable_id, record, require, string
from .decomposition import inspect_decomposition, walk_units
from .graph import assemble_graph
from .references import resolve_references
from .scopes import section_layout
from .trees import declare_values, inspect_trees


def _skeleton(sections: list[dict]) -> dict:
    """Project inspection nodes into the existing span/section checker."""
    def project(unit: dict) -> dict:
        return {
            "id": unit["id"], "source_fragments": deepcopy(unit["source_fragments"]),
            "statements": [], "groups": [],
            "parts": [project(child) for child in unit.get("parts", [])],
        }

    return {"new_objects": {}, "sections": [
        {"id": section["id"], "units": [project(unit) for unit in section["units"]]}
        for section in sections
    ]}


def _inventory(output: Any, data: dict) -> tuple[dict, dict]:
    record(output, {"entities"}, {"issues"}, "$")
    object_labels(output["entities"], "$.entities")
    for identifier in output["entities"]:
        readable_id(identifier, f"$.entities.{identifier}")
    result = deepcopy(data)
    result["referents"] = deepcopy(output["entities"])
    result["issues"] = issues(output)
    return result, {}


def _references(output: Any, data: dict) -> tuple[dict, dict]:
    record(output, {"passages"}, {"issues"}, "$")
    resolved, audit = resolve_references(
        {**output, "referents": data["referents"]}, data,
    )
    # Original text remains inspection evidence, not another downstream model input.
    resolved["issues"] = [*data.get("issues", []), *issues(output)]
    # The next stage's input already saves the complete resolved handoff.
    return resolved, {"rewrite_audit.json": audit}


def _division(output: Any, data: dict) -> tuple[dict, dict]:
    record(output, {"sections"}, {"issues"}, "$")
    expected = section_layout(data)
    require(isinstance(output["sections"], list) and len(output["sections"]) == len(expected),
            "changed_section_count")
    sections = []
    for section_index, (section, prepared) in enumerate(zip(output["sections"], expected)):
        section_path = f"$.sections[{section_index}]"
        record(section, {"id", "descriptions"}, set(), section_path)
        require(section["id"] == prepared["id"], "changed_section_order_or_id",
                section_path + ".id", expected=prepared["id"])
        descriptions = section["descriptions"]
        require(isinstance(descriptions, list) and bool(descriptions),
                "empty_description_list", section_path + ".descriptions")
        units = []
        for index, description in enumerate(descriptions, 1):
            path = f"{section_path}.descriptions[{index - 1}]"
            record(description, {"description", "source_fragments"}, set(), path)
            string(description["description"], path + ".description")
            units.append({"id": f"d_{prepared['id']}_{index}",
                          "description": description["description"],
                          "source_fragments": deepcopy(description["source_fragments"])})
        sections.append({"id": prepared["id"], "units": units})
    inspection = inspect_decomposition(_skeleton(sections), data)
    require(not inspection["uncovered_fragments"], "description_source_gap", "$.sections",
            uncovered_fragments=inspection["uncovered_fragments"])
    ends: dict[str, int] = {}
    for unit_id, locations in inspection["source_locations"].items():
        for location in locations:
            identifier = location["passage_id"]
            require(location["start"] >= ends.get(identifier, 0), "overlapping_descriptions",
                    "$.sections", unit_id=unit_id, passage_id=identifier)
            ends[identifier] = location["end"]
    result = deepcopy(data)
    result["division"] = {"sections": sections}
    result["issues"] = [*data.get("issues", []), *issues(output)]
    trace = {key: inspection[key] for key in (
        "source_locations", "uncovered_fragments", "unknown_markers", "meaning_assessed",
    )}
    return result, {"source_links.json": trace, "descriptions.json": result["division"]}


def _unpacking(output: Any, data: dict) -> tuple[dict, dict]:
    inspection = inspect_trees(output, data)
    result = deepcopy(data)
    result["unpacking"] = deepcopy(output)
    result["pending_objects"] = inspection["pending_objects"]
    result["issues"] = [*data.get("issues", []), *issues(output)]
    return result, {"inspection.json": inspection}


def _encoding(output: Any, data: dict) -> tuple[dict, dict]:
    record(output, {"new_objects", "placements"}, {"issues"}, "$")
    encoded = _skeleton(data["division"]["sections"])
    object_labels(output["new_objects"], "$.new_objects")
    known_objects = set(data["referents"])
    require(not known_objects.intersection(output["new_objects"]), "redeclared_object")
    encoded["new_objects"] = deepcopy(output["new_objects"])
    nodes = {unit["id"]: unit for section in encoded["sections"]
             for unit in walk_units(section["units"])}
    require(isinstance(output["placements"], list), "expected_placements_array")
    seen = set()
    for index, placement in enumerate(output["placements"]):
        path = f"$.placements[{index}]"
        record(placement, {"unit_id", "statements", "groups"}, set(), path)
        identifier = placement["unit_id"]
        require(isinstance(identifier, str) and identifier in nodes,
                "unknown_placement_unit", path + ".unit_id", unit_id=identifier)
        require(identifier not in seen, "duplicate_placement_unit", path + ".unit_id", unit_id=identifier)
        seen.add(identifier)
        if data["unpacking"]["trees"][identifier] is None:
            require(placement["statements"] == [] and placement["groups"] == [],
                    "assertion_for_empty_tree", path, unit_id=identifier)
        nodes[identifier]["statements"] = deepcopy(placement["statements"])
        nodes[identifier]["groups"] = deepcopy(placement["groups"])
    require(seen == set(nodes), "missing_placement_unit", "$.placements",
            missing_ids=sorted(set(nodes) - seen))
    encoded["issues"] = [*data.get("issues", []), *issues(output)]
    # Check record shape before touching triples; the shared validator judges closure.
    inspection = inspect_decomposition(encoded, data)
    reserved = set(data["referents"]) | set(encoded["new_objects"])
    for unit in nodes.values():
        reserved.update(item["id"] for item in [*unit["statements"], *unit["groups"]])
    record_paths = {item["id"]: f"$.placements[{i}].statements[{j}]"
                    for i, placement in enumerate(output["placements"])
                    for j, item in enumerate(placement["statements"])}
    declarations = declare_values(encoded, reserved, record_paths)
    declaration_report = {"values": declarations, "identity_grouping": "deferred"}
    core, mappings = assemble_graph(encoded, data, inspection)
    report = deepcopy(mappings["final_structure"])
    artifacts = {"declarations.json": declaration_report}
    if not report["valid"]:
        report["errors"] = [{**error, "artifact": "candidate.json"} for error in report["errors"]]
        artifacts["candidate.json"] = core
    result = deepcopy(data)
    result["encoded"] = encoded
    result["encoding_inspection"] = inspection
    result["assembled"] = core
    result["assembly_mappings"] = mappings
    result["encoding_validation"] = report
    trace = {key: inspection[key] for key in ("unit_statements", "unit_groups", "unit_sections")}
    artifacts["source_links.json"] = trace
    # A complete final candidate goes to the shared controller for rejection or its
    # already-existing, explicitly enabled final-reference repair. No intermediate
    # semantic stage is allowed to consume a malformed tree.
    return result, artifacts


CONSUMERS = dict(zip(STAGES, (_inventory, _references, _division, _unpacking, _encoding)))


def advance(stage: str, output: Any, data: dict) -> tuple[dict, dict]:
    """Apply one stage's structural contract, including its reported uncertainties."""
    if isinstance(output, dict):
        issues(output)
    return CONSUMERS[stage](output, data)
