"""Direct trees call (a1): every label and every section's trees in one response.

Read top to bottom:

1. 🛑 the response has ``objects`` and ``sections`` (and optional ``issues``);
2. ``objects``: as ``fields.object_labels`` (🔧 spelling, empty label, bad entry);
3. ``sections``: 🛑 one per prepared section, same IDs and order, each with a
   non-empty ``trees`` dictionary;
4. each tree key (the model names its own units here): 🔧 spelling normalised;
   🔧 ``unit_dropped`` when the key is unusable, repeats an earlier unit, or is
   an object ID (``unit_id_is_semantic_id``);
5. the trees themselves: as Unpack (``trees.inspect_trees``);
6. 🔧 ``changed_pending_object_ids``: an ID the trees use without a label in
   ``objects`` gets one from its ID.

The response cites no source excerpts, so source spans are never checked here
(``source_spans_checked: false``).
"""

from __future__ import annotations

from typing import Any

from spo_legal.checks.fields import object_labels, readable_id, record
from spo_legal.checks.policy import ContractError, repair, repair_failure, require


def check_direct_trees_output(
    output: Any, layout: list[dict],
) -> tuple[dict[str, str], dict[str, Any], dict[str, str]]:
    """Returns the clean objects, the trees by unit, and each unit's section."""
    record(output, {"objects", "sections"}, {"issues"}, "$")
    objects = object_labels(output["objects"])
    require(isinstance(output["sections"], list) and len(output["sections"]) == len(layout),
            "changed_section_count", "$.sections")
    trees: dict[str, Any] = {}
    owners: dict[str, str] = {}
    for index, (section, fixed) in enumerate(zip(output["sections"], layout)):
        path = f"$.sections[{index}]"
        record(section, {"id", "trees"}, set(), path)
        require(section["id"] == fixed["id"], "changed_section_order_or_id", path + ".id")
        require(isinstance(section["trees"], dict) and bool(section["trees"]),
                "expected_nonempty_tree_dictionary", path + ".trees")
        for key, tree in section["trees"].items():
            where = f"{path}.trees.{key}"
            try:
                identifier = readable_id(key, where)
            except ContractError as error:
                repair_failure(error, action="unit_dropped", unit_id=key)
                continue
            if identifier in trees:
                repair("duplicate_unit_id", where, action="unit_dropped", unit_id=identifier)
                continue
            if identifier in objects:
                repair("unit_id_is_semantic_id", where, action="unit_dropped", unit_id=identifier)
                continue
            trees[identifier] = tree
            owners[identifier] = fixed["id"]
    require(bool(trees), "no_usable_units", "$.sections")
    return objects, trees, owners
