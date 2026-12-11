"""Draft unpacking (c1): a3's Unpack trees that may leave ``{"pending": id}`` slots.

Without pending targets the draft is consumed as ordinary unpacking and the
expansion call is skipped.
"""

from __future__ import annotations

from typing import Any

from spo_legal.checks.fields import issues
from spo_legal.checks.steps.progressive import check_draft_output, check_pending_declarations
from spo_legal.checks.steps.trees import inspect_trees
from spo_legal.translation.rendering import DIVIDED
from spo_legal.translation.schemas import draft_unpacking_schema
from spo_legal.translation.stages import DRAFT_UNPACKING, PROGRESSIVE_PROMPT_VERSION
from spo_legal.translation.step import staged_step
from spo_legal.translation.steps.unpacking import unpack_descriptions


def consume_draft(output: Any, data: dict) -> tuple[dict, dict]:
    """Check the trees as a3's Unpack, then one clean declaration per used slot."""
    check_draft_output(output)
    draft = {"trees": output["trees"], "issues": issues(output)}
    audit = data["source_audit"]
    draft["trees"], inspection = inspect_trees(
        draft, root_sections=audit["unit_sections"], objects=data["referents"],
        source_audit=audit, allow_pending=True,
    )
    targets = inspection["pending_targets"]
    passages = {item["id"]: item["text"] for item in data["passages"]}
    pending, located = check_pending_declarations(output["pending_targets"], targets,
                                                  passages, audit)
    for identifier, (passage, start, end) in located.items():
        targets[identifier].update(start=start, end=end, passage_id=passage)

    result = {**data, "unpacking_draft": draft, "pending_targets": pending}
    if not pending:
        result, _ = unpack_descriptions(draft, result)
    return result, {"inspection.json": inspection}


DRAFT_UNPACKING_STEP = staged_step(
    stage=DRAFT_UNPACKING, prompt_section="DraftUnpack", prompt_version=PROGRESSIVE_PROMPT_VERSION,
    response_contract="staged_unpacking_draft_v1", response_schema=draft_unpacking_schema,
    reads=DIVIDED, consume=consume_draft,
    report_counts=lambda data: {"pending_target_count": len(data["pending_targets"])},
)
