"""Identity-cluster structure shared by the registry and final symbolic core."""

from __future__ import annotations

from typing import Any


def coreference_schema() -> dict:
    """Portable shape only; membership, overlap and ID collisions are checked locally."""
    return {"type": "object", "additionalProperties": {
        "type": "array", "minItems": 2,
        "items": {"type": "string", "minLength": 1},
    }}


def coreference_errors(
    groups: Any, objects: dict, *, reserved_ids=(), path: str = "$.coreference_groups",
) -> list[dict]:
    """Check cluster membership, never whether two referents truly have one identity."""
    errors = []
    if not isinstance(groups, dict):
        return [{"path": path, "code": "expected_coreference_dictionary"}]
    used = {}
    reserved = set(reserved_ids) | set(objects)
    for identifier, members in groups.items():
        location = f"{path}.{identifier}"
        if not isinstance(identifier, str) or not identifier.strip():
            errors.append({"path": location, "code": "expected_coreference_id"})
        elif identifier in reserved:
            errors.append({"path": location, "code": "coreference_id_collision"})
        if not isinstance(members, list) or len(members) < 2:
            errors.append({"path": location, "code": "coreference_requires_two_members"})
            continue
        local = set()
        for index, member in enumerate(members):
            member_path = f"{location}[{index}]"
            if not isinstance(member, str) or not member.strip():
                errors.append({"path": member_path, "code": "expected_object_id"})
                continue
            if member not in objects:
                errors.append({"path": member_path, "code": "unknown_coreference_object", "reference": member})
            if member in local:
                errors.append({"path": member_path, "code": "duplicate_coreference_member"})
            elif member in used:
                errors.append({"path": member_path, "code": "overlapping_coreference_groups",
                               "other_group": used[member]})
            local.add(member)
            used[member] = identifier
    return errors


def identity_membership(groups: dict) -> dict[str, str]:
    """Map validated object IDs to cluster IDs; ungrouped objects remain unasserted."""
    return {member: identifier for identifier, members in groups.items() for member in members}


def lost_identity_links(previous: dict, current: dict) -> list[str]:
    """A final registry may extend/join established clusters, but may not split them."""
    membership = identity_membership(current)
    return [identifier for identifier, members in previous.items()
            if any(member not in membership for member in members)
            or len({membership.get(member) for member in members}) != 1]
