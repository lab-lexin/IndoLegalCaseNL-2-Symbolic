"""Direct trees (a1): one call returns every label and section-owned tree; code compiles."""

from __future__ import annotations

from typing import Any

from spo_legal.checks.fields import issues
from spo_legal.checks.steps.direct_trees import check_direct_trees_output
from spo_legal.checks.steps.labels import labels_for_pending
from spo_legal.checks.steps.trees import inspect_trees
from spo_legal.inputs.prepared import model_input, section_layout
from spo_legal.translation.compile.finish import finish_tree_translation
from spo_legal.translation.prompting import compile_single_call
from spo_legal.translation.stages import DIRECT_TREES, DIRECT_TREES_PROMPT_VERSION
from spo_legal.translation.step import Step


def compile_output(output: dict, selected: dict) -> tuple[dict, dict]:
    """Check the labelled-tree response and compile it; it has no division citations."""
    objects, trees, owners = check_direct_trees_output(output, section_layout(selected))
    trees, inspection = inspect_trees({"trees": trees}, root_sections=owners, objects=objects)
    pending = set(inspection["pending_objects"])
    labels = {**objects, **labels_for_pending({}, objects, pending, "$.objects")}
    core, artifacts = finish_tree_translation(trees, labels, pending, selected,
                                               inspection["unit_sections"], issues(output))
    artifacts["inspection.json"].update(tree_structure=inspection,
                                         section_ids_preserved=True, source_spans_checked=False)
    return core, artifacts


def consume_direct_trees(output: Any, data: dict) -> tuple[dict, dict]:
    core, artifacts = compile_output(output, data)
    return {**data, "assembled": core}, artifacts


DIRECT_TREES_STEP = Step(
    stage=DIRECT_TREES, prompt_version=DIRECT_TREES_PROMPT_VERSION,
    snapshot=model_input,
    prompt=lambda data, *, folder, style: compile_single_call(
        data, target="trees", style=style, version=DIRECT_TREES_PROMPT_VERSION,
    ),
    consume=consume_direct_trees,
)
