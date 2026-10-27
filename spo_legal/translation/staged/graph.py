"""Assemble graph records without silently replacing established referents."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from .contracts import issues, object_labels, record, require, string


def assemble_graph(
    output: Any, objects: dict[str, str], decomposition: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Check graph handoff/mappings; final SR validity is checked by the shared runner."""
    record(
        output,
        {"new_objects", "sections", "unit_statements", "occurrence_objects"},
        {"issues"},
        "$",
    )
    issues(output)
    object_labels(output["new_objects"], "$.new_objects")
    require(not objects.keys() & output["new_objects"].keys(), "redeclared_object")
    labels = {**deepcopy(objects), **deepcopy(output["new_objects"])}
    graph_sections = output["sections"]
    expected = decomposition["sections"]
    require(isinstance(graph_sections, list), "expected_sections_array")
    require(len(graph_sections) == len(expected), "changed_section_count")
    sections = []
    record_sections: dict[str, str] = {}
    unit_sections = {}
    for graph, source in zip(graph_sections, expected):
        record(graph, {"id", "statements", "groups"}, set(), "$.sections[]")
        require(graph["id"] == source["id"], "changed_section_order_or_id")
        for container, fields in (
            ("statements", {"id", "spo"}),
            ("groups", {"id", "operator", "members"}),
        ):
            require(isinstance(graph[container], list), "expected_record_array")
            for item in graph[container]:
                record(item, fields, set(), f"$.sections[].{container}[]")
                identifier = item["id"]
                string(identifier, f"$.sections[].{container}[].id")
                require(identifier not in record_sections, "duplicate_graph_record_id")
                record_sections[identifier] = source["id"]
        for unit in source["units"]:
            unit_sections[unit["id"]] = source["id"]
        # v0.2 requires a nonempty container heading, even for unheaded source text.
        heading = (
            source["heading"] if source["heading"].strip() else "Uraian pertimbangan"
        )
        sections.append({"heading": heading, **deepcopy(graph)})

    mappings = output["unit_statements"]
    require(isinstance(mappings, dict), "expected_unit_mapping")
    require(mappings.keys() == unit_sections.keys(), "incomplete_unit_mapping")
    traced_records = set()
    for unit_id, members in mappings.items():
        require(isinstance(members, list), "expected_statement_id_array", unit_id)
        seen = set()
        for member in members:
            string(member, unit_id)
            require(member in record_sections, "unknown_mapped_graph_record", unit_id)
            require(member not in seen, "duplicate_mapped_graph_record", unit_id)
            seen.add(member)
            traced_records.add(member)
            require(
                record_sections[member] == unit_sections[unit_id],
                "mapped_record_in_other_section",
                unit_id,
            )
    require(record_sections.keys() <= traced_records, "untraced_graph_records")

    occurrence_objects = output["occurrence_objects"]
    require(isinstance(occurrence_objects, dict), "expected_occurrence_mapping")
    expected_occurrences = {item["id"] for item in decomposition["shared_occurrences"]}
    require(
        occurrence_objects.keys() == expected_occurrences,
        "incomplete_occurrence_mapping",
    )
    for identifier, object_id in occurrence_objects.items():
        string(object_id, identifier)
        require(object_id in labels, "unknown_occurrence_object", identifier)

    core = {"objects": labels, "sections": sections}
    inspection = {
        "unit_statements": deepcopy(mappings),
        "occurrence_objects": deepcopy(occurrence_objects),
        "unmapped_units": [
            identifier for identifier, members in mappings.items() if not members
        ],
        "issues": issues(output),
        "meaning_assessed": False,
    }
    return core, inspection
