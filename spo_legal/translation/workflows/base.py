"""What every translation workflow declares, and the shared staged call loop.

A workflow file states its config name, prompt folder and ordered steps.
Multi-call workflows inherit ``StagedWorkflow.translate``: run each scheduled
call, mark the rest as blocked after a stopping check, then assemble the SR.
Workflows that need more (b1's per-section calls, c1's optional expansion) only
override ``calls`` and, if needed, ``after_calls``.
"""

from __future__ import annotations

from typing import Any

from spo_legal.inputs.prepared import select_prepared_input
from spo_legal.translation.interface import (
    TranslationResult,
    TranslationServices,
    TranslationStageError,
)
from spo_legal.translation.runner import StepRunner
from spo_legal.translation.stages import TRANSLATOR
from spo_legal.translation.step import Call, Step


class Workflow:
    name: str                    # config value under translation.system
    prompt_folder: str           # key in translation/prompting.PROMPT_FOLDERS
    steps: tuple[Step, ...]
    default_max_output_tokens = 24_576
    # Default for execution.stop_on_failure when the config does not set it.
    stops_batch_on_failure = False

    @property
    def stages(self) -> tuple[str, ...]:
        return tuple(step.stage for step in self.steps)

    @property
    def prompt_versions(self) -> dict[str, str]:
        return {step.stage: step.prompt_version for step in self.steps}

    def stage_plan(self, packet: Any) -> tuple[str, ...] | None:
        """Per-packet stage IDs, only when they differ from ``stages`` (b1).

        When a plan is returned, run metadata pre-lists its stages as ``not_run``.
        """
        return None

    def translate(
        self, packet: Any, *, prompt_style: str, services: TranslationServices,
    ) -> TranslationResult:
        raise NotImplementedError


class StagedWorkflow(Workflow):
    """Several checked model calls, then deterministic compilation and assembly."""

    def calls(self, selected: dict, scratch: dict) -> list[Call]:
        return [Call(step.stage, step) for step in self.steps]

    def after_calls(self, data: dict, scratch: dict, services: TranslationServices) -> None:
        """Save any workflow-specific assembly evidence before the final assembly."""

    def translate(self, packet, *, prompt_style, services):
        runner = StepRunner(services, prompt_style, self.prompt_folder)
        selected = select_prepared_input(packet)
        services.save_input(TRANSLATOR, self.steps[0].snapshot(selected))
        scratch: dict = {}
        calls = self.calls(selected, scratch)
        data = selected
        for index, call in enumerate(calls):
            try:
                data = runner.run(call, data)
            except TranslationStageError:
                runner.block([later.stage for later in calls[index + 1:]], call.stage)
                raise
        self.after_calls(data, scratch, services)
        return runner.finish_assembly(data, selected)
