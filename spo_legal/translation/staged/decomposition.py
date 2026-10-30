"""Locate cross-line meaning units and inspect their tree and explicit connections."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from .contracts import issues, locate, record, require, string
from .scopes import section_layout


def _locate_fragments(
    fragments: Any, sources: dict[str, str], passage_ids: list[str], path: str
) -> list[dict[str, Any]]:
    """A multi-line unit covers one continuous stretch of its section's text."""
    require(isinstance(fragments, list) and bool(fragments), "expected_source_fragments", path)
    locations = []
    for index, fragment in enumerate(fragments):
        fragment_path = f"{path}.source_fragments[{index}]"
        record(fragment, {"passage_id", "text"}, {"occurrence"}, fragment_path)
        passage_id = fragment["passage_id"]
        string(passage_id, fragment_path)
        require(passage_id in passage_ids, "passage_in_other_section", fragment_path)
        start, end = locate(
            sources[passage_id], fragment["text"],
            fragment.get("occurrence", 1), fragment_path,
        )
        if locations:
            previous = locations[-1]
            require(
                passage_ids.index(passage_id) == passage_ids.index(previous["passage_id"]) + 1,
                "nonconsecutive_unit_fragments", fragment_path,
            )
            require(
                not sources[previous["passage_id"]][previous["end"] :].strip()
                and not sources[passage_id][:start].strip(),
                "gap_between_unit_fragments", fragment_path,
            )
        locations.append({
            "passage_id": passage_id, "source": "resolved", "start": start, "end": end,
        })
    return locations


def _coverage(
    sources: dict[str, str], locations: dict[str, list[dict[str, Any]]]
) -> dict[str, Any]:
    """Report uncovered wording and reject dropped literal unknown markers."""
    ranges = {identifier: [] for identifier in sources}
    for fragments in locations.values():
        for fragment in fragments:
            ranges[fragment["passage_id"]].append((fragment["start"], fragment["end"]))
    uncovered, unknown_markers = [], []
    for passage_id, text in sources.items():
        merged = []
        for start, end in sorted(ranges[passage_id]):
            if merged and start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])
        cursor = 0
        for start, end in [*merged, [len(text), len(text)]]:
            if text[cursor:start].strip():
                uncovered.append({
                    "passage_id": passage_id, "start": cursor, "end": start,
                    "text": text[cursor:start],
                })
            cursor = end
        start = text.find("_unk_")
        while start >= 0:
            end = start + len("_unk_")
            require(
                any(a <= start and b >= end for a, b in merged),
                "unknown_source_marker_uncovered", passage_id,
            )
            unknown_markers.append({"passage_id": passage_id, "start": start, "end": end})
            start = text.find("_unk_", end)
    return {"uncovered_fragments": uncovered, "unknown_markers": unknown_markers}


def _connection_sources(
    connection: dict[str, str],
    locations: dict[str, list[dict[str, Any]]],
    sources: dict[str, str],
) -> dict[str, Any]:
    """Locate cue candidates between endpoints, including words outside unit quotes."""
    offsets = {}
    cursor = 0
    for passage_id, text in sources.items():
        offsets[passage_id] = cursor
        cursor += len(text) + 1
    document = "\n".join(sources.values())
    endpoints = [
        fragment
        for identifier in (connection["from"], connection["to"])
        for fragment in locations[identifier]
    ]
    lower = min(offsets[item["passage_id"]] + item["start"] for item in endpoints)
    upper = max(offsets[item["passage_id"]] + item["end"] for item in endpoints)
    cue = connection["cue"]
    prefix = document[:lower].rstrip()
    if prefix.endswith(cue):
        lower = len(prefix) - len(cue)
    candidates = []
    start = document.find(cue, lower, upper)
    while start >= 0:
        end = start + len(cue)
        candidates.append([
            {
                "passage_id": passage_id,
                "start": max(start - offset, 0),
                "end": min(end - offset, len(sources[passage_id])),
            }
            for passage_id, offset in offsets.items()
            if start < offset + len(sources[passage_id]) and end > offset
        ])
        start = document.find(cue, start + 1, upper)
    require(bool(candidates), "connection_cue_not_in_source_span", connection["id"])
    return {"candidates": candidates, "ambiguous": len(candidates) > 1}


def inspect_decomposition(output: Any, resolved: dict[str, Any]) -> dict[str, Any]:
    """Resolve fragment coordinates and check links without judging interpretation."""
    record(output, {"sections", "shared_occurrences", "connections"}, {"issues"}, "$")
    issues(output)
    sections = output["sections"]
    require(isinstance(sections, list) and bool(sections), "expected_nonempty_sections")
    expected_sections = section_layout(resolved)
    require(len(sections) == len(expected_sections), "changed_section_count")
    sources = {
        item["id"]: item["text"]
        for item in resolved["passages"]
    }
    units: dict[str, dict[str, Any]] = {}
    unit_sections: dict[str, str] = {}
    section_ids: set[str] = set()
    locations = {}
    passage_order = {identifier: index for index, identifier in enumerate(sources)}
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
        sibling_positions = {}
        for index, unit in enumerate(section["units"]):
            path = f"{section_path}.units[{index}]"
            record(
                unit,
                {"id", "source_fragments", "parent_id", "connector", "predicate"},
                {"about", "arguments"},
                path,
            )
            unit_id = unit["id"]
            string(unit_id, path)
            require(unit_id not in units, "duplicate_unit_id", path)
            fragments = _locate_fragments(
                unit["source_fragments"], sources, expected["passage_ids"], path
            )
            string(unit["connector"], path, empty=True)
            quoted = "\n".join(item["text"] for item in unit["source_fragments"])
            if unit["predicate"] is not None:
                string(unit["predicate"], path)
                require(unit["predicate"] in quoted, "predicate_not_in_unit", path)
            connector = unit["connector"]
            if connector:
                # A connective can immediately precede an otherwise atomic quote.
                first = fragments[0]
                prefix = sources[first["passage_id"]][:first["start"]].rstrip()
                require(
                    connector in quoted or prefix.endswith(connector),
                    "connector_not_at_unit", path,
                )
            parent = unit["parent_id"]
            if parent is not None:
                string(parent, path)
            position = (passage_order[fragments[0]["passage_id"]], fragments[0]["start"])
            require(
                parent not in sibling_positions or position >= sibling_positions[parent],
                "unordered_sibling_units", path,
            )
            sibling_positions[parent] = position
            if "about" in unit:
                string(unit["about"], path)
            arguments = unit.get("arguments", [])
            require(isinstance(arguments, list), "expected_arguments_array", path)
            for argument in arguments:
                record(argument, {"role"}, {"referent_id", "unit_id"}, path)
                string(argument["role"], path)
                targets = argument.keys() & {"referent_id", "unit_id"}
                require(len(targets) == 1, "expected_one_argument_target", path)
                key = next(iter(targets))
                string(argument[key], path)
                require(
                    key == "unit_id" or argument[key] in resolved["referents"],
                    "unknown_argument_referent",
                    path,
                )
            units[unit_id] = unit
            unit_sections[unit_id] = identifier
            locations[unit_id] = fragments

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
                unit["about"] in units or unit["about"] in resolved["referents"],
                "unknown_attachment_referent",
                identifier,
            )
        for argument in unit.get("arguments", []):
            if "unit_id" in argument:
                target = argument["unit_id"]
                require(target in units, "unknown_argument_unit", identifier)
                require(target != identifier, "self_argument_unit", identifier)
                require(
                    unit_sections[target] == unit_sections[identifier],
                    "argument_unit_in_other_section", identifier,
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
        <= {
            fragment["passage_id"]
            for fragments in locations.values()
            for fragment in fragments
        },
        "passage_without_decomposition",
    )
    occurrences = output["shared_occurrences"]
    require(isinstance(occurrences, list), "expected_shared_occurrences_array")
    occurrence_ids: set[str] = set()
    for occurrence in occurrences:
        record(occurrence, {"id", "unit_ids"}, {"referent_id"}, "$.shared_occurrences[]")
        identifier = occurrence["id"]
        string(identifier, "$.shared_occurrences[].id")
        require(identifier not in occurrence_ids, "duplicate_occurrence_id")
        occurrence_ids.add(identifier)
        if "referent_id" in occurrence:
            referent_id = occurrence["referent_id"]
            string(referent_id, "$.shared_occurrences[].referent_id")
            require(
                resolved["referents"].get(referent_id, {}).get("kind") == "event",
                "occurrence_referent_not_event", identifier,
            )
        members = occurrence["unit_ids"]
        require(isinstance(members, list) and bool(members), "empty_shared_occurrence")
        seen_members: set[str] = set()
        for member in members:
            string(member, "$.shared_occurrences[].unit_ids[]")
            require(member in units, "unknown_occurrence_unit")
            require(member not in seen_members, "duplicate_occurrence_unit")
            seen_members.add(member)
    connections = output["connections"]
    require(isinstance(connections, list), "expected_connections_array")
    connection_ids = set()
    connection_sources = {}
    for connection in connections:
        path = "$.connections[]"
        record(connection, {"id", "from", "relation", "to", "cue"}, set(), path)
        for value in connection.values():
            string(value, path)
        require(connection["id"] not in connection_ids, "duplicate_connection_id", path)
        connection_ids.add(connection["id"])
        require(
            connection["from"] in units and connection["to"] in units,
            "unknown_connection_unit", path,
        )
        require(connection["from"] != connection["to"], "self_connection", path)
        connection_sources[connection["id"]] = _connection_sources(
            connection, locations, sources
        )
    return {
        "source_locations": locations, "unit_sections": unit_sections,
        "connection_sources": connection_sources,
        **_coverage(sources, locations), "meaning_assessed": False,
    }


def tree_view(output: dict[str, Any]) -> dict[str, Any]:
    """Nest already checked parent links for inspection; do not reinterpret text."""
    result = []
    for section in output["sections"]:
        nodes = {}
        for unit in section["units"]:
            node = deepcopy(unit)
            node.pop("parent_id")
            node["text"] = "\n".join(fragment["text"] for fragment in unit["source_fragments"])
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
    return {
        "sections": result, "shared_occurrences": deepcopy(output["shared_occurrences"]),
        "connections": deepcopy(output["connections"]),
    }
