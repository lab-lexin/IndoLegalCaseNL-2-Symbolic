"""Execute and record model calls independently of a translation procedure."""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from pathlib import Path

from spo_legal.artifacts.layout import logical_stage, stage_directory
from spo_legal.artifacts.recorder import RunRecorder, write_json
from spo_legal.errors import InputError
from spo_legal.models.checkpoints import Replay, commit
from spo_legal.models.contracts import (
    CompletionFailure,
    ModelRequest,
    ModelRuntime,
    PreparedRequest,
)
from spo_legal.models.generation import (
    validate_generation_controls,
    validate_stage_generation_controls,
)
from spo_legal.prompts.common import CompiledPrompt
from spo_legal.storage import atomic_write


class RecordedCalls:
    """Reuse one injected runtime and retain exact request/response evidence."""

    def __init__(
        self,
        recorder: RunRecorder,
        runtime: ModelRuntime | None,
        *,
        temperature: float,
        max_output_tokens: int | str,
        output_mode: str,
        generation_controls: dict | None = None,
        stage_generation_controls: dict | None = None,
        resume_source: Path | None = None,
    ):
        self.recorder = recorder
        self.runtime = runtime
        self.temperature = temperature
        self.max_output_tokens = max_output_tokens
        self.output_mode = output_mode
        self.replay = Replay(resume_source)
        self.generation_controls = validate_generation_controls(
            generation_controls or {}
        )
        self.stage_generation_controls = validate_stage_generation_controls(
            stage_generation_controls or {}
        )

    def save_prompt(
        self, stage: str, prompt: CompiledPrompt, mode: str
    ) -> PreparedRequest | None:
        """Save exact roles and request plan; transport records any resolved budget."""
        # Keep actual role text separately; the combined file is for human inspection.
        self.recorder.artifact(stage, "system.txt").write_bytes(
            prompt.instructions.encode("utf-8")
        )
        self.recorder.artifact(stage, "user.txt").write_bytes(
            prompt.user_payload.encode("utf-8")
        )
        self.recorder.artifact(stage, "prompt.txt").write_bytes(
            prompt.readable().encode("utf-8")
        )
        request = (
            self.runtime.prepare(
                ModelRequest(
                    prompt.instructions,
                    prompt.user_payload,
                    output_mode=mode,
                    temperature=self.temperature,
                    schema_version=prompt.schema_version,
                    response_schema=prompt.response_schema,
                    max_output_tokens=self.max_output_tokens,
                    generation_controls={
                        **self.generation_controls,
                        **self.stage_generation_controls.get(logical_stage(stage), {}),
                        **self.stage_generation_controls.get(stage, {}),
                    },
                )
            )
            if self.runtime is not None
            else None
        )
        request_bytes = request.encoded_body if request is not None else None
        if request_bytes is not None:
            self.recorder.artifact(stage, "request.json").write_bytes(request_bytes)
        self.recorder.metadata["prompts"][stage] = {
            **prompt.metadata(),
            "directory": stage_directory(stage),
            "generation_config": request.generation_config
            if request is not None
            else None,
            "request_sha256": hashlib.sha256(request_bytes).hexdigest()
            if request_bytes is not None
            else None,
        }
        self.recorder.save()
        return request

    def complete(self, stage: str, request: PreparedRequest | None) -> str:
        """Retain a completion or adapter failure, including available partial text."""
        self.recorder.metadata["stage"] = stage
        translation_stages = self.recorder.metadata.get(
            "translation_stage_statuses", {}
        )
        if stage == "translator" or stage in translation_stages:
            self.recorder.metadata["model_translation"] = True
        self.recorder.save()
        try:
            if self.runtime is None or request is None:
                raise InputError("missing_model_runtime")
            self.runtime.configure()
            model_key = "evaluation_models" if stage.startswith("evaluation_reconstruction") else "requested_models"
            self.recorder.metadata[model_key] = {
                **self.recorder.metadata.get(model_key, {}),
                **{key: value for key, value in self.runtime.requested_models.items()
                   if value is not None},
            }
            # Durable submission intent: an unexpected recording/runtime failure
            # must not erase a potentially billed call from usage accounting.
            self.recorder.metadata["stages"][stage] = {
                **self.recorder.metadata["prompts"][stage],
                "provider": self.runtime.provider,
                "model_called": True,
                "request_state": "uncertain",
                "submission_confirmed": False,
            }
            write_json(
                self.recorder.artifact(stage, "metadata.json"),
                self.recorder.metadata["stages"][stage],
            )
            self.recorder.save()
            result = self.runtime.complete(
                request,
                stage=stage,
                artifact_dir=self.recorder.artifact(stage, "response.txt").parent,
            )
        except CompletionFailure as exc:
            self.recorder.metadata["stages"][stage] = {
                **self.recorder.metadata["prompts"][stage],
                **exc.diagnostic(),
                "model_called": exc.metadata.get("model_called", True),
            }
            write_json(
                self.recorder.artifact(stage, "metadata.json"),
                self.recorder.metadata["stages"][stage],
            )
            if exc.text is not None:
                atomic_write(self.recorder.artifact(stage, "response.txt"), exc.text.encode("utf-8"))
            raise
        self.recorder.metadata["stages"][stage] = {
            **self.recorder.metadata["prompts"][stage],
            **result.metadata,
        }
        write_json(
            self.recorder.artifact(stage, "metadata.json"),
            self.recorder.metadata["stages"][stage],
        )
        atomic_write(self.recorder.artifact(stage, "response.txt"), result.text.encode("utf-8"))
        if result.reasoning is not None:
            atomic_write(self.recorder.artifact(stage, "reasoning.txt"), result.reasoning.encode("utf-8"))
        commit(self.recorder, stage)
        return result.text

    def generate(
        self,
        stage: str,
        prompt: CompiledPrompt,
        *,
        output_mode: str | None = None,
        fixture: Callable[[], str] | None = None,
        fixture_origin: str = "supplied_representation_file",
    ) -> str:
        """Record a normal call, or explicitly supplied offline fixture content."""
        request = self.save_prompt(stage, prompt, output_mode or self.output_mode)
        reused = self.replay.response(self.recorder, stage)
        if reused is not None:
            if self.runtime is not None:
                self.recorder.metadata["requested_models"] = {
                    **self.recorder.metadata.get("requested_models", {}),
                    **{key: value for key, value in self.runtime.requested_models.items()
                       if value is not None},
                }
            self.recorder.metadata["model_translation"] = True
            self.recorder.save()
            return reused
        if self.runtime is not None:
            return self.complete(stage, request)
        if fixture is None:
            raise InputError("missing_model_runtime")
        raw = fixture()
        self.recorder.artifact(stage, "response.txt").write_text(raw, encoding="utf-8")
        metadata = {
            **self.recorder.metadata["prompts"][stage],
            "provider": "fixture",
            "model_called": False,
            "origin": fixture_origin,
        }
        self.recorder.metadata["stages"][stage] = metadata
        write_json(self.recorder.artifact(stage, "metadata.json"), metadata)
        return raw
