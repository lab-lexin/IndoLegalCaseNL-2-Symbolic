"""Check source fragments and parent links; derive a readable nested tree."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from .contracts import issues, locate, record, require, string
from .scopes import section_layout


def inspect_decomposition(output: Any, resolved: dict[str, Any]) -> dict[str, Any]:
    """Resolve fragment coordinates and check links without judging interpretation."""
    record(output, {"sections", "shared_occurrences"}, {"issues"}, "$")
    issues(output)
    sections = output["sections"]
    require(isinstance(sections, list) and bool(sections), "expected_nonempty_sections")
    expected_sections = section_layout(resolved)
    require(len(sections) == len(expected_sections), "changed_section_count")
    sources = {
        ("resolved", item["id"]): item["text"]
        for item in resolved["passages"]
    }
    units: dict[str, dict[str, Any]] = {}
    unit_sections: dict[str, str] = {}
    section_ids: set[str] = set()
    locations = {}
    for section_index, section in enumerate(sections):
        section_path = f"$.sections[{section_index}]"
        record(section, {"id", "heading", "units"}, set(), section_path)
        identifier = section["id"]
        string(identifier, section_path)
        string(section["heading"], section_path, empty=True)
        expected = expected_sections[section_index]
        require(identifier == expected["id"], "changed_section_order_or_id", section_path)
        require(
            section["heading"] == expected["heading"],
            "changed_section_heading",
            section_path,
        )
        require(identifier not in section_ids, "duplicate_section_id", section_path)
        section_ids.add(identifier)
        require(
            isinstance(section["units"], list) and bool(section["units"]),
            "expected_nonempty_units",
            section_path,
        )
        for index, unit in enumerate(section["units"]):
            path = f"{section_path}.units[{index}]"
            record(
                unit,
                {"id", "text", "passage_id", "parent_id", "connector"},
                {"source", "occurrence", "about", "arguments"},
                path,
            )
            unit_id = unit["id"]
            string(unit_id, path)
            require(unit_id not in units, "duplicate_unit_id", path)
            string(unit["passage_id"], path)
            require(
                unit["passage_id"] in expected["passage_ids"],
                "passage_in_other_section",
                path,
            )
            string(unit["connector"], path, empty=True)
            version = unit.get("source", "resolved")
            require(version == "resolved", "unknown_source_version", path)
            key = (version, unit["passage_id"])
            require(key in sources, "unknown_passage", path)
            start, end = locate(
                sources[key], unit["text"], unit.get("occurrence", 1), path
            )
            connector = unit["connector"]
            if connector:
                # The connector must be source wording, not an invented link label.
                require(connector in sources[key], "connector_not_in_passage", path)
            parent = unit["parent_id"]
            if parent is not None:
                string(parent, path)
            if "about" in unit:
                string(unit["about"], path)
            arguments = unit.get("arguments", [])
            require(isinstance(arguments, list), "expected_arguments_array", path)
            for argument in arguments:
                record(argument, {"role", "referent_id"}, set(), path)
                string(argument["role"], path)
                string(argument["referent_id"], path)
                require(
                    argument["referent_id"] in resolved["objects"],
                    "unknown_argument_referent",
                    path,
                )
            units[unit_id] = unit
            unit_sections[unit_id] = identifier
            locations[unit_id] = {
                "passage_id": key[1],
                "source": version,
                "start": start,
                "end": end,
            }

    for identifier, unit in units.items():
        parent = unit["parent_id"]
        if parent is not None:
            require(parent in units, "unknown_parent_unit", identifier)
            require(
                unit_sections[parent] == unit_sections[identifier],
                "parent_in_other_section",
                identifier,
            )
        if "about" in unit:
            require(
                unit["about"] in units or unit["about"] in resolved["objects"],
                "unknown_attachment_referent",
                identifier,
            )
        seen = set()
        current = identifier
        while current is not None:
            require(current not in seen, "cyclic_unit_parent", identifier)
            seen.add(current)
            require(current in units, "unknown_parent_unit", identifier)
            current = units[current]["parent_id"]

    require(
        {item["id"] for item in resolved["passages"]}
        <= {unit["passage_id"] for unit in units.values()},
        "passage_without_decomposition",
    )
    occurrences = output["shared_occurrences"]
    require(isinstance(occurrences, list), "expected_shared_occurrences_array")
    occurrence_ids: set[str] = set()
    for occurrence in occurrences:
        record(occurrence, {"id", "unit_ids"}, set(), "$.shared_occurrences[]")
        identifier = occurrence["id"]
        string(identifier, "$.shared_occurrences[].id")
        require(identifier not in occurrence_ids, "duplicate_occurrence_id")
        occurrence_ids.add(identifier)
        members = occurrence["unit_ids"]
        require(isinstance(members, list) and bool(members), "empty_shared_occurrence")
        seen_members: set[str] = set()
        for member in members:
            string(member, "$.shared_occurrences[].unit_ids[]")
            require(member in units, "unknown_occurrence_unit")
            require(member not in seen_members, "duplicate_occurrence_unit")
            seen_members.add(member)
    return {"source_locations": locations, "unit_sections": unit_sections}


def tree_view(output: dict[str, Any]) -> dict[str, Any]:
    """Nest already checked parent links for inspection; do not reinterpret text."""
    result = []
    for section in output["sections"]:
        nodes = {}
        for unit in section["units"]:
            node = deepcopy(unit)
            node.pop("parent_id")
            node["parts"] = []
            nodes[unit["id"]] = node
        roots = []
        for unit in section["units"]:
            node = nodes[unit["id"]]
            if unit["parent_id"] is None:
                roots.append(node)
            else:
                nodes[unit["parent_id"]]["parts"].append(node)
        result.append(
            {"id": section["id"], "heading": section["heading"], "units": roots}
        )
    return {"sections": result, "shared_occurrences": output["shared_occurrences"]}
