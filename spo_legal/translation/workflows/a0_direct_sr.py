"""a0 · Direct SR: one call reads the selected reasoning and returns the final SR.

Config value: ``direct``. The response is the SR itself, so there is no handoff
to check here. At acceptance code repairs what it can do exactly (undeclared
references, prepared headings), then gives the final-SR verdict. The LLM
reference correction stays available but is off unless a config enables it.
"""

from __future__ import annotations

from spo_legal.errors import InputError
from spo_legal.inputs.prepared import select_prepared_input
from spo_legal.representation.schema import parse_json
from spo_legal.translation.interface import TranslationResult
from spo_legal.translation.steps.direct_sr import DIRECT_SR_STEP
from spo_legal.translation.workflows.base import Workflow


class DirectSRWorkflow(Workflow):
    name = "direct"
    prompt_folder = "a0"
    steps = (DIRECT_SR_STEP,)
    default_max_output_tokens = 65_536

    def translate(self, packet, *, prompt_style, services):
        step = DIRECT_SR_STEP
        selected = select_prepared_input(packet)
        services.save_input(step.stage, step.snapshot(selected))
        prompt = step.prompt(selected, folder=self.prompt_folder, style=prompt_style)
        raw = services.generate(step.stage, prompt)
        try:
            output = parse_json(raw)
        except InputError:
            output = None  # the case runner records the parse failure
        if output is not None and services.save_artifact is not None:
            services.save_artifact(step.stage, "output.json", output)
        return TranslationResult(raw, selected, prompt.schema_version)
