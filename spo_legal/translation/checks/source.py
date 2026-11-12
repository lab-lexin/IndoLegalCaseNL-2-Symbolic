"""Audit division citations and literal markers without interpreting source meaning."""

from __future__ import annotations

from typing import Any

from spo_legal.translation.checks.structure import (
    ContractError, audit_check, locate, readable_id, record, require,
)
from spo_legal.translation.shared.prepared import section_layout
from spo_legal.translation.checks.policy import observe_failure, skip_check


def locate_source_fragments(
    fragments: Any, sources: dict[str, str], passage_ids: list[str], path: str
) -> list[dict[str, Any]]:
    """Keep unresolved audit links explicit; never guess or normalize coordinates."""
    def unresolved(fragment: Any, fragment_path: str, errors: list[dict]) -> dict:
        item = fragment if isinstance(fragment, dict) else {}
        identifier = item.get("passage_id")
        affected = ([identifier] if isinstance(identifier, str) and identifier in passage_ids
                    else list(passage_ids))
        return {"passage_id": identifier, "source": "resolved", "status": "unresolved",
                "start": None, "end": None, "text": item.get("text"),
                "occurrence": item.get("occurrence", 1), "path": fragment_path,
                "affected_passage_ids": affected, "errors": errors}

    if not audit_check(isinstance(fragments, list) and bool(fragments),
                       "expected_source_fragments", path):
        return [unresolved(None, path, [{"path": path, "code": "expected_source_fragments"}])]
    locations = []
    for index, fragment in enumerate(fragments):
        fragment_path = f"{path}.source_fragments[{index}]"
        try:
            record(fragment, {"passage_id", "text"}, {"occurrence"}, fragment_path)
            identifier = fragment["passage_id"]
            require(isinstance(identifier, str) and identifier in passage_ids,
                    "passage_in_other_section", fragment_path)
            start, end = locate(sources[identifier], fragment["text"],
                                fragment.get("occurrence", 1), fragment_path)
        except ContractError as error:
            if not observe_failure(error.errors[0]):
                raise
            locations.append(unresolved(fragment, fragment_path, error.errors))
            if index:
                for check in ("nonconsecutive_unit_fragments", "gap_between_unit_fragments"):
                    skip_check(check, fragment_path, "unresolved_current_source_link")
            continue
        if locations and location_resolved(locations[-1]):
            previous = locations[-1]
            audit_check(
                passage_ids.index(identifier) == passage_ids.index(previous["passage_id"]) + 1,
                "nonconsecutive_unit_fragments", fragment_path,
            )
            audit_check(
                not sources[previous["passage_id"]][previous["end"]:].strip()
                and not sources[identifier][:start].strip(),
                "gap_between_unit_fragments", fragment_path,
            )
        elif locations:
            for check in ("nonconsecutive_unit_fragments", "gap_between_unit_fragments"):
                skip_check(check, fragment_path, "unresolved_previous_source_link")
        locations.append({"passage_id": identifier, "source": "resolved",
                          "start": start, "end": end})
    return locations


def location_resolved(location: dict) -> bool:
    """Only real integer offsets can participate in position-dependent checks."""
    return type(location.get("start")) is int and type(location.get("end")) is int


def source_alignment(locations: dict[str, list[dict]]) -> dict:
    unresolved = {identifier: [item for item in links if not location_resolved(item)]
                  for identifier, links in locations.items()}
    unresolved = {identifier: links for identifier, links in unresolved.items() if links}
    return {"source_alignment_complete": not unresolved,
            "unresolved_source_units": list(unresolved), "unresolved_source_links": unresolved}


def check_source_coverage(
    sources: dict[str, str],
    locations: dict[str, list[dict]],
) -> dict[str, Any]:
    """Report lexical gaps; enclosing parent spans do not prove semantic coverage."""
    ranges = {identifier: [] for identifier in sources}
    unavailable = set()
    for fragments in locations.values():
        for fragment in fragments:
            if location_resolved(fragment):
                ranges[fragment["passage_id"]].append((fragment["start"], fragment["end"]))
            else:
                unavailable.update(fragment["affected_passage_ids"])
    uncovered, markers = [], []
    for identifier, text in sources.items():
        if identifier in unavailable:
            for check in ("description_source_gap", "unknown_source_marker_uncovered",
                          "passage_without_decomposition"):
                skip_check(check, f"$.passages.{identifier}", "unresolved_source_alignment")
            continue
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
            audit_check(any(a <= start and b >= end for a, b in merged),
                    "unknown_source_marker_uncovered", identifier)
            markers.append({"passage_id": identifier, "start": start, "end": end})
            start = text.find("_unk_", end)
    return {"uncovered_fragments": uncovered, "unknown_markers": markers,
            "coverage_check_complete": not unavailable,
            "coverage_checked_passage_ids": [key for key in sources if key not in unavailable],
            "coverage_unavailable_passage_ids": [key for key in sources if key in unavailable]}


def check_source_order(previous, current, path: str) -> None:
    if previous is None or current is None:
        skip_check("unordered_sibling_units", path, "unresolved_source_alignment")
        return
    audit_check(current >= previous, "unordered_sibling_units", path)


def check_source_overlap(location: dict, previous: list[dict], path: str) -> None:
    """Compare actual half-open intervals, independently of presentation order."""
    if not location_resolved(location):
        skip_check("overlapping_descriptions", path, "unresolved_source_alignment")
        return
    overlaps = [old for old in previous
                if max(old["start"], location["start"]) < min(old["end"], location["end"])]
    audit_check(not overlaps, "overlapping_descriptions", path,
                passage_id=location["passage_id"], overlapping_ranges=overlaps)


def audit_description_sources(sections: list[dict], selected: dict) -> dict:
    """Audit division citations once; later stages reuse this immutable report."""
    sources = {p["id"]: p["text"] for p in selected["passages"]}
    prepared = {s["id"]: s for s in section_layout(selected)}
    passage_order = {key: index for index, key in enumerate(sources)}
    locations, owners = {}, {}
    seen_ranges = {key: [] for key in sources}
    for section in sections:
        previous = None
        for index, unit in enumerate(section["units"]):
            path = f"$.sections.{section['id']}.units[{index}]"
            identifier = unit["id"]
            readable_id(identifier, path + ".id")
            require(identifier not in locations, "duplicate_unit_id", path)
            require(identifier not in selected["referents"], "unit_id_is_semantic_id", path)
            links = locate_source_fragments(unit["source_fragments"], sources,
                                           prepared[section["id"]]["passage_ids"], path)
            current = ((passage_order[links[0]["passage_id"]], links[0]["start"])
                       if all(location_resolved(link) for link in links) else None)
            if index or current is None:
                check_source_order(previous, current, path)
            previous = current
            for link in links:
                earlier = seen_ranges[link["passage_id"]] if location_resolved(link) else []
                check_source_overlap(link, earlier, path)
                if location_resolved(link):
                    earlier.append(link)
            locations[identifier] = links
            owners[identifier] = section["id"]
    covered = {link["passage_id"] for links in locations.values() for link in links
               if location_resolved(link)}
    unavailable = {key for links in locations.values() for link in links
                   if not location_resolved(link) for key in link["affected_passage_ids"]}
    audit_check(set(sources) - unavailable <= covered, "passage_without_decomposition")
    coverage = check_source_coverage(sources, locations)
    audit_check(not coverage["uncovered_fragments"], "description_source_gap", "$.sections",
                uncovered_fragments=coverage["uncovered_fragments"])
    return {"source_locations": locations, "unit_sections": owners, **coverage,
            **source_alignment(locations), "meaning_assessed": False}


def check_unknown_marker_presence(
    core: dict,
    placements: list[dict],
    selected: dict,
    source_audit: dict | None = None,
) -> dict:
    """Check referenced literal presence, never semantic interpretation or counts."""
    from spo_legal.translation.assembly import has_unknown

    labels = core["objects"]
    records = {item["id"]: item for section in core["sections"]
               for container in ("statements", "groups") for item in section[container]}
    passages = {p["id"]: p["text"] for p in selected["passages"]}
    unresolved = set(source_audit["unresolved_source_units"]) if source_audit is not None else set()
    unknown_units = []
    if source_audit is not None:
        for unit in placements:
            identifier = unit["unit_id"]
            if identifier in unresolved:
                skip_check("unknown_marker_unrepresented", f"$.units.{identifier}",
                           "unresolved_source_alignment")
                continue
            links = source_audit["source_locations"][identifier]
            if any("_unk_" in passages[p["passage_id"]][p["start"]:p["end"]] for p in links):
                unknown_units.append(identifier)
                members = [item["id"] for container in ("statements", "groups") for item in unit[container]]
                audit_check(any(has_unknown(key, labels, records, set()) for key in members),
                            "unknown_marker_unrepresented", "$.placements", unit_id=identifier)
    unknown_sections = []
    for fixed, section in zip(section_layout(selected), core["sections"]):
        if source_audit is not None and not any(
            source_audit["unit_sections"][key] == fixed["id"] for key in unresolved
        ):
            continue
        if any("_unk_" in passages[key] for key in fixed["passage_ids"]):
            unknown_sections.append(fixed["id"])
            audit_check(any(has_unknown(s["id"], labels, records, set()) for s in section["statements"]),
                        "unknown_marker_unrepresented", "$.sections", section_id=fixed["id"])
    return {"unknown_marker_units": unknown_units, "unknown_marker_sections": unknown_sections}
