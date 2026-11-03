"""Inspect compact semantic trees and declare explicitly marked literal values."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from .contracts import issues, readable_id, record, require, string
from .decomposition import _locate_fragments
from .scopes import section_layout


def inspect_trees(output: Any, data: dict) -> dict:
    """Check identities/evidence, not the truth or completeness of semantic edges.

    Property order is immaterial. Source order remains in the description roots;
    source excerpts are a separate trace, not semantic children with ordered spans.
    """
    record(output, {"trees", "sources"}, {"issues"}, "$")
    issues(output)
    roots = {unit["id"]: (section["id"], unit)
             for section in data["division"]["sections"] for unit in section["units"]}
    require(isinstance(output["trees"], dict) and output["trees"].keys() == roots.keys(),
            "changed_description_roots")
    require(isinstance(output["sources"], dict), "expected_source_dictionary")
    inventory = data["referents"]
    objects, references, node_sections, root_locations = {}, [], {}, {}
    nested_ids, defined_ids = set(), set()
    sources = {item["id"]: item["text"] for item in data["passages"]}
    layout = {item["id"]: item for item in section_layout(data)}

    def target(value: Any, section_id: str) -> None:
        if value is None:
            return  # Genuinely unary predicate; semantic appropriateness needs review.
        if isinstance(value, str):
            readable_id(value, "$.edges.target")
            references.append(value)
            return
        require(isinstance(value, dict), "invalid_tree_target")
        if "id" in value:
            node(value, section_id, nested=True)
        elif "value" in value:
            record(value, {"value"}, set(), "$.edges.target")
            string(value["value"], "$.value")
        else:
            operator = "and" if "and" in value else "or"
            record(value, {operator}, set(), "$.edges.target")
            members = value[operator]
            require(isinstance(members, list) and len(members) >= 2, "invalid_tree_conjunction")
            for member in members:
                target(member, section_id)

    def node(value: Any, section_id: str, *, nested: bool = False) -> None:
        record(value, {"id", "edges"}, {"description"}, "$.trees.node")
        identifier = value["id"]
        readable_id(identifier, "$.trees.node.id")
        require(identifier not in roots, "description_id_is_semantic_id")
        if "description" in value:
            string(value["description"], "$.trees.node.description")
        if identifier not in inventory:
            require(identifier not in defined_ids, "duplicate_tree_definition")
            require("description" in value, "missing_tree_object_description")
            objects[identifier] = value["description"]
        defined_ids.add(identifier)
        node_sections.setdefault(identifier, set()).add(section_id)
        if nested:
            nested_ids.add(identifier)
        require(isinstance(value["edges"], list), "expected_edges_array")
        for edge in value["edges"]:
            require(isinstance(edge, list) and len(edge) == 2, "expected_relation_target_pair")
            string(edge[0], "$.edges.predicate")
            target(edge[1], section_id)

    for identifier, (section_id, description) in roots.items():
        root_locations[identifier] = _locate_fragments(
            description["source_fragments"], sources, layout[section_id]["passage_ids"], identifier,
        )
        tree = output["trees"][identifier]
        if tree is not None:
            node(tree, section_id)
    known = set(inventory) | defined_ids
    require(all(identifier in known for identifier in references), "unknown_tree_reference")
    require(nested_ids <= output["sources"].keys(), "missing_nested_node_source")
    require(output["sources"].keys() <= defined_ids, "unknown_trace_node")
    locations = {}
    for identifier, fragments in output["sources"].items():
        # Entity properties may be stated in several sections; keep all their evidence.
        allowed = [p["id"] for p in data["passages"] if any(
            p["id"] in layout[section_id]["passage_ids"]
            for section_id in node_sections[identifier]
        )]
        locations[identifier] = _locate_fragments(fragments, sources, allowed, identifier)
    return {
        "objects": objects, "root_source_locations": root_locations,
        "node_source_locations": locations,
        "node_sections": {key: sorted(value) for key, value in node_sections.items()},
        "meaning_assessed": False,
    }


def declare_values(encoded: dict, reserved: set[str]) -> list[dict]:
    """Promote only explicit {value: text} targets; never guess missing ID labels.

    Allocation does not merge entities or literals. Raw undeclared string IDs remain
    errors for the shared validator, rather than being silently blessed as objects.
    """
    audit = []
    for section in encoded["sections"]:
        for statement in section["statements"]:
            triple = statement["spo"]
            require(isinstance(triple[0], str), "expected_subject_id")
            string(triple[1], "$.spo[1]")
            value = triple[2]
            if not isinstance(value, dict):
                continue
            record(value, {"value"}, set(), "$.spo[2]")
            string(value["value"], "$.spo[2].value")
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
