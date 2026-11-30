"""Tree-to-SR retention: every tree edge, target and AND/OR alternative is encoded.

A 📝 compiler self-check. It compares our own compiler's SR with the trees it
was given, so a failure (``unpacking_content_not_preserved``) means a bug in
``translation/compile/``, not a model error: it is recorded for fixing and the
case continues. A mistaken tree can pass; meaning is judged by the evaluation.
"""

from __future__ import annotations

from spo_legal.checks.policy import FINAL_SR_BOUNDARY, diagnose


def inspect_encoding(placements: list[dict], trees: dict, labels: dict) -> dict:
    """Match relations within their source placement and conjunction leaf coverage.

    This checks tree-to-SR preservation, not correct antecedents, scope interpretation,
    or completeness against natural language. No missing relationship is synthesized.
    """
    units = {unit["unit_id"]: unit for unit in placements}
    groups = {group["id"]: group for unit in units.values() for group in unit["groups"]}
    errors, checked_edges, checked_groups = [], 0, 0
    equivalents, first = {}, {}
    for unit, records in units.items():
        for item in records["statements"]:
            subject, predicate, value = item["spo"]
            if value is not None and not isinstance(value, (str, int, float, bool)):
                continue  # The final core validator reports invalid endpoint types.
            key = (unit, subject, predicate, type(value), value)
            equivalents[item["id"]] = first.setdefault(key, item["id"])

    def leaves(identifier: str, active: frozenset = frozenset()) -> set:
        if identifier not in groups:
            return {equivalents.get(identifier, identifier)}
        if identifier in active:
            return set()
        members = groups[identifier].get("members")
        if not isinstance(members, list):
            return set()
        result = set()
        for member in members:
            if isinstance(member, str):
                result.update(leaves(member, active | {identifier}))
        return result

    def conjunction(operator: str, members: set, path: str,
                    *, connecting: set | None = None) -> None:
        nonlocal checked_groups
        checked_groups += 1
        members = {equivalents.get(identifier, identifier) for identifier in members}
        accepted = [members]
        if operator == "and" and connecting is not None:
            # Nested details are checked separately. An AND of the connecting
            # statements is also a valid encoding; don't mandate one bundle style.
            accepted.append({equivalents.get(identifier, identifier) for identifier in connecting})
        if not any(group.get("operator") == operator.upper() and leaves(identifier) in accepted
                   for identifier, group in groups.items()):
            errors.append({"path": path, "code": "tree_conjunction_not_encoded",
                           "source": "unpacking.output.json",
                           "operator": operator.upper(),
                           "accepted_statement_sets": [sorted(items) for items in accepted]})

    def matching_ids(subject: str, predicate: str, value: object, unit: str) -> list:
        literal = isinstance(value, dict)
        matches = []
        for item in units[unit]["statements"]:
            triple = item["spo"]
            target = triple[2]
            equal = (isinstance(target, str) and labels.get(target) == value["value"]
                     if literal else type(target) is type(value) and target == value)
            if triple[0] == subject and triple[1] == predicate and equal:
                matches.append(item["id"])
        return matches

    def match(subject: str, predicate: str, value: object, unit: str, path: str) -> set:
        nonlocal checked_edges
        checked_edges += 1
        matches = matching_ids(subject, predicate, value, unit)
        if not matches:
            errors.append({"path": path, "code": "tree_edge_not_encoded", "unit_id": unit,
                           "source": "unpacking.output.json",
                           "expected_spo": [subject, predicate, value]})
        # Identical duplicate triples need not be repeated to preserve a relation.
        return set(matches[:1])

    def target(subject: str, predicate: str, value: object, unit: str, path: str) -> set:
        if isinstance(value, dict) and "id" in value:
            return (match(subject, predicate, value["id"], unit, path)
                    | node(value, unit, path))
        if isinstance(value, dict) and "value" not in value:
            operator = "and" if "and" in value else "or"
            result, connecting = set(), set()
            for index, member in enumerate(value[operator]):
                result.update(target(subject, predicate, member, unit,
                                     f"{path}.{operator}[{index}]"))
                connecting.update(connection_ids(subject, predicate, member, unit))
            conjunction(operator, result, path, connecting=connecting)
            return result
        return match(subject, predicate, value, unit, path)

    def connection_ids(subject: str, predicate: str, value: object, unit: str) -> set:
        """Select connecting statements without descending into a node's details."""
        if isinstance(value, dict) and "id" in value:
            value = value["id"]
        elif isinstance(value, dict) and "value" not in value:
            operator = "and" if "and" in value else "or"
            return set().union(*(connection_ids(subject, predicate, item, unit)
                                 for item in value[operator]))
        return set(matching_ids(subject, predicate, value, unit)[:1])

    def node(value: dict, unit: str, path: str) -> set:
        result = set()
        for index, (predicate, value_target) in enumerate(value["edges"]):
            result.update(target(value["id"], predicate, value_target, unit,
                                 f"{path}.edges[{index}]"))
        return result

    def content(value: dict, unit: str, path: str) -> set:
        if "id" in value:
            return node(value, unit, path)
        if "ref" in value:
            referenced = value["ref"]
            return content(trees[referenced], referenced, f"$.trees.{referenced}")
        operator = "and" if "and" in value else "or"
        result = set()
        for index, member in enumerate(value[operator]):
            result.update(content(member, unit, f"{path}.{operator}[{index}]"))
        conjunction(operator, result, path)
        return result

    for unit, tree in trees.items():
        if tree is not None:
            content(tree, unit, f"$.trees.{unit}")
    return {"valid": not errors, "errors": errors, "checked_edges": checked_edges,
            "checked_conjunctions": checked_groups, "meaning_assessed": False}


def require_preservation(placements: list[dict], trees: dict, labels: dict) -> dict:
    report = inspect_encoding(placements, trees, labels)
    diagnose(report["valid"], "unpacking_content_not_preserved", "$.placements",
                tree_errors=report["errors"], boundary=FINAL_SR_BOUNDARY)
    return report
