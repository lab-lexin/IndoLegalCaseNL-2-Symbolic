"""Unpack: the property trees, one per description unit.

Shared by every unpacking variant: a3 Unpack, a2 Unpack+Label, b1 (per section),
c1 (draft and expansion) and a1's Direct trees. Read top to bottom:

1. **Whole response** 🛑 ``trees`` is a dictionary.
2. **Which units** 🔧 ``changed_description_roots``: trees are matched to the
   Division units by key.

   - a unit without a tree stays, with no statements (``missing_units``);
     e.g. Division made ``d_a1_u2_10``, Unpack wrote no tree for it;
   - an extra tree is kept in the section its key names
     (``d_a1_u2_2_nested_event`` → section ``a1_u2``), otherwise dropped.

3. **Each unit's tree** 🛑 shape rules, but an error drops *only that unit*
   (🔧 ``unit_dropped``), never the whole response:

   - a node is ``{"id", "edges", "note"?}``; each edge is ``[relation, target]``;
   - a target is an ID, a nested node, ``{"value": text}``, an AND/OR of at
     least two targets, or ``null``;
   - IDs are readable (🔧 spelling normalised) and never a unit ID
     (``description_id_is_semantic_id``);
   - ``{"ref": unit}`` points at a unit with content in the same section.

4. **Across units** 🔧 a unit pointing at a dropped unit is dropped too; a cycle
   of ``ref``s drops the unit that closes it. 🛑 if no unit with content is left.

IDs used in the kept trees but not yet labelled become ``pending_objects``,
which the Labels call (or a1's own ``objects``) must name. c1's draft is checked
the same way; a dropped unit's ``{"pending": id}`` slots are dropped with it.
"""

from __future__ import annotations

from typing import Any

from spo_legal.checks.fields import issues, readable_id, record, string
from spo_legal.checks.policy import ContractError, repair, repair_failure, require


def inspect_trees(
    output: Any,
    *,
    root_sections: dict[str, str],
    objects: dict,
    source_audit: dict | None = None,
    allow_pending: bool = False,
) -> tuple[dict, dict]:
    """Returns the clean trees (dropped units are ``None``) and the inspection report.

    A node's readable ID is its name. An optional note adds source-supported context;
    it is neither a mandatory object label nor a replacement for the division summary.
    """
    record(output, {"trees"}, {"issues"}, "$")
    issues(output)
    supplied = output["trees"]
    require(isinstance(supplied, dict), "expected_tree_dictionary", "$.trees")
    roots, matching = _match_units(supplied, root_sections)

    pending_targets: dict[str, dict[str, str]] = {}
    clean: dict[str, Any] = {}
    uses: dict[str, dict[str, list[str]]] = {}
    links: dict[str, list[dict]] = {}
    dropped: list[str] = []

    def drop(unit: str, code: str, path: str, **details: Any) -> None:
        repair(code, path, action="unit_dropped", unit_id=unit, **details)
        dropped.append(unit)
        clean[unit] = None

    for unit in roots:
        tree = supplied.get(unit)
        if tree is None:
            clean[unit] = None
            continue
        walker = _TreeWalker(unit, roots, supplied, allow_pending, pending_targets)
        try:
            clean[unit] = walker.content(tree, f"$.trees.{unit}", reference=False)
        except ContractError as error:
            repair_failure(error, action="unit_dropped", unit_id=unit)
            dropped.append(unit)
            clean[unit] = None
            continue
        uses[unit], links[unit] = walker.uses, walker.references

    def drop_dependents() -> None:
        changed = True
        while changed:
            changed = False
            for unit, unit_links in links.items():
                if unit in dropped:
                    continue
                for link in unit_links:
                    if link["to"] in dropped:
                        drop(unit, "content_reference_to_dropped_unit", link["path"],
                             referenced_unit=link["to"])
                        changed = True
                        break

    drop_dependents()
    while (cycle := _first_cycle([u for u in roots if u not in dropped], links)) is not None:
        drop(cycle["from"], "cyclic_content_reference", cycle["path"])
        drop_dependents()

    lost = [unit for unit in roots if unit in dropped or unit in matching["missing_units"]]
    require(not lost or any(tree is not None for tree in clean.values()),
            "no_usable_units", "$.trees", lost_units=lost)

    pending: dict[str, list[str]] = {}
    for unit, unit_uses in uses.items():
        if unit in dropped:
            continue
        for identifier, paths in unit_uses.items():
            if identifier not in objects:
                pending.setdefault(identifier, []).extend(paths)
    root_locations = source_audit["source_locations"] if source_audit is not None else {}
    report = {
        "source_locations": root_locations,
        "content_references": [link for unit, unit_links in links.items()
                               if unit not in dropped for link in unit_links],
        "pending_objects": pending, "meaning_assessed": False,
        "unit_sections": roots, **matching, "dropped_units": dropped,
        "source_spans_checked": source_audit is not None and source_audit["source_alignment_complete"],
        "source_alignment_reused": source_audit is not None,
        **({"pending_targets": {slot: target for slot, target in pending_targets.items()
                                if target["unit_id"] not in dropped}}
           if allow_pending else {}),
        **({key: source_audit[key] for key in (
            "source_alignment_complete", "unresolved_source_units", "unresolved_source_links",
        )} if source_audit is not None else {}),
    }
    return clean, report


def _match_units(
    supplied: dict, root_sections: dict[str, str],
) -> tuple[dict[str, str], dict[str, list[str]]]:
    """Match tree keys to Division units; keep an extra tree in the section its key names."""
    missing = [unit for unit in root_sections if unit not in supplied]
    extra = [key for key in supplied if key not in root_sections]
    roots = dict(root_sections)
    kept, ignored = [], []
    if missing or extra:
        sections = sorted(set(root_sections.values()), key=len, reverse=True)
        placed = {}
        for key in extra:
            owner = next((s for s in sections if key.startswith(f"d_{s}_")), None)
            (kept if owner is not None else ignored).append(key)
            if owner is not None:
                placed[key] = owner
        repair("changed_description_roots", "$.trees", action="units_matched",
               missing_ids=missing, extra_ids_kept=placed, extra_ids_dropped=ignored)
        roots.update(placed)
    return roots, {"missing_units": missing, "extra_units_kept": kept,
                   "extra_units_dropped": ignored}


def _first_cycle(units: list[str], links: dict[str, list[dict]]) -> dict | None:
    """The ``ref`` link that closes a cycle among the kept units, if any."""
    finished: set[str] = set()

    def visit(unit: str, active: set[str]) -> dict | None:
        if unit in finished:
            return None
        active.add(unit)
        for link in links.get(unit, []):
            if link["to"] in active:
                return link
            found = visit(link["to"], active)
            if found is not None:
                return found
        active.discard(unit)
        finished.add(unit)
        return None

    for unit in units:
        found = visit(unit, set())
        if found is not None:
            return found
    return None


class _TreeWalker:
    """Check one unit's tree and return its clean copy (normalised IDs)."""

    def __init__(self, owner: str, roots: dict[str, str], supplied: dict,
                 allow_pending: bool, pending_targets: dict):
        self.owner, self.roots, self.supplied = owner, roots, supplied
        self.allow_pending, self.pending_targets = allow_pending, pending_targets
        self.uses: dict[str, list[str]] = {}
        self.references: list[dict] = []

    def remember(self, identifier: Any, path: str) -> str:
        identifier = readable_id(identifier, path)
        require(identifier not in self.roots, "description_id_is_semantic_id", path,
                node_id=identifier)
        self.uses.setdefault(identifier, []).append(path)
        return identifier

    def target(self, value: Any, path: str) -> Any:
        if isinstance(value, str):
            return self.remember(value, path)
        require(isinstance(value, dict), "invalid_tree_target", path)
        if "id" in value:
            return self.node(value, path)
        if "value" in value:
            record(value, {"value"}, set(), path)
            string(value["value"], path + ".value")
            return {"value": value["value"]}
        if self.allow_pending and "pending" in value:
            record(value, {"pending"}, set(), path)
            identifier = readable_id(value["pending"], path + ".pending")
            require(identifier not in self.pending_targets, "duplicate_pending_target", path,
                    pending_id=identifier)
            self.pending_targets[identifier] = {"unit_id": self.owner, "path": path}
            return {"pending": identifier}
        operator = "and" if "and" in value else "or"
        record(value, {operator}, set(), path)
        members = value[operator]
        require(isinstance(members, list) and len(members) >= 2,
                "invalid_tree_conjunction", path + "." + operator)
        return {operator: [self.target(member, f"{path}.{operator}[{index}]")
                           for index, member in enumerate(members)]}

    def node(self, value: Any, path: str) -> dict:
        record(value, {"id", "edges"}, {"note"}, path)
        identifier = self.remember(value["id"], path + ".id")
        if "note" in value:
            string(value["note"], path + ".note")
        require(isinstance(value["edges"], list), "expected_edges_array", path + ".edges",
                node_id=identifier)
        edges = []
        for index, edge in enumerate(value["edges"]):
            edge_path = f"{path}.edges[{index}]"
            require(isinstance(edge, list) and len(edge) == 2,
                    "expected_relation_target_pair", edge_path, node_id=identifier)
            string(edge[0], edge_path + "[0]")
            edges.append([edge[0], None if edge[1] is None
                          else self.target(edge[1], edge_path + "[1]")])
        fields = {"id": identifier, "edges": edges, "note": value.get("note")}
        return {key: fields[key] for key in value}

    def content(self, value: Any, path: str, *, reference: bool = True) -> dict:
        """Conjoin complete node contents, never bare participants."""
        require(isinstance(value, dict), "expected_content_expression", path)
        if "id" in value:
            return self.node(value, path)
        if "ref" in value:
            require(reference, "bare_root_content_reference", path)
            record(value, {"ref"}, set(), path)
            identifier = value["ref"]
            require(isinstance(identifier, str) and identifier in self.roots,
                    "unknown_content_reference", path + ".ref")
            require(self.roots[identifier] == self.roots[self.owner],
                    "content_reference_in_other_section", path + ".ref")
            require(identifier in self.supplied, "content_reference_to_missing_unit",
                    path + ".ref", referenced_unit=identifier)
            require(self.supplied[identifier] is not None,
                    "content_reference_to_heading", path + ".ref")
            self.references.append({"from": self.owner, "to": identifier, "path": path + ".ref"})
            return {"ref": identifier}
        operator = "and" if "and" in value else "or"
        record(value, {operator}, set(), path)
        members = value[operator]
        require(isinstance(members, list) and len(members) >= 2,
                "invalid_content_conjunction", path + "." + operator)
        return {operator: [self.content(member, f"{path}.{operator}[{index}]")
                           for index, member in enumerate(members)]}
