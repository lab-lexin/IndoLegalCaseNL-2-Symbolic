"""Serialize supplied property trees without deciding relationships from source text."""

from __future__ import annotations

import json
import math
import re
import unicodedata
from copy import deepcopy

from spo_legal.translation.checks.structure import readable_id, record, require, string


def compile_trees(
    trees: dict,
    *,
    root_ids: list[str],
    object_ids: set[str],
) -> tuple[list[dict], dict[str, list[str]]]:
    """Create stable SPO/group IDs, preserving unit ownership and explicit operators.

    AND combines all member contents. Each complex OR alternative gets its own AND
    bundle so its properties cannot become independent alternatives. Content refs
    reuse another root's compiled contents; event-ID links stay ordinary SPO edges.
    No antecedent, predicate, scope or missing connection is inferred here.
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
        require(bool(members), "empty_compiled_group", path)
        key = (unit, operator, tuple(members))
        if key not in groups:
            identifier = allocate("g")
            groups[key] = identifier
            placements[unit]["groups"].append({
                "id": identifier, "operator": operator.upper(), "members": members,
            })
        return trace(groups[key], path)

    def combine(unit: str, operator: str, branches: list[list[str]], path: str) -> list[str]:
        for index, branch in enumerate(branches):
            require(bool(branch), "empty_conjunction_branch", f"{path}.{operator}[{index}]")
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

    def root(identifier: str) -> list[str]:
        if identifier in completed:
            return completed[identifier]
        require(identifier not in active, "cyclic_content_reference", f"$.trees.{identifier}")
        active.add(identifier)
        tree = trees[identifier]
        completed[identifier] = [] if tree is None else content(
            identifier, tree, f"$.trees.{identifier}",
        )
        active.remove(identifier)
        return completed[identifier]

    for identifier in placements:
        root(identifier)
    return list(placements.values()), record_sources


def declare_values(
    placements: list[dict],
    new_objects: dict,
    reserved: set[str],
    record_paths: dict[str, str],
) -> list[dict]:
    """Check staged endpoint syntax and promote only explicit {value: text} targets.

    Allocation does not merge entities or literals. Raw undeclared string IDs remain
    errors for the shared validator, rather than being silently blessed as objects.
    """
    audit = []
    for placement in placements:
        statements = placement["statements"]
        for statement in statements:
            path = record_paths[statement["id"]]
            triple = statement["spo"]
            readable_id(triple[0], path + ".spo[0]")
            string(triple[1], path + ".spo[1]")
            value = triple[2]
            if isinstance(value, str):
                readable_id(value, path + ".spo[2]")
            elif value is not None and not isinstance(value, dict):
                require(type(value) in (int, float), "expected_id_number_value_or_null",
                        path + ".spo[2]", record_id=statement["id"])
                require(type(value) is int or math.isfinite(value), "nonfinite_number",
                        path + ".spo[2]", record_id=statement["id"])
            if not isinstance(value, dict):
                continue
            record(value, {"value"}, set(), path + ".spo[2]")
            string(value["value"], path + ".spo[2].value")
            label = value["value"]
            ascii_text = unicodedata.normalize("NFKD", label).encode("ascii", "ignore").decode()
            slug = re.sub(r"[^a-z0-9]+", "_", ascii_text.lower()).strip("_")[:48].rstrip("_")
            base = "value_" + (slug or "unknown")
            identifier, suffix = base, 2
            while identifier in reserved:
                identifier = f"{base}_{suffix}"
                suffix += 1
            reserved.add(identifier)
            new_objects[identifier] = label
            triple[2] = identifier
            audit.append({"statement_id": statement["id"], "object_id": identifier,
                          "value": label})
    return audit


def finish_tree_translation(
    trees: dict,
    labels: dict,
    pending_ids: set[str],
    selected: dict,
    root_sections: dict[str, str],
    concerns: list[str],
    source_audit: dict | None = None,
) -> tuple[dict, dict]:
    """Compile once, declare explicit literals, then report retention and SR validity."""
    from spo_legal.translation.assembly import assemble_graph
    from spo_legal.translation.checks.preservation import require_preservation
    from spo_legal.translation.checks.source import check_unknown_marker_presence
    from spo_legal.translation.shared.prepared import section_layout

    reserved = set(labels) | pending_ids | set(root_sections)
    placements, sources = compile_trees(trees, root_ids=list(root_sections), object_ids=reserved)
    record_paths = {}
    for index, placement in enumerate(placements):
        for offset, statement in enumerate(placement["statements"]):
            record_paths[statement["id"]] = f"$.placements[{index}].statements[{offset}]"
        reserved.update(item["id"] for kind in ("statements", "groups") for item in placement[kind])
    literal_objects = {}
    declarations = declare_values(placements, literal_objects, reserved, record_paths)
    complete_labels = {**labels, **literal_objects}
    preservation = require_preservation(placements, trees, complete_labels)
    core, mappings = assemble_graph(complete_labels, placements, section_layout(selected),
                                    root_sections, concerns)
    mappings.update(check_unknown_marker_presence(core, placements, selected, source_audit))
    artifacts = {
        "compiled.json": {"placements": placements, "record_sources": sources},
        "declarations.json": {"values": declarations},
        "inspection.json": preservation,
        "mappings.json": mappings,
    }
    if not mappings["final_structure"]["valid"]:
        artifacts["candidate.json"] = core
    return core, artifacts
