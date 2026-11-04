"""Inspect semantic property trees; object declarations belong to encoding."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from .contracts import issues, readable_id, record, require, string
from .decomposition import _locate_fragments, walk_units
from .scopes import section_layout


def inspect_trees(output: Any, data: dict) -> dict:
    """Check shape and root membership; collect pending identities without guessing.

    A node's readable ID is its name. An optional note adds source-supported context;
    it is neither a mandatory object label nor a replacement for the division summary.
    """
    record(output, {"trees"}, {"issues"}, "$")
    issues(output)
    roots = {unit["id"]: (section["id"], unit)
             for section in data["division"]["sections"] for unit in section["units"]}
    require(isinstance(output["trees"], dict), "expected_tree_dictionary", "$.trees")
    require(output["trees"].keys() == roots.keys(), "changed_description_roots", "$.trees",
            missing_ids=sorted(roots.keys() - output["trees"].keys()),
            extra_ids=sorted(output["trees"].keys() - roots.keys()))
    uses: dict[str, list[str]] = {}
    root_nodes, root_locations = {}, {}
    sources = {item["id"]: item["text"] for item in data["passages"]}
    layout = {item["id"]: item for item in section_layout(data)}

    def remember(identifier: str, path: str) -> None:
        readable_id(identifier, path)
        require(identifier not in roots, "description_id_is_semantic_id", path,
                node_id=identifier)
        uses.setdefault(identifier, []).append(path)

    def target(value: Any, path: str) -> None:
        if value is None:
            return
        if isinstance(value, str):
            remember(value, path)
            return
        require(isinstance(value, dict), "invalid_tree_target", path)
        if "id" in value:
            node(value, path)
        elif "value" in value:
            record(value, {"value"}, set(), path)
            string(value["value"], path + ".value")
        else:
            operator = "and" if "and" in value else "or"
            record(value, {operator}, set(), path)
            members = value[operator]
            require(isinstance(members, list) and len(members) >= 2,
                    "invalid_tree_conjunction", path + "." + operator)
            for index, member in enumerate(members):
                target(member, f"{path}.{operator}[{index}]")

    def node(value: Any, path: str) -> None:
        record(value, {"id", "edges"}, {"note"}, path)
        remember(value["id"], path + ".id")
        if "note" in value:
            string(value["note"], path + ".note")
        require(isinstance(value["edges"], list), "expected_edges_array", path + ".edges",
                node_id=value["id"])
        for index, edge in enumerate(value["edges"]):
            edge_path = f"{path}.edges[{index}]"
            require(isinstance(edge, list) and len(edge) == 2,
                    "expected_relation_target_pair", edge_path, node_id=value["id"])
            string(edge[0], edge_path + "[0]")
            target(edge[1], edge_path + "[1]")

    for identifier, (section_id, description) in roots.items():
        root_locations[identifier] = _locate_fragments(
            description["source_fragments"], sources, layout[section_id]["passage_ids"],
            f"$.division.{identifier}",
        )
        tree = output["trees"][identifier]
        if tree is not None:
            node(tree, f"$.trees.{identifier}")
        root_nodes[identifier] = tree["id"] if tree is not None else None
    pending = {identifier: paths for identifier, paths in uses.items()
               if identifier not in data["referents"]}
    return {
        "root_nodes": root_nodes, "source_locations": root_locations,
        "pending_objects": pending, "meaning_assessed": False,
    }


def declare_values(encoded: dict, reserved: set[str], record_paths: dict[str, str]) -> list[dict]:
    """Promote only explicit {value: text} targets; never guess missing ID labels.

    Allocation does not merge entities or literals. Raw undeclared string IDs remain
    errors for the shared validator, rather than being silently blessed as objects.
    """
    audit = []
    for section in encoded["sections"]:
        statements = (item for unit in walk_units(section["units"])
                      for item in unit["statements"])
        for statement in statements:
            path = record_paths[statement["id"]]
            triple = statement["spo"]
            require(isinstance(triple[0], str), "expected_subject_id", path + ".spo[0]",
                    record_id=statement["id"])
            string(triple[1], path + ".spo[1]")
            value = triple[2]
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
            encoded["new_objects"][identifier] = label
            triple[2] = identifier
            audit.append({"statement_id": statement["id"], "object_id": identifier,
                          "value": label})
    return audit
