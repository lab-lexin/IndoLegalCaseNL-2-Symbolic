"""Inspect nested source units containing explicit SPOs; never interpret their meaning."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Iterator

from .contracts import issues, locate, object_labels, readable_id, record, require
from .scopes import section_layout


def walk_units(units: list[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    """Yield the supplied tree in presentation order without inventing relations."""
    for unit in units:
        yield unit
        yield from walk_units(unit["parts"])


def _locate_fragments(
    fragments: Any, sources: dict[str, str], passage_ids: list[str], path: str
) -> list[dict[str, Any]]:
    """A unit can span part of a line or one continuous stretch across adjacent lines."""
    require(isinstance(fragments, list) and bool(fragments), "expected_source_fragments", path)
    locations = []
    for index, fragment in enumerate(fragments):
        fragment_path = f"{path}.source_fragments[{index}]"
        record(fragment, {"passage_id", "text"}, {"occurrence"}, fragment_path)
        identifier = fragment["passage_id"]
        require(isinstance(identifier, str) and identifier in passage_ids,
                "passage_in_other_section", fragment_path)
        start, end = locate(sources[identifier], fragment["text"],
                            fragment.get("occurrence", 1), fragment_path)
        if locations:
            previous = locations[-1]
            require(
                passage_ids.index(identifier) == passage_ids.index(previous["passage_id"]) + 1,
                "nonconsecutive_unit_fragments", fragment_path,
            )
            require(
                not sources[previous["passage_id"]][previous["end"]:].strip()
                and not sources[identifier][:start].strip(),
                "gap_between_unit_fragments", fragment_path,
            )
        locations.append({"passage_id": identifier, "source": "resolved",
                          "start": start, "end": end})
    return locations


def _coverage(sources: dict[str, str], locations: dict[str, list[dict]]) -> dict[str, Any]:
    """Report lexical gaps; enclosing parent spans do not prove semantic coverage."""
    ranges = {identifier: [] for identifier in sources}
    for fragments in locations.values():
        for fragment in fragments:
            ranges[fragment["passage_id"]].append((fragment["start"], fragment["end"]))
    uncovered, markers = [], []
    for identifier, text in sources.items():
        merged = []
        for start, end in sorted(ranges[identifier]):
            if merged and start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])
        cursor = 0
        for start, end in [*merged, [len(text), len(text)]]:
            if text[cursor:start].strip():
                uncovered.append({"passage_id": identifier, "start": cursor,
                                  "end": start, "text": text[cursor:start]})
            cursor = end
        start = text.find("_unk_")
        while start >= 0:
            end = start + len("_unk_")
            require(any(a <= start and b >= end for a, b in merged),
                    "unknown_source_marker_uncovered", identifier)
            markers.append({"passage_id": identifier, "start": start, "end": end})
            start = text.find("_unk_", end)
    return {"uncovered_fragments": uncovered, "unknown_markers": markers}


def inspect_decomposition(output: Any, resolved: dict[str, Any]) -> dict[str, Any]:
    """Check containment/order and record ownership, without scoring semantic choices."""
    record(output, {"new_objects", "sections"}, {"issues"}, "$")
    object_labels(output["new_objects"], "$.new_objects")
    issues(output)
    expected = section_layout(resolved)
    sections = output["sections"]
    require(isinstance(sections, list) and len(sections) == len(expected),
            "changed_section_count", "$.sections")
    sources = {item["id"]: item["text"] for item in resolved["passages"]}
    passage_order = {identifier: index for index, identifier in enumerate(sources)}
    locations: dict[str, list[dict[str, Any]]] = {}
    unit_sections, parents, mappings, group_mappings = {}, {}, {}, {}
    records: set[str] = set()

    def visit(units: Any, section: dict, parent: str | None, path: str) -> None:
        require(isinstance(units, list), "expected_units_array", path)
        previous_position = None
        for index, unit in enumerate(units):
            unit_path = f"{path}[{index}]"
            record(unit, {"id", "source_fragments", "statements", "groups", "parts"},
                   set(), unit_path)
            identifier = unit["id"]
            readable_id(identifier, unit_path + ".id")
            require(identifier not in locations, "duplicate_unit_id", unit_path)
            fragments = _locate_fragments(unit["source_fragments"], sources,
                                         section["passage_ids"], unit_path)
            position = (passage_order[fragments[0]["passage_id"]], fragments[0]["start"])
            require(previous_position is None or position >= previous_position,
                    "unordered_sibling_units", unit_path)
            previous_position = position
            if parent is not None:
                for fragment in fragments:
                    require(any(
                        outer["passage_id"] == fragment["passage_id"]
                        and outer["start"] <= fragment["start"]
                        and fragment["end"] <= outer["end"]
                        for outer in locations[parent]
                    ), "child_span_outside_parent", unit_path)
            locations[identifier] = fragments
            unit_sections[identifier] = section["id"]
            parents[identifier] = parent
            mappings[identifier], group_mappings[identifier] = [], []
            for container, fields in (("statements", {"id", "spo"}),
                                      ("groups", {"id", "operator", "members"})):
                require(isinstance(unit[container], list), "expected_record_array", unit_path)
                for item_index, item in enumerate(unit[container]):
                    item_path = f"{unit_path}.{container}[{item_index}]"
                    record(item, fields, set(), item_path)
                    readable_id(item["id"], item_path + ".id")
                    require(item["id"] not in records, "duplicate_graph_record_id", item_path + ".id",
                            record_id=item["id"], unit_id=identifier)
                    records.add(item["id"])
                    if container == "statements":
                        require(isinstance(item["spo"], list) and len(item["spo"]) == 3,
                                "expected_spo_triple", item_path + ".spo", record_id=item["id"])
                        mappings[identifier].append(item["id"])
                    else:
                        require(isinstance(item["operator"], str) and item["operator"] in ("AND", "OR"),
                                "expected_AND_or_OR", item_path + ".operator")
                        members = item["members"]
                        require(isinstance(members, list) and bool(members),
                                "expected_nonempty_members", item_path + ".members")
                        for member_index, member in enumerate(members):
                            readable_id(member, f"{item_path}.members[{member_index}]")
                        require(len(members) == len(set(members)), "duplicate_member",
                                item_path + ".members")
                        group_mappings[identifier].append(item["id"])
            visit(unit["parts"], section, identifier, unit_path + ".parts")

    for index, (section, prepared) in enumerate(zip(sections, expected)):
        path = f"$.sections[{index}]"
        record(section, {"id", "units"}, set(), path)
        require(section["id"] == prepared["id"], "changed_section_order_or_id", path)
        require(isinstance(section["units"], list) and bool(section["units"]),
                "expected_nonempty_units", path)
        visit(section["units"], prepared, None, path + ".units")
    semantic_ids = set(resolved["referents"]) | set(output["new_objects"]) | records
    require(not locations.keys() & semantic_ids, "unit_id_is_semantic_id")
    covered = {fragment["passage_id"] for group in locations.values() for fragment in group}
    require(set(sources) <= covered, "passage_without_decomposition")
    return {
        "source_locations": locations, "unit_sections": unit_sections,
        "parent_units": parents, "unit_statements": mappings,
        "unit_groups": group_mappings, **_coverage(sources, locations),
        "meaning_assessed": False,
    }


def tree_view(output: dict[str, Any]) -> dict[str, Any]:
    """Return the actual supplied tree; no second model or inferred nesting."""
    return {"sections": deepcopy(output["sections"]), "issues": issues(output)}
