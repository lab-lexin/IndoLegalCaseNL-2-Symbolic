"""Declare explicit ``{"value": text}`` targets as literal objects with fresh IDs.

Allocation never merges entities or literals. IDs left undeclared are handled at
acceptance by ``checks/final_sr/repairs.py``, the same for every workflow.
"""

from __future__ import annotations

from spo_legal.checks.compilation import check_statement_endpoints
from spo_legal.checks.final_sr.repairs import literal_object_id


def declare_values(
    placements: list[dict],
    new_objects: dict,
    reserved: set[str],
    record_paths: dict[str, str],
) -> list[dict]:
    """Check endpoint syntax, then promote only explicit literal targets."""
    audit = []
    for placement in placements:
        for statement in placement["statements"]:
            check_statement_endpoints(statement, record_paths[statement["id"]])
            triple = statement["spo"]
            value = triple[2]
            if not isinstance(value, dict):
                continue
            label = value["value"]
            identifier = literal_object_id(label, reserved)
            new_objects[identifier] = label
            triple[2] = identifier
            audit.append({"statement_id": statement["id"], "object_id": identifier,
                          "value": label})
    return audit
