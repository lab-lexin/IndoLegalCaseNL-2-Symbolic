"""Package compiled records into the fixed final sections; never interpret source text."""

from __future__ import annotations

from copy import deepcopy

from spo_legal.checks.final_sr.structure import validate
from spo_legal.checks.policy import FINAL_SR_BOUNDARY
from spo_legal.representation.schema import SECTION_SCHEMA_VERSION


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
    structure = validate(core, expected_version=SECTION_SCHEMA_VERSION)
    for error in structure["errors"]:
        error["boundary"] = FINAL_SR_BOUNDARY
    mappings = {
        "unit_statements": {p["unit_id"]: [s["id"] for s in p["statements"]] for p in placements},
        "unit_groups": {p["unit_id"]: [g["id"] for g in p["groups"]] for p in placements},
        "unit_sections": dict(root_sections),
        "parent_units": dict.fromkeys(root_sections),
        "unmapped_units": [p["unit_id"] for p in placements if not p["statements"] and not p["groups"]],
        "final_structure": {**structure, "meaning_assessed": False},
        "issues": list(concerns), "ids_normalized": False, "meaning_assessed": False,
    }
    return core, mappings
