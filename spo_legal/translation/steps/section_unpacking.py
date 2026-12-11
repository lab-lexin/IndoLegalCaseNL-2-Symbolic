"""Unpack by section (b1): one invocation per fixed section, merged before Labels.

Each invocation is saved as ``translation_unpacking__<section_id>`` and receives
the full selected background, its target section and required roots, and the
semantic IDs earlier sections introduced. As in a3's single Unpack call, one ID
used in two sections is one object. The whole-tree check runs once more when the
last section is merged.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from spo_legal.checks.steps.trees import inspect_trees
from spo_legal.prompts.common import json_block
from spo_legal.translation.rendering import DIVIDED
from spo_legal.translation.schemas import unpacking_schema
from spo_legal.translation.stages import SECTION_UNPACKING_PROMPT_VERSION, UNPACKING
from spo_legal.translation.step import pending_object_count, staged_step
from spo_legal.translation.steps.unpacking import unpack_descriptions


def section_roots(data: dict, section_id: str) -> dict[str, str]:
    return {unit["id"]: section["id"]
            for section in data["division"]["sections"]
            if section["id"] == section_id for unit in section["units"]}


def section_target(section_id: str, data: dict) -> dict:
    """Extra request fields for one section invocation."""
    return {"target_section": section_id, "target_roots": list(section_roots(data, section_id)),
            "introduced_ids": sorted(data.get("pending_objects") or {})}


def consume_section_unpacking(
    output: Any, data: dict, *, section_id: str, combined: dict, introduced: set,
    owners: dict, last_section: bool,
) -> tuple[dict, dict]:
    """Check one section (broken units dropped), then the whole tree on the last merge.

    ``pending_objects`` carries every new ID introduced so far; the next section's
    request lists them, so it can reuse them.
    """
    trees, inspection = inspect_trees(
        output, root_sections=section_roots(data, section_id), objects=data["referents"],
        source_audit=data["source_audit"],
    )
    introduced.update(inspection["pending_objects"])
    combined.update(deepcopy(trees))
    owners.update(inspection["unit_sections"])

    result = deepcopy(data)
    result["pending_objects"] = dict.fromkeys(sorted(introduced))
    result["issues"] = [*data.get("issues", []), *output.get("issues", [])]
    if last_section:
        result, merged = unpack_descriptions({"trees": combined}, result, owners=owners)
        result["merged_tree_inspection"] = merged["inspection.json"]
    return result, {"inspection.json": inspection}


def _target_snapshot(data: dict) -> dict:
    return {"target_section": data["target_section"], "target_roots": data["target_roots"],
            "introduced_ids": data["introduced_ids"]}


def _target_text(data: dict) -> str:
    return (
        "\n\n## Target section\n\n"
        + data["target_section"]
        + "\n\n## Required output roots\n\n"
        + json_block(data["target_roots"])
        + "\n\n## IDs introduced by earlier sections\n\n"
        + json_block(data["introduced_ids"])
    )


# Its logical stage is UNPACKING: generation settings and prompt versions use it.
SECTION_UNPACKING_STEP = staged_step(
    stage=UNPACKING, prompt_section="UnpackBySection",
    prompt_version=SECTION_UNPACKING_PROMPT_VERSION, response_contract="element_unpacking_v1",
    response_schema=unpacking_schema, reads=DIVIDED, consume=None,
    extra_snapshot=_target_snapshot, extra_text=_target_text,
    report_counts=pending_object_count,
)
