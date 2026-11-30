"""Recover compiled-direct targets from staged teacher artifacts."""

from spo_legal.representation.schema import read_json
from spo_legal.checks.policy import validation_scope
from spo_legal.translation.steps.direct_trees import compile_output
from spo_legal.translation.stages import DIRECT_TREES_PROMPT_VERSION as PROMPT_VERSION
from spo_legal.translation.prompting import compile_single_call
from training.common import relative, require, sha256


def tree_target(run_dir, packet, selected, teacher_sr, style):
    encoding = run_dir / "02_translation/05_encoding"
    input_file, output_file = encoding / "input.json", encoding / "output.json"
    handoff, labels = read_json(input_file), read_json(output_file)
    objects, added = handoff["referents"], labels["new_objects"]
    require(not objects.keys() & added.keys(), "tree_target_redeclared_object")
    trees = handoff["unpacking"]["trees"]
    sections = [
        {
            "id": section["id"],
            "trees": {unit["id"]: trees[unit["id"]] for unit in section["units"]},
        }
        for section in handoff["division"]["sections"]
    ]
    roots = [root for section in sections for root in section["trees"]]
    require(
        len(roots) == len(trees) and set(roots) == set(trees),
        "tree_target_root_inventory_mismatch",
    )
    target = {"objects": {**objects, **added}, "sections": sections}
    with validation_scope("strict"):
        compiled, artifacts = compile_output(target, selected)
    require(
        artifacts["mappings.json"]["final_structure"]["valid"],
        "tree_target_final_structure_invalid",
    )
    # Both paths share a compiler. Require exact equality rather than guessing
    # whether changed IDs or records have equivalent meaning.
    require(compiled == teacher_sr, "tree_target_roundtrip_mismatch")
    prompt = compile_single_call(
        packet, target="trees", style=style, version=PROMPT_VERSION
    )
    return (
        target,
        prompt,
        {
            "roundtrip": "exact_final_sr",
            "artifacts": {
                relative(file): sha256(file) for file in (input_file, output_file)
            },
        },
    )
