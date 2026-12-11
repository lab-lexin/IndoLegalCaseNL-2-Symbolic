"""Expand targets (c1): fill the draft's pending slots in at most one extra call."""

from __future__ import annotations

from typing import Any

from spo_legal.checks.fields import issues
from spo_legal.checks.steps.progressive import check_expansion
from spo_legal.prompts.common import json_block
from spo_legal.translation.rendering import DIVIDED
from spo_legal.translation.schemas import expand_targets_schema
from spo_legal.translation.stages import EXPAND_TARGETS, PROGRESSIVE_PROMPT_VERSION
from spo_legal.translation.step import pending_object_count, staged_step
from spo_legal.translation.steps.unpacking import unpack_descriptions


def _fill_targets(value: Any, expansions: dict) -> Any:
    if isinstance(value, list):
        return [_fill_targets(item, expansions) for item in value]
    if isinstance(value, dict):
        if value.keys() == {"pending"}:
            return expansions[value["pending"]]
        return {key: _fill_targets(item, expansions) for key, item in value.items()}
    return value


def consume_expansion(output: Any, data: dict) -> tuple[dict, dict]:
    """Fill the usable slots; a unit with an unfilled slot is dropped, then check as Unpack."""
    draft = data["unpacking_draft"]
    expansions, unfilled_units = check_expansion(output, data["pending_targets"])
    trees = {unit: None if unit in unfilled_units else tree
             for unit, tree in draft["trees"].items()}
    filled = {
        "trees": _fill_targets(trees, expansions),
        "issues": [*draft["issues"], *issues(output)],
    }
    result, artifacts = unpack_descriptions(filled, data)
    return result, {**artifacts, "tree.json": filled}


def no_pending_targets(data: dict) -> str | None:
    """The workflow skips this call when the draft declared nothing to expand."""
    return None if data["pending_targets"] else "no_pending_targets"


EXPAND_TARGETS_STEP = staged_step(
    stage=EXPAND_TARGETS, prompt_section="ExpandTargets", prompt_version=PROGRESSIVE_PROMPT_VERSION,
    response_contract="staged_unpacking_expand_v1", response_schema=expand_targets_schema,
    reads=DIVIDED, consume=consume_expansion,
    extra_snapshot=lambda data: {"unpacking_draft": data["unpacking_draft"],
                                 "pending_targets": data["pending_targets"]},
    extra_text=lambda data: (
        "\n\n## Draft trees\n\n" + json_block(data["unpacking_draft"]["trees"])
        + "\n\n## Pending targets\n\n" + json_block(data["pending_targets"])
    ),
    report_counts=pending_object_count,
)
