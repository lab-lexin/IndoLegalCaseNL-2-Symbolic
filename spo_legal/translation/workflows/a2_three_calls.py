"""a2 · Three calls: Entities+References → Division → Unpack+Label, then compile.

Config value: ``staged_core``. Each combined response runs the a3 checks of its
parts in order and writes one handoff report.
"""

from __future__ import annotations

from spo_legal.translation.steps.division import DIVISION_STEP
from spo_legal.translation.steps.entities_and_references import ENTITIES_AND_REFERENCES_STEP
from spo_legal.translation.steps.unpacking_with_labels import UNPACKING_WITH_LABELS_STEP
from spo_legal.translation.workflows.base import StagedWorkflow


class ThreeCallWorkflow(StagedWorkflow):
    name = "staged_core"
    prompt_folder = "a2"
    steps = (ENTITIES_AND_REFERENCES_STEP, DIVISION_STEP, UNPACKING_WITH_LABELS_STEP)
