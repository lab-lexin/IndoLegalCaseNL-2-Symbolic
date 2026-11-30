"""Run the existing generative judge through the shared recorded completion path."""

from __future__ import annotations

from dataclasses import dataclass

from spo_legal.artifacts.recorder import RunRecorder
from spo_legal.errors import InputError
from spo_legal.models.calls import RecordedCalls
from spo_legal.models.contracts import ModelRuntime
from spo_legal.checks.evaluation.llm_judgment import parse_document_judgment
from spo_legal.evaluation.llm.prompts import compile_reconstruction_judge


@dataclass(frozen=True)
class LLMJudge:
    runtime: ModelRuntime
    call_options: dict
    style: str
    template_sha256: str

    def assess(
        self, pairs: list[dict], *, recorder: RunRecorder, stage: str,
    ) -> tuple[list[dict] | None, dict]:
        prompt = compile_reconstruction_judge(pairs=pairs, style=self.style)
        if prompt.template_sha256 != self.template_sha256:
            raise InputError("evaluation_prompt_changed_after_configuration")
        calls = RecordedCalls(recorder, self.runtime, **self.call_options)
        raw = calls.generate(stage, prompt, output_mode="schema")
        return parse_document_judgment(raw, pairs=pairs, style=self.style)
