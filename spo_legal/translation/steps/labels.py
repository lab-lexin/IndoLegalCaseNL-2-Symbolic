"""Labels: name every pending tree ID, then let code compile the final SR.

The saved stage ID is ``translation_encoding`` from when this call encoded SPOs.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from spo_legal.checks.fields import issues
from spo_legal.checks.steps.labels import check_labels_output
from spo_legal.prompts.common import json_block
from spo_legal.translation.compile.finish import finish_tree_translation
from spo_legal.translation.rendering import DIVIDED
from spo_legal.translation.schemas import labels_schema
from spo_legal.translation.stages import FIVE_CALL_PROMPT_VERSION, LABELS
from spo_legal.translation.step import staged_step


def label_pending_objects(output: Any, data: dict) -> tuple[dict, dict]:
    """Label every pending ID (from the model, else from the ID), then compile the SR."""
    known, pending = data["referents"], set(data["pending_objects"])
    new = check_labels_output(output, known, pending)
    owners = data["unit_sections"]
    concerns = [*data.get("issues", []), *issues(output)]
    core, artifacts = finish_tree_translation(
        data["unpacking"]["trees"], {**known, **new}, pending, data, owners,
        concerns, data["source_audit"],
    )
    mappings = artifacts.pop("mappings.json")
    artifacts["source_links.json"] = {**data["source_audit"], **{key: mappings[key] for key in (
        "unit_statements", "unit_groups", "unit_sections",
    )}}
    result = deepcopy(data)
    result.update(assembled=core, assembly_mappings=mappings, issues=concerns)
    return result, artifacts


LABELS_STEP = staged_step(
    stage=LABELS, prompt_section="Label", prompt_version=FIVE_CALL_PROMPT_VERSION,
    response_contract="staged_encoding_v26", response_schema=labels_schema,
    reads=DIVIDED, consume=label_pending_objects, check_issues_first=True,
    extra_snapshot=lambda data: {"unpacking": data["unpacking"],
                                 "pending_objects": list(data["pending_objects"])},
    extra_text=lambda data: (
        "\n\n## IDs requiring labels\n\n" + json_block(list(data["pending_objects"]))
    ),
)
