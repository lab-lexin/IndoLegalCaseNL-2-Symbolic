"""From checked trees and labels to the final SR, in a fixed order.

1. compile trees into SPO statements and groups (``trees_to_spo.py``);
2. declare explicit literal values (``literals.py``);
3. check tree-to-SR retention, a compiler self-check (``checks/final_sr/preservation.py``);
4. assemble the fixed sections and validate the graph (``assembly.py``);
5. audit literal ``_unk_`` presence (``checks/final_sr/unknown_markers.py``).
"""

from __future__ import annotations

from spo_legal.checks.final_sr.preservation import require_preservation
from spo_legal.checks.final_sr.unknown_markers import check_unknown_marker_presence
from spo_legal.inputs.prepared import section_layout
from spo_legal.translation.compile.assembly import assemble_graph
from spo_legal.translation.compile.literals import declare_values
from spo_legal.translation.compile.trees_to_spo import compile_trees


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
    reserved = set(labels) | pending_ids | set(root_sections)
    placements, sources, dropped = compile_trees(trees, root_ids=list(root_sections),
                                                 object_ids=reserved)
    trees = {unit: None if unit in dropped else tree for unit, tree in trees.items()}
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
        "compiled.json": {"placements": placements, "record_sources": sources,
                          "dropped_units": dropped},
        "declarations.json": {"values": declarations},
        "inspection.json": preservation,
        "mappings.json": mappings,
    }
    if not mappings["final_structure"]["valid"]:
        artifacts["candidate.json"] = core
    return core, artifacts
