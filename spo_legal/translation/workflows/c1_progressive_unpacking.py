"""c1 · Progressive unpacking: a3 with a draft unpacking and an optional expansion call.

Config value: ``staged_progressive``. The expansion call is skipped (recorded as
``skipped``) when the draft declares no pending targets.
"""

from __future__ import annotations

from spo_legal.translation.step import Call
from spo_legal.translation.steps.division import DIVISION_STEP
from spo_legal.translation.steps.draft_unpacking import DRAFT_UNPACKING_STEP
from spo_legal.translation.steps.entities import ENTITIES_STEP
from spo_legal.translation.steps.expand_targets import EXPAND_TARGETS_STEP, no_pending_targets
from spo_legal.translation.steps.labels import LABELS_STEP
from spo_legal.translation.steps.references import REFERENCES_STEP
from spo_legal.translation.workflows.base import StagedWorkflow


class ProgressiveUnpackingWorkflow(StagedWorkflow):
    name = "staged_progressive"
    prompt_folder = "c1"
    steps = (ENTITIES_STEP, REFERENCES_STEP, DIVISION_STEP,
             DRAFT_UNPACKING_STEP, EXPAND_TARGETS_STEP, LABELS_STEP)

    def calls(self, selected: dict, scratch: dict) -> list[Call]:
        return [
            Call(step.stage, step, skip_reason=no_pending_targets
                 if step is EXPAND_TARGETS_STEP else None)
            for step in self.steps
        ]
