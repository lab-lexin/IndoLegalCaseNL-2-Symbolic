"""extra-a5 · Four calls: Entities+References → Division → Unpack → Labels, then compile.

Config value: ``staged_coreference``. An extra experiment outside RQ2's a0–c1. Its
first call is a2's Coreference call; the other three are a3's calls, so the
prompts, examples and checks equal theirs. Against a3 it tests whether Entities
and References can share one call; against a2, the effect of splitting Unpack
and Labels (a3's Labels call also gets the pending-ID list from code).
"""

from __future__ import annotations

from spo_legal.translation.steps.division import DIVISION_STEP
from spo_legal.translation.steps.entities_and_references import ENTITIES_AND_REFERENCES_STEP
from spo_legal.translation.steps.labels import LABELS_STEP
from spo_legal.translation.steps.unpacking import UNPACKING_STEP
from spo_legal.translation.workflows.base import StagedWorkflow


class FourCallWorkflow(StagedWorkflow):
    name = "staged_coreference"
    prompt_folder = "extra-a5"
    steps = (ENTITIES_AND_REFERENCES_STEP, DIVISION_STEP, UNPACKING_STEP, LABELS_STEP)
