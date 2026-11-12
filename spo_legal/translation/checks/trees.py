"""Inspect semantic property trees; literal declarations belong to the compiler."""

from __future__ import annotations

from typing import Any

from spo_legal.translation.checks.structure import (
    issues,
    readable_id,
    record,
    require,
    string,
)


def inspect_trees(
    output: Any,
    *,
    root_sections: dict[str, str],
    objects: dict,
    source_audit: dict | None = None,
) -> dict:
    """Check shape and root membership; collect pending identities without guessing.

    A node's readable ID is its name. An optional note adds source-supported context;
    it is neither a mandatory object label nor a replacement for the division summary.
    """
    record(output, {"trees"}, {"issues"}, "$")
    issues(output)
    roots = root_sections
    require(isinstance(output["trees"], dict), "expected_tree_dictionary", "$.trees")
    require(output["trees"].keys() == roots.keys(), "changed_description_roots", "$.trees",
            missing_ids=sorted(roots.keys() - output["trees"].keys()),
            extra_ids=sorted(output["trees"].keys() - roots.keys()))
    uses: dict[str, list[str]] = {}
    content_references = []
    root_locations = source_audit["source_locations"] if source_audit is not None else {}

    def remember(identifier: str, path: str) -> None:
        readable_id(identifier, path)
        require(identifier not in roots, "description_id_is_semantic_id", path,
                node_id=identifier)
        uses.setdefault(identifier, []).append(path)

    def target(value: Any, path: str) -> None:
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
            if edge[1] is not None:
                target(edge[1], edge_path + "[1]")

    def content(value: Any, path: str, owner: str, *, reference: bool = True) -> None:
        """Conjoin complete node contents, never bare participants."""
        require(isinstance(value, dict), "expected_content_expression", path)
        if "id" in value:
            node(value, path)
            return
        if "ref" in value:
            require(reference, "bare_root_content_reference", path)
            record(value, {"ref"}, set(), path)
            identifier = value["ref"]
            require(isinstance(identifier, str) and identifier in roots,
                    "unknown_content_reference", path + ".ref")
            require(roots[identifier] == roots[owner],
                    "content_reference_in_other_section", path + ".ref")
            require(output["trees"][identifier] is not None,
                    "content_reference_to_heading", path + ".ref")
            content_references.append({"from": owner, "to": identifier, "path": path + ".ref"})
            return
        operator = "and" if "and" in value else "or"
        record(value, {operator}, set(), path)
        members = value[operator]
        require(isinstance(members, list) and len(members) >= 2,
                "invalid_content_conjunction", path + "." + operator)
        for index, member in enumerate(members):
            content(member, f"{path}.{operator}[{index}]", owner)

    for identifier in roots:
        tree = output["trees"][identifier]
        if tree is not None:
            content(tree, f"$.trees.{identifier}", identifier, reference=False)
    dependencies = {identifier: [] for identifier in roots}
    for link in content_references:
        dependencies[link["from"]].append(link)
    finished, active = set(), set()

    def check_references(identifier: str) -> None:
        if identifier in finished:
            return
        active.add(identifier)
        for link in dependencies[identifier]:
            require(link["to"] not in active, "cyclic_content_reference", link["path"])
            check_references(link["to"])
        active.remove(identifier)
        finished.add(identifier)

    for identifier in roots:
        check_references(identifier)
    pending = {identifier: paths for identifier, paths in uses.items()
               if identifier not in objects}
    return {
        "source_locations": root_locations, "content_references": content_references,
        "pending_objects": pending, "meaning_assessed": False,
        "source_spans_checked": source_audit is not None and source_audit["source_alignment_complete"],
        "source_alignment_reused": source_audit is not None,
        **({key: source_audit[key] for key in (
            "source_alignment_complete", "unresolved_source_units", "unresolved_source_links",
        )} if source_audit is not None else {}),
    }
