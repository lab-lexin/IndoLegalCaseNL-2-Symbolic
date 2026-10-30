"""Assemble graph records without silently replacing established referents."""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

from ...representation.naming import canonicalize_ids
from .contracts import issues, object_labels, record, require, string


def _has_unknown(
    identifier: Any, labels: dict[str, str], records: dict[str, Any], seen: set[str]
) -> bool:
    """Follow represented content, not unrelated labels, when checking a source gap."""
    if not isinstance(identifier, str) or identifier in seen:
        return False
    seen.add(identifier)
    if identifier in labels:
        return "_unk_" in labels[identifier]
    item = records.get(identifier, {})
    spo = item.get("spo")
    if isinstance(spo, list) and len(spo) == 3:
        return (
            isinstance(spo[1], str) and "_unk_" in spo[1]
            or _has_unknown(spo[0], labels, records, seen)
            or _has_unknown(spo[2], labels, records, seen)
        )
    members = item.get("members", [])
    return isinstance(members, list) and any(
        _has_unknown(member, labels, records, seen) for member in members
    )


def assemble_graph(
    output: Any, referents: dict[str, Any], decomposition: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Check graph handoff/mappings; final SR validity is checked by the shared runner."""
    record(
        output,
        {
            "new_objects", "sections", "unit_statements",
            "connection_statements", "occurrence_objects", "referent_bindings",
        },
        {"issues"},
        "$",
    )
    issues(output)
    output = deepcopy(output)
    objects = {
        key: item["label"] for key, item in referents.items() if item["kind"] == "entity"
    }
    object_labels(output["new_objects"], "$.new_objects")
    for identifier in output["new_objects"]:
        require(
            bool(re.fullmatch(r"[oe][1-9][0-9]*", identifier)), "invalid_new_object_id"
        )
    require(not objects.keys() & output["new_objects"].keys(), "redeclared_object")
    labels = {**deepcopy(objects), **deepcopy(output["new_objects"])}
    graph_sections = output["sections"]
    expected = decomposition["sections"]
    require(isinstance(graph_sections, list), "expected_sections_array")
    require(len(graph_sections) == len(expected), "changed_section_count")
    sections = []
    record_sections: dict[str, str] = {}
    records = {}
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
                prefix = "s" if container == "statements" else "g"
                require(
                    bool(re.fullmatch(prefix + r"[1-9][0-9]*", identifier)),
                    "invalid_graph_record_id",
                )
                require(identifier not in record_sections, "duplicate_graph_record_id")
                record_sections[identifier] = source["id"]
                records[identifier] = item
        for unit in source["units"]:
            unit_sections[unit["id"]] = source["id"]
        # v0.2 requires a nonempty container heading, even for unheaded source text.
        heading = (
            source["heading"] if source["heading"].strip() else "Uraian pertimbangan"
        )
        sections.append({"heading": heading, **deepcopy(graph)})

    bindings = output["referent_bindings"]
    object_labels(bindings, "$.referent_bindings")
    abstract = {key: item for key, item in referents.items() if item["kind"] != "entity"}
    used_referents = set()
    for section in expected:
        for unit in section["units"]:
            for fragment in unit["source_fragments"]:
                used_referents.update(re.findall(r"\br[1-9][0-9]*\b", fragment["text"]))
            used_referents.add(unit.get("about"))
            used_referents.update(
                argument.get("referent_id") for argument in unit.get("arguments", [])
            )
    for occurrence in decomposition["shared_occurrences"]:
        used_referents.add(occurrence.get("referent_id"))
    require(bindings.keys() <= abstract.keys(), "binding_not_abstract_referent")
    require(
        abstract.keys() & used_referents <= bindings.keys(),
        "missing_abstract_referent_binding",
    )
    for identifier, target in bindings.items():
        kind = abstract[identifier]["kind"]
        if kind == "event":
            require(
                target in labels and target.startswith("e"),
                "event_binding_not_event_object", identifier,
            )
        else:
            require(target in records, "claim_binding_not_graph_record", identifier)

    # Bind references to the represented occurrence/content rather than opaque labels.
    for section in sections:
        for item in section["statements"]:
            spo = item["spo"]
            require(
                isinstance(spo, list) and len(spo) == 3,
                "expected_spo_triple", item["id"],
            )
            for index in (0, 2):
                if isinstance(spo[index], str):
                    spo[index] = bindings.get(spo[index], spo[index])
        for item in section["groups"]:
            members = item["members"]
            require(isinstance(members, list), "expected_group_members", item["id"])
            item["members"] = [
                bindings.get(member, member) if isinstance(member, str) else member
                for member in members
            ]
    records = {
        item["id"]: item for section in sections
        for container in ("statements", "groups") for item in section[container]
    }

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

    connection_mappings = output["connection_statements"]
    require(isinstance(connection_mappings, dict), "expected_connection_mapping")
    connections = decomposition["connections"]
    require(
        connection_mappings.keys() == {item["id"] for item in connections},
        "incomplete_connection_mapping",
    )
    for connection in connections:
        identifier = connection["id"]
        members = connection_mappings[identifier]
        require(isinstance(members, list) and bool(members), "unrepresented_connection", identifier)
        allowed_sections = {unit_sections[connection["from"]], unit_sections[connection["to"]]}
        seen = set()
        for member in members:
            string(member, identifier)
            require(member in record_sections, "unknown_connection_graph_record", identifier)
            require(member not in seen, "duplicate_connection_graph_record", identifier)
            require(
                record_sections[member] in allowed_sections,
                "connection_record_in_other_section", identifier,
            )
            seen.add(member)

    unknown_units = []
    for section in decomposition["sections"]:
        for unit in section["units"]:
            if any("_unk_" in fragment["text"] for fragment in unit["source_fragments"]):
                unknown_units.append(unit["id"])
                require(
                    any(
                        _has_unknown(member, labels, records, set())
                        for member in mappings[unit["id"]]
                    ),
                    "unknown_marker_unrepresented", unit["id"],
                )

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
    for occurrence in decomposition["shared_occurrences"]:
        if "referent_id" in occurrence:
            require(
                occurrence_objects[occurrence["id"]] == bindings[occurrence["referent_id"]],
                "inconsistent_event_identity", occurrence["id"],
            )

    # Earliest supporting unit determines record presentation, never event time.
    positions = {}
    for index, unit_id in enumerate(unit_sections):
        for member in mappings[unit_id]:
            positions.setdefault(member, index)
    for section in sections:
        for container in ("statements", "groups"):
            section[container].sort(key=lambda item: positions[item["id"]])

    core = {"objects": labels, "sections": sections}
    events = {key for key in output["new_objects"] if key.startswith("e")}
    core, identifiers = canonicalize_ids(core, events)

    def final_id(identifier: str) -> str:
        return identifiers.get(identifier, identifier)

    inspection = {
        "unit_statements": {
            key: [final_id(member) for member in members]
            for key, members in mappings.items()
        },
        "connection_statements": {
            key: [final_id(member) for member in members]
            for key, members in connection_mappings.items()
        },
        "occurrence_objects": {
            key: final_id(value) for key, value in occurrence_objects.items()
        },
        "referent_bindings": {key: final_id(value) for key, value in bindings.items()},
        "entity_objects": {key: final_id(key) for key in objects},
        "id_map": identifiers,
        "ids_normalized": bool(identifiers),
        "unmapped_units": [
            identifier for identifier, members in mappings.items() if not members
        ],
        "issues": issues(output),
        "unknown_marker_units": unknown_units,
        "meaning_assessed": False,
    }
    return core, inspection
