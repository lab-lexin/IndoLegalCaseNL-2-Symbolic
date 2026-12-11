"""📝 Literal ``_unk_`` presence in the compiled SR, never its meaning or count.

``unknown_marker_unrepresented``: the source text of a unit (or a section)
contains ``_unk_`` (an unreadable word in the judgment) but none of its
statements or labels does. The SR is used unchanged; the judge sees the omission.
"""

from __future__ import annotations

from typing import Any

from spo_legal.checks.policy import FINAL_SR_BOUNDARY, diagnose, skip_check
from spo_legal.inputs.prepared import section_layout


def _has_unknown_marker(identifier: Any, labels: dict, records: dict, seen: set) -> bool:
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
            or _has_unknown_marker(spo[0], labels, records, seen)
            or _has_unknown_marker(spo[2], labels, records, seen)
        )
    members = item.get("members", [])
    return isinstance(members, list) and any(
        _has_unknown_marker(member, labels, records, seen) for member in members
    )


def check_unknown_marker_presence(
    core: dict,
    placements: list[dict],
    selected: dict,
    source_audit: dict | None = None,
) -> dict:
    """Check referenced literal presence, never semantic interpretation or counts."""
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
            if identifier not in source_audit["source_locations"]:
                skip_check("unknown_marker_unrepresented", f"$.units.{identifier}",
                           "unit_not_from_division")
                continue
            links = source_audit["source_locations"][identifier]
            if any("_unk_" in passages[p["passage_id"]][p["start"]:p["end"]] for p in links):
                unknown_units.append(identifier)
                members = [item["id"] for container in ("statements", "groups") for item in unit[container]]
                diagnose(any(_has_unknown_marker(key, labels, records, set()) for key in members),
                            "unknown_marker_unrepresented", "$.placements", unit_id=identifier,
                            boundary=FINAL_SR_BOUNDARY)
    unknown_sections = []
    for fixed, section in zip(section_layout(selected), core["sections"]):
        if source_audit is not None and not any(
            source_audit["unit_sections"][key] == fixed["id"] for key in unresolved
        ):
            continue
        if any("_unk_" in passages[key] for key in fixed["passage_ids"]):
            unknown_sections.append(fixed["id"])
            diagnose(any(_has_unknown_marker(s["id"], labels, records, set()) for s in section["statements"]),
                        "unknown_marker_unrepresented", "$.sections", section_id=fixed["id"],
                        boundary=FINAL_SR_BOUNDARY)
    return {"unknown_marker_units": unknown_units, "unknown_marker_sections": unknown_sections}
