"""Direct SR (a0): one call returns the final SR itself.

There is no handoff to consume: the response *is* the candidate SR, which the
case runner validates. This step only records its fixed-section check.
"""

from __future__ import annotations

from spo_legal.inputs.prepared import model_input
from spo_legal.translation.prompting import compile_translator
from spo_legal.translation.stages import DIRECT_SR, DIRECT_SR_PROMPT_VERSION
from spo_legal.translation.step import Step

DIRECT_SR_STEP = Step(
    stage=DIRECT_SR, prompt_version=DIRECT_SR_PROMPT_VERSION,
    snapshot=model_input,
    prompt=lambda data, *, folder, style: compile_translator(data, style=style),
    consume=None,
)
