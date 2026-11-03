"""Collect the model's nested SPO records into SR v0.2 without semantic extraction."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from ...representation.schema import SECTION_SCHEMA_VERSION, validate
from .contracts import issues, require
from .decomposition import walk_units
from .scopes import section_layout


def _has_unknown(identifier: Any, labels: dict, records: dict, seen: set) -> bool:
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


def assemble_graph(output: dict, resolved: dict, inspection: dict) -> tuple[dict, dict]:
    """Flatten checked units and preserve every readable entity/statement identity.

    Full core validity is reported here and remains enforced by the shared run
    controller, retaining its existing explicitly enabled final-reference repair path.
    """
    labels = {
        key: value["label"] for key, value in resolved["referents"].items()
    }
    require(not resolved["referents"].keys() & output["new_objects"].keys(),
            "redeclared_referent")
    labels.update(deepcopy(output["new_objects"]))
    sections, records, units = [], {}, {}
    for section, prepared in zip(output["sections"], section_layout(resolved)):
        statements, groups = [], []
        for unit in walk_units(section["units"]):
            units[unit["id"]] = unit
            statements.extend(deepcopy(unit["statements"]))
            groups.extend(deepcopy(unit["groups"]))
        for item in statements + groups:
            records[item["id"]] = item
        sections.append({"id": prepared["id"],
                         "heading": prepared["heading"] or "Uraian pertimbangan",
                         "statements": statements, "groups": groups})

    unknown_units = []
    for identifier, unit in units.items():
        if any("_unk_" in fragment["text"] for fragment in unit["source_fragments"]):
            unknown_units.append(identifier)
            descendants = list(walk_units([unit]))
            supported = [item["id"] for child in descendants
                         for container in ("statements", "groups") for item in child[container]]
            require(any(_has_unknown(member, labels, records, set()) for member in supported),
                    "unknown_marker_unrepresented", identifier)
    core = {"objects": labels, "sections": sections}
    mappings = {
        "unit_statements": deepcopy(inspection["unit_statements"]),
        "unit_groups": deepcopy(inspection["unit_groups"]),
        "unit_sections": deepcopy(inspection["unit_sections"]),
        "parent_units": deepcopy(inspection["parent_units"]),
        "unmapped_units": [key for key in units if not inspection["unit_statements"][key]
                           and not inspection["unit_groups"][key]],
        "unknown_marker_units": unknown_units,
        "final_structure": {
            **validate(core, expected_version=SECTION_SCHEMA_VERSION),
            "meaning_assessed": False,
        },
        "issues": issues(output), "ids_normalized": False, "meaning_assessed": False,
    }
    return core, mappings
