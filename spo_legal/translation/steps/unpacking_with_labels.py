"""Unpack and Label in one call (a2): trees plus labels for every new ID they use.

The trees are checked first, so the inline labels obey the ordinary pending-ID
contract of the separate Labels call.
"""

from __future__ import annotations

from typing import Any

from spo_legal.checks.fields import issues
from spo_legal.checks.steps.labels import check_unpacking_with_labels_output
from spo_legal.translation.rendering import DIVIDED
from spo_legal.translation.schemas import unpacking_with_labels_schema
from spo_legal.translation.stages import COMBINED_CALL_PROMPT_VERSION, UNPACKING_WITH_LABELS
from spo_legal.translation.step import pending_object_count, staged_step
from spo_legal.translation.steps.labels import label_pending_objects
from spo_legal.translation.steps.unpacking import unpack_descriptions


def unpack_and_label(output: Any, data: dict) -> tuple[dict, dict]:
    check_unpacking_with_labels_output(output)
    data, tree_artifacts = unpack_descriptions(
        {"trees": output["trees"], "issues": issues(output)}, data,
    )
    data, label_artifacts = label_pending_objects({"new_objects": output["new_objects"]}, data)
    return data, {
        **label_artifacts, "tree.json": data["unpacking"], **tree_artifacts,
        "compiled_inspection.json": label_artifacts["inspection.json"],
    }


UNPACKING_WITH_LABELS_STEP = staged_step(
    stage=UNPACKING_WITH_LABELS, prompt_section="Unpack_Label",
    prompt_version=COMBINED_CALL_PROMPT_VERSION, response_contract="staged_unpacking_labeled_v1",
    response_schema=unpacking_with_labels_schema, reads=DIVIDED, consume=unpack_and_label,
    report_counts=pending_object_count,
)
