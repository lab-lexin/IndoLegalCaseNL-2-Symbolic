"""a3 · Five calls: Entities → References → Division → Unpack → Labels, then compile.

Config value: ``staged``. The RQ2 baseline that b1 and c1 vary. It is the only
workflow whose batches stop on the first failed case by default.
"""

from __future__ import annotations

from spo_legal.translation.steps.division import DIVISION_STEP
from spo_legal.translation.steps.entities import ENTITIES_STEP
from spo_legal.translation.steps.labels import LABELS_STEP
from spo_legal.translation.steps.references import REFERENCES_STEP
from spo_legal.translation.steps.unpacking import UNPACKING_STEP
from spo_legal.translation.workflows.base import StagedWorkflow


class FiveCallWorkflow(StagedWorkflow):
    name = "staged"
    prompt_folder = "a3"
    steps = (ENTITIES_STEP, REFERENCES_STEP, DIVISION_STEP, UNPACKING_STEP, LABELS_STEP)
    stops_batch_on_failure = True
