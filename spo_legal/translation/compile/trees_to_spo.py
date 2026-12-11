"""Serialize supplied property trees into SPO statements and AND/OR groups.

No relationship is decided from source text here: only explicit tree edges and
operators are serialized. Compile-time checks live in ``checks/compilation.py``.
"""

from __future__ import annotations

import json
from copy import deepcopy

from spo_legal.checks.compilation import (
    require_acyclic_root,
    require_nonempty_branches,
    require_nonempty_group,
)
from spo_legal.checks.policy import ContractError, repair_failure


def compile_trees(
    trees: dict,
    *,
    root_ids: list[str],
    object_ids: set[str],
) -> tuple[list[dict], dict[str, list[str]], list[str]]:
    """Create stable SPO/group IDs, preserving unit ownership and explicit operators.

    AND combines all member contents. Each complex OR alternative gets its own AND
    bundle so its properties cannot become independent alternatives. Content refs
    reuse another root's compiled contents; event-ID links stay ordinary SPO edges.
    No antecedent, predicate, scope or missing connection is inferred here.

    A unit that fails a compile check is emptied and returned in ``dropped``
    (🔧 ``unit_dropped``); a unit whose ``ref`` reaches it is dropped with it.
    """
    placements = {
        identifier: {"unit_id": identifier, "statements": [], "groups": []}
        for identifier in root_ids
    }
    reserved = set(object_ids) | set(placements)
    counters = {"s": 0, "g": 0}
    record_sources: dict[str, list[str]] = {}
    statements, groups = {}, {}
    completed: dict[str, list[str]] = {}
    active: set[str] = set()

    def allocate(prefix: str) -> str:
        while True:
            counters[prefix] += 1
            identifier = f"{prefix}_{counters[prefix]:06d}"
            if identifier not in reserved:
                reserved.add(identifier)
                return identifier

    def trace(identifier: str, path: str) -> str:
        locations = record_sources.setdefault(identifier, [])
        if path not in locations:
            locations.append(path)
        return identifier

    def statement(unit: str, subject: str, predicate: str, value: object, path: str) -> str:
        triple = [subject, predicate, value]
        key = (unit, json.dumps(triple, ensure_ascii=False, sort_keys=True))
        if key not in statements:
            identifier = allocate("s")
            statements[key] = identifier
            placements[unit]["statements"].append({"id": identifier, "spo": deepcopy(triple)})
        return trace(statements[key], path)

    def group(unit: str, operator: str, members: list[str], path: str) -> str:
        members = list(dict.fromkeys(members))
        require_nonempty_group(members, path)
        key = (unit, operator, tuple(members))
        if key not in groups:
            identifier = allocate("g")
            groups[key] = identifier
            placements[unit]["groups"].append({
                "id": identifier, "operator": operator.upper(), "members": members,
            })
        return trace(groups[key], path)

    def combine(unit: str, operator: str, branches: list[list[str]], path: str) -> list[str]:
        require_nonempty_branches(operator, branches, path)
        if operator == "and":
            members = [identifier for branch in branches for identifier in branch]
        else:
            members = [
                branch[0] if len(branch) == 1 else group(
                    unit, "and", branch, f"{path}.or[{index}]",
                )
                for index, branch in enumerate(branches)
            ]
        return [group(unit, operator, members, path)]

    def target(unit: str, subject: str, predicate: str, value: object, path: str) -> list[str]:
        if isinstance(value, dict) and "id" in value:
            return [statement(unit, subject, predicate, value["id"], path),
                    *node(unit, value, path)]
        if isinstance(value, dict) and "value" not in value:
            operator = "and" if "and" in value else "or"
            branches = [
                target(unit, subject, predicate, member, f"{path}.{operator}[{index}]")
                for index, member in enumerate(value[operator])
            ]
            return combine(unit, operator, branches, path)
        return [statement(unit, subject, predicate, value, path)]

    def node(unit: str, value: dict, path: str) -> list[str]:
        result = []
        for index, (predicate, endpoint) in enumerate(value["edges"]):
            result.extend(target(unit, value["id"], predicate, endpoint,
                                 f"{path}.edges[{index}]"))
        return list(dict.fromkeys(result))

    def content(unit: str, value: dict, path: str) -> list[str]:
        if "id" in value:
            return node(unit, value, path)
        if "ref" in value:
            return root(value["ref"])
        operator = "and" if "and" in value else "or"
        branches = [
            content(unit, member, f"{path}.{operator}[{index}]")
            for index, member in enumerate(value[operator])
        ]
        return combine(unit, operator, branches, path)

    failed: dict[str, ContractError] = {}

    def reset(unit: str) -> None:
        """Forget every record a failed unit had started to compile."""
        placements[unit]["statements"].clear()
        placements[unit]["groups"].clear()
        for cache in (statements, groups):
            for key in [key for key in cache if key[0] == unit]:
                record_sources.pop(cache.pop(key), None)

    def root(identifier: str) -> list[str]:
        if identifier in completed:
            return completed[identifier]
        if identifier in failed:
            raise failed[identifier]
        require_acyclic_root(identifier, active)
        active.add(identifier)
        tree = trees[identifier]
        try:
            completed[identifier] = [] if tree is None else content(
                identifier, tree, f"$.trees.{identifier}",
            )
        except ContractError as error:
            failed[identifier] = error
            reset(identifier)
            raise
        finally:
            active.discard(identifier)
        return completed[identifier]

    dropped = []
    for identifier in placements:
        try:
            root(identifier)
        except ContractError as error:
            repair_failure(error, action="unit_dropped", unit_id=identifier)
            dropped.append(identifier)
    return list(placements.values()), record_sources, dropped
