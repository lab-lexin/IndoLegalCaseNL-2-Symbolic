"""Accept the one-call labeled-tree response; compilation has no source-unit adapter."""

from __future__ import annotations

from copy import deepcopy

from spo_legal.translation.checks.structure import (
    audit_check,
    issues,
    object_labels,
    readable_id,
    record,
    require,
)
from spo_legal.translation.checks.trees import inspect_trees
from spo_legal.translation.compiler import finish_tree_translation
from spo_legal.translation.shared.contracts import (
    LABELS,
    TEXT,
    TEXT_LIST,
    array,
    obj,
    unpacking_schema,
)
from spo_legal.translation.shared.prepared import section_layout


def response_schema() -> dict:
    tree = unpacking_schema()
    section = obj({"id": TEXT, "trees": tree["properties"]["trees"]}, ["id", "trees"])
    schema = obj({"objects": LABELS, "sections": array(section), "issues": TEXT_LIST},
                 ["objects", "sections"])
    schema["$defs"] = tree["$defs"]
    return schema



def compile_output(output: dict, selected: dict) -> tuple[dict, dict]:
    record(output, {"objects", "sections"}, {"issues"}, "$")
    object_labels(output["objects"])
    layout = section_layout(selected)
    require(isinstance(output["sections"], list) and len(output["sections"]) == len(layout),
            "changed_section_count", "$.sections")
    trees, owners = {}, {}
    for index, (section, fixed) in enumerate(zip(output["sections"], layout)):
        path = f"$.sections[{index}]"
        record(section, {"id", "trees"}, set(), path)
        require(section["id"] == fixed["id"], "changed_section_order_or_id", path + ".id")
        require(isinstance(section["trees"], dict) and bool(section["trees"]),
                "expected_nonempty_tree_dictionary", path + ".trees")
        for identifier, tree in section["trees"].items():
            readable_id(identifier, path + ".trees")
            require(identifier not in trees, "duplicate_unit_id", path + ".trees")
            require(identifier not in output["objects"], "unit_id_is_semantic_id", path + ".trees")
            owners[identifier] = fixed["id"]
            trees[identifier] = deepcopy(tree)
    inspection = inspect_trees({"trees": trees}, root_sections=owners, objects=output["objects"])
    pending = set(inspection["pending_objects"])
    audit_check(not pending, "changed_pending_object_ids", "$.objects", missing_ids=sorted(pending))
    core, artifacts = finish_tree_translation(trees, output["objects"], pending,
                                               selected, owners, issues(output))
    artifacts["inspection.json"].update(tree_structure=inspection,
                                         section_ids_preserved=True, source_spans_checked=False)
    return core, artifacts
