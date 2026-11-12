"""Consume the five model responses; checks sit beside each state transition."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from spo_legal.translation.checks.structure import (
    audit_check, issues, object_labels, record, require, string,
)
from spo_legal.translation.checks.source import audit_description_sources
from spo_legal.translation.checks.trees import inspect_trees
from spo_legal.translation.compiler import finish_tree_translation
from spo_legal.translation.shared.prepared import section_layout
from spo_legal.translation.staged.references import consume_resolved_passages


def collect_entities(output: Any, data: dict) -> tuple[dict, dict]:
    """Accept the flat entity registry; this does not verify identity or coverage."""
    record(output, {"entities"}, {"issues"}, "$")
    object_labels(output["entities"], "$.entities")
    result = deepcopy(data)
    result.update(referents=deepcopy(output["entities"]), issues=issues(output))
    return result, {}


def resolve_entity_references(output: Any, data: dict) -> tuple[dict, dict]:
    """Retain the model rewrite and its mechanical edit audit."""
    record(output, {"passages"}, {"issues"}, "$")
    resolved, audit = consume_resolved_passages({**output, "referents": data["referents"]}, data)
    resolved["issues"] = [*data.get("issues", []), *issues(output)]
    return resolved, {"rewrite_audit.json": audit}


def divide_reasoning(output: Any, data: dict) -> tuple[dict, dict]:
    """Keep fixed section ownership and audit source citations once."""
    record(output, {"sections"}, {"issues"}, "$")
    expected = section_layout(data)
    require(isinstance(output["sections"], list) and len(output["sections"]) == len(expected),
            "changed_section_count", "$.sections")
    sections = []
    for section_index, (section, fixed) in enumerate(zip(output["sections"], expected)):
        path = f"$.sections[{section_index}]"
        record(section, {"id", "descriptions"}, set(), path)
        require(section["id"] == fixed["id"], "changed_section_order_or_id",
                path + ".id", expected=fixed["id"])
        descriptions = section["descriptions"]
        require(isinstance(descriptions, list) and bool(descriptions),
                "empty_description_list", path + ".descriptions")
        units = []
        for index, description in enumerate(descriptions, 1):
            where = f"{path}.descriptions[{index - 1}]"
            record(description, {"description"}, {"source_fragments"}, where)
            string(description["description"], where + ".description")
            audit_check("source_fragments" in description, "missing_fields", where,
                        missing_fields=["source_fragments"])
            units.append({"id": f"d_{fixed['id']}_{index}",
                          "description": description["description"],
                          "source_fragments": deepcopy(description.get("source_fragments"))})
        sections.append({"id": fixed["id"], "units": units})
    audit = audit_description_sources(sections, data)
    result = deepcopy(data)
    result.update(division={"sections": sections}, source_audit=audit,
                  unresolved_source_units=audit["unresolved_source_units"],
                  issues=[*data.get("issues", []), *issues(output)])
    return result, {"source_links.json": audit, "descriptions.json": result["division"]}


def unpack_descriptions(output: Any, data: dict) -> tuple[dict, dict]:
    """Check new trees against fixed roots; reuse the existing source audit."""
    owners = {unit["id"]: section["id"] for section in data["division"]["sections"]
              for unit in section["units"]}
    inspection = inspect_trees(output, root_sections=owners, objects=data["referents"],
                               source_audit=data["source_audit"])
    result = deepcopy(data)
    result.update(unpacking=deepcopy(output), pending_objects=inspection["pending_objects"],
                  issues=[*data.get("issues", []), *issues(output)])
    return result, {"inspection.json": inspection}


def label_pending_objects(output: Any, data: dict) -> tuple[dict, dict]:
    """Accept exactly pending labels, then let code compile every SPO and group."""
    record(output, {"new_objects"}, {"issues"}, "$")
    object_labels(output["new_objects"], "$.new_objects")
    known, new = data["referents"], output["new_objects"]
    require(not known.keys() & new.keys(), "redeclared_object")
    pending = set(data["pending_objects"])
    audit_check(set(new) == pending, "changed_pending_object_ids", "$.new_objects",
                missing_ids=sorted(pending - new.keys()), extra_ids=sorted(new.keys() - pending))
    owners = data["source_audit"]["unit_sections"]
    concerns = [*data.get("issues", []), *issues(output)]
    core, artifacts = finish_tree_translation(
        data["unpacking"]["trees"], {**known, **new}, pending, data, owners,
        concerns, data["source_audit"],
    )
    mappings = artifacts.pop("mappings.json")
    artifacts["source_links.json"] = {**data["source_audit"], **{key: mappings[key] for key in (
        "unit_statements", "unit_groups", "unit_sections",
    )}}
    result = deepcopy(data)
    result.update(assembled=core, assembly_mappings=mappings,
                  encoding_validation=deepcopy(mappings["final_structure"]), issues=concerns)
    return result, artifacts


CONSUMERS = {
    "translation_entities": collect_entities,
    "translation_references": resolve_entity_references,
    "translation_division": divide_reasoning,
    "translation_unpacking": unpack_descriptions,
    "translation_encoding": label_pending_objects,
}


def consume_stage_output(stage: str, output: Any, data: dict) -> tuple[dict, dict]:
    if isinstance(output, dict):
        issues(output)
    return CONSUMERS[stage](output, data)
