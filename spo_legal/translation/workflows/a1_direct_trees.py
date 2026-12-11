"""a1 · Direct trees: one call returns labels and section-owned trees; code compiles the SR.

Config value: ``direct_compiled``. Its single step is checked like a staged
handoff; its repairs and diagnostics travel with the result. The compiled SR
then gets the same final-SR verdict as every workflow, at acceptance.
"""

from __future__ import annotations

from spo_legal.inputs.prepared import select_prepared_input
from spo_legal.translation.runner import StepRunner
from spo_legal.translation.step import Call
from spo_legal.translation.steps.direct_trees import DIRECT_TREES_STEP
from spo_legal.translation.workflows.base import Workflow


class DirectTreesWorkflow(Workflow):
    name = "direct_compiled"
    prompt_folder = "a1"
    steps = (DIRECT_TREES_STEP,)
    default_max_output_tokens = 65_536

    def translate(self, packet, *, prompt_style, services):
        step = DIRECT_TREES_STEP
        runner = StepRunner(services, prompt_style, self.prompt_folder)
        selected = select_prepared_input(packet)
        data = runner.run(Call(step.stage, step), selected)
        return runner.result(data["assembled"], selected)
