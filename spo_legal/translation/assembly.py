"""Package compiled records into the final SR; never interpret source text."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from spo_legal.representation.schema import SECTION_SCHEMA_VERSION, validate


def has_unknown(identifier: Any, labels: dict, records: dict, seen: set) -> bool:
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
            or has_unknown(spo[0], labels, records, seen)
            or has_unknown(spo[2], labels, records, seen)
        )
    members = item.get("members", [])
    return isinstance(members, list) and any(
        has_unknown(member, labels, records, seen) for member in members
    )



def assemble_graph(labels: dict, placements: list[dict], sections: list[dict],
                   root_sections: dict[str, str], concerns: list[str]) -> tuple[dict, dict]:
    """Keep supplied section order and compiler record ownership."""
    output_sections = []
    for section in sections:
        owned = [item for item in placements if root_sections[item["unit_id"]] == section["id"]]
        output_sections.append({
            "id": section["id"], "heading": section["heading"] or "Uraian pertimbangan",
            "statements": [deepcopy(s) for item in owned for s in item["statements"]],
            "groups": [deepcopy(g) for item in owned for g in item["groups"]],
        })
    core = {"objects": deepcopy(labels), "sections": output_sections}
    mappings = {
        "unit_statements": {p["unit_id"]: [s["id"] for s in p["statements"]] for p in placements},
        "unit_groups": {p["unit_id"]: [g["id"] for g in p["groups"]] for p in placements},
        "unit_sections": dict(root_sections),
        "parent_units": dict.fromkeys(root_sections),
        "unmapped_units": [p["unit_id"] for p in placements if not p["statements"] and not p["groups"]],
        "final_structure": {**validate(core, expected_version=SECTION_SCHEMA_VERSION),
                            "meaning_assessed": False},
        "issues": list(concerns), "ids_normalized": False, "meaning_assessed": False,
    }
    return core, mappings
