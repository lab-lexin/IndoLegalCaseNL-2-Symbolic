"""Coordinate one prepared packet or supplied SR through the requested operations."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from ..correction.procedure import correct_references
from ..correction.prompts import REFERENCE_CORRECTION_PROMPT_VERSION
from ..diagnostics import failure_hint
from ..errors import InputError
from ..models.contracts import (
    DEFAULT_MAX_OUTPUT_TOKENS,
    DEFAULT_REQUEST_TIMEOUT,
    DEFAULT_TEMPERATURE,
    MAX_ATTEMPTS,
    CompletionFailure,
    ModelRuntime,
    validate_max_output_tokens,
    validate_request_timeout,
    validate_temperature,
)
from ..models.generation import validate_generation_controls, validate_stage_generation_controls
from ..models.runtime import create_model_runtime
from ..prompts.common import PROMPT_STYLES, CompiledPrompt
from ..reconstruction.procedure import reconstruct
from ..reconstruction.prompts import VERBALIZER_PROMPT_VERSION
from ..representation.schema import read_json
from ..storage import ArtifactIOError, atomic_write, preflight_storage, storage_path
from ..translation.contracts import (
    TranslationServices,
    TranslationStageError,
    correction_limit,
)
from ..translation.registry import get_translation_system
from .calls import RecordedCalls
from .layout import ARTIFACT_LAYOUT_VERSION, stage_file
from .recording import RunRecorder, write_json
from .usage import summarize_usage


@dataclass(frozen=True)
class RunResult:
    """The saved case directory, exit status and available usage/failure details."""

    status: str
    output_dir: Path
    exit_code: int
    failure_category: str | None = None
    failure_hint: str | None = None
    translation_outcome: str | None = None
    usage: dict[str, Any] | None = None


def execute(
    *,
    provider: str,
    output_dir: Path,
    packet_file: Path | None = None,
    representation_file: Path | None = None,
    env_file: Path | None = None,
    translator_model: str | None = None,
    verbalizer_model: str | None = None,
    verbalize_only: bool = False,
    translation_only: bool = False,
    request_timeout: float = DEFAULT_REQUEST_TIMEOUT,
    prompt_style: str = "few-shot",
    output_mode: str = "schema",
    temperature: float = DEFAULT_TEMPERATURE,
    max_output_tokens: int | None = None,
    reference_corrections: int | None = None,
    enable_correction: bool | None = None,
    translation_system: str = "direct",
    model_runtime: ModelRuntime | None = None,
    connection_file: Path | None = None,
    generation_controls: dict[str, Any] | None = None,
    stage_generation_controls: dict[str, dict[str, Any]] | None = None,
    judge_configuration=None,
) -> RunResult:
    """Process one packet/core, optionally stopping at SR, and retain each boundary."""
    if verbalize_only and translation_only:
        raise InputError("incompatible_run_modes")
    if judge_configuration is not None and (translation_only or verbalize_only):
        raise InputError("evaluation_requires_source_and_reconstruction")
    validate_request_timeout(
        request_timeout, maximum=86400 if provider in {"chat_endpoint", "openrouter"} else 120
    )
    generation_controls = validate_generation_controls(generation_controls or {})
    stage_generation_controls = validate_stage_generation_controls(stage_generation_controls or {})
    if provider == "fixture" and (connection_file is not None or generation_controls or stage_generation_controls):
        raise InputError("fixture_model_settings_not_supported")
    validate_temperature(temperature)
    reference_corrections = correction_limit(
        translation_system, reference_corrections, enable_correction
    )
    if prompt_style not in PROMPT_STYLES:
        raise InputError("invalid_prompt_style")
    if output_mode not in ("schema", "json"):
        raise InputError("invalid_output_mode")
    system = None if verbalize_only else get_translation_system(translation_system)
    if max_output_tokens is None:
        max_output_tokens = getattr(
            system, "default_max_output_tokens", DEFAULT_MAX_OUTPUT_TOKENS
        )
    validate_max_output_tokens(max_output_tokens)
    if provider == "fixture" and system is not None and system.name == "staged":
        raise InputError("staged_fixture_not_supported")
    if model_runtime is not None:
        if connection_file is not None:
            raise InputError("injected_runtime_connection_conflict")
        if provider == "fixture" or model_runtime.provider != provider:
            raise InputError("incompatible_model_runtime")
        runtime = model_runtime
    elif provider == "fixture":
        runtime = None
    else:
        runtime = create_model_runtime(
            provider,
            env_file=env_file,
            translator_model=translator_model,
            verbalizer_model=verbalizer_model,
            translator_enabled=not verbalize_only,
            verbalizer_enabled=not translation_only,
            request_timeout=request_timeout,
            connection_file=connection_file,
        )
    run_id = uuid4().hex[:8]
    directory = storage_path(output_dir) / run_id
    directory.mkdir(parents=True, exist_ok=False)
    storage_report = preflight_storage(directory)
    metadata: dict[str, Any] = {
        "run_id": run_id,
        "storage_preflight": storage_report,
        "schema_version": None,
        "artifact_layout_version": ARTIFACT_LAYOUT_VERSION,
        "artifacts": {"review": "review.md"},
        "provider": provider,
        "translation_system": system.name if system is not None else None,
        "mode": "verbalize"
        if verbalize_only
        else "translate_only"
        if translation_only
        else "translate_then_verbalize",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "status": "running",
        "stage": "input",
        "model_translation": False,
        "semantic_fidelity_assessed": False,
        "reconstruction_kind": None
        if translation_only
        else "deterministic_spo_rendering"
        if provider == "fixture"
        else "model_reconstruction",
        "prompt_versions": {
            **(system.prompt_versions if system is not None else {}),
            "verbalizer": VERBALIZER_PROMPT_VERSION,
            "reference_correction": REFERENCE_CORRECTION_PROMPT_VERSION,
        },
        "provider_settings": {
            **(
                runtime.request_policy
                if runtime is not None
                else {
                    "request_timeout_seconds": request_timeout,
                    "max_attempts": MAX_ATTEMPTS,
                }
            ),
            "temperature": temperature,
            "max_output_tokens": max_output_tokens,
            "generation_controls": generation_controls,
            "stage_generation_controls": stage_generation_controls,
        },
        "translator_options": None
        if verbalize_only
        else {
            "prompt_style": prompt_style,
            "output_mode": output_mode,
            "reference_corrections": reference_corrections,
            "enable_correction": reference_corrections > 0,
        },
        "translation_outcome": None,
        "reconstruction_outcome": "not_requested"
        if translation_only
        else "not_started",
        "evaluation": {"status": "not_run" if judge_configuration is not None else "not_requested"},
        "validation": {
            "initial_valid": None,
            "correction_attempted": False,
            "corrected_valid": None,
            "accepted_representation": None,
        },
        "prompts": {},
        "stages": {},
        "corrections": [],
    }
    if system is not None and system.stages:
        metadata["translation_stage_statuses"] = {
            stage: "not_run" for stage in system.stages
        }
    recorder = RunRecorder(directory, metadata)
    calls = RecordedCalls(
        recorder,
        runtime,
        temperature=temperature,
        max_output_tokens=max_output_tokens,
        output_mode=output_mode,
        generation_controls=generation_controls,
        stage_generation_controls=stage_generation_controls,
    )

    def fixture_translation() -> str:
        if representation_file is None:
            raise InputError("fixture_representation_required")
        return representation_file.read_text(encoding="utf-8-sig")

    def generate_translation(stage: str, prompt: CompiledPrompt) -> str:
        return calls.generate(stage, prompt, fixture=fixture_translation)

    try:
        if verbalize_only:
            if representation_file is None:
                raise InputError("representation_required")
            raw_representation = representation_file.read_text(encoding="utf-8-sig")
            recorder.artifact("input", "representation.txt").write_text(
                raw_representation, encoding="utf-8"
            )
        else:
            if packet_file is None:
                raise InputError("packet_required")
            packet = read_json(packet_file)
            recorder.artifact("input", "packet.json").write_bytes(
                packet_file.read_bytes()
            )
            translation = system.translate(
                packet,
                prompt_style=prompt_style,
                services=TranslationServices(
                    save_input=recorder.save_input,
                    generate=generate_translation,
                    save_artifact=recorder.save_translation_artifact,
                ),
            )
            raw_representation = translation.raw_representation
            selected = translation.selected_input

        initial_stage = "input" if verbalize_only else "translator"
        representation, report = recorder.checked_representation(
            raw_representation,
            stage=initial_stage,
            expected_version=translation.schema_version
            if provider != "fixture" and not verbalize_only
            else None,
        )
        accepted_file = stage_file(initial_stage, "representation.json")
        if report["valid"]:
            metadata["translation_outcome"] = (
                "supplied_core_valid"
                if verbalize_only
                else "supplied_fixture_valid"
                if provider == "fixture"
                else "first_pass_valid"
            )
        else:
            metadata["translation_outcome"] = "invalid_initial_representation"
            if provider == "fixture" or verbalize_only:
                raise InputError("invalid_representation")
            representation, accepted_file = correct_references(
                representation,
                report,
                selected,
                attempts=reference_corrections,
                recorder=recorder,
                calls=calls,
            )
        metadata["validation"]["accepted_representation"] = accepted_file
        atomic_write(recorder.artifact("final", "representation.json"),
                     (directory / accepted_file).read_bytes())
        atomic_write(recorder.artifact("final", "validation.json"),
                     (directory / accepted_file).with_name("validation.json").read_bytes())
        metadata["artifacts"].update(
            {
                "accepted_attempt": accepted_file,
                "final_representation": stage_file("final", "representation.json"),
                "final_validation": stage_file("final", "validation.json"),
            }
        )
        recorder.save()
        if not translation_only:
            reconstruction = reconstruct(representation, recorder=recorder, calls=calls)
            if judge_configuration is not None:
                from .evaluation import judge_pair, original_source_text

                judge_pair(original_source_text(packet), reconstruction,
                           judge=judge_configuration, recorder=recorder)
        metadata["status"] = (
            "completed_fixture" if provider == "fixture" else "completed"
        )
        metadata["stage"] = "complete"
        exit_code = 0
    except KeyboardInterrupt:
        metadata["status"] = "interrupted"
        metadata["finished_at"] = datetime.now(timezone.utc).isoformat()
        metadata["failure"] = {"category": "interrupted"}
        if judge_configuration is not None and metadata["evaluation"]["status"] == "not_run":
            metadata["evaluation"] = {"status": "skipped", "reason": "preceding_stage_interrupted"}
        metadata["usage"] = summarize_usage(metadata["stages"])
        for stage in metadata.get("translation_stage_statuses", {}):
            if metadata["translation_stage_statuses"][stage] == "running":
                metadata["translation_stage_statuses"][stage] = "interrupted"
        recorder.save()
        raise
    except (
        InputError,
        CompletionFailure,
        OSError,
        UnicodeError,
        ValueError,
        TypeError,
        RecursionError,
    ) as exc:
        if isinstance(exc, TranslationStageError):
            metadata["stage"] = exc.stage + "_validation"
            metadata["translation_outcome"] = "invalid_staged_intermediate"
            diagnostic = {"category": str(exc), "translation_stage": exc.stage}
        elif isinstance(exc, CompletionFailure):
            diagnostic = exc.diagnostic()
        elif isinstance(exc, InputError):
            diagnostic = {"category": str(exc)}
        else:
            # Never include external exception messages, file contents, or credentials.
            diagnostic = {
                "category": "io_or_processing_failure",
                "exception_type": type(exc).__name__,
            }
            if isinstance(exc, ArtifactIOError):
                diagnostic["storage"] = exc.details
            pending = metadata["stages"].get(metadata["stage"], {})
            if pending.get("request_state") == "uncertain":
                diagnostic["completion_metadata"] = pending
        metadata["status"] = "failed"
        if judge_configuration is not None and metadata["evaluation"]["status"] == "not_run":
            metadata["evaluation"] = {"status": "skipped", "reason": "preceding_stage_failed"}
        for stage in metadata.get("translation_stage_statuses", {}):
            if metadata["translation_stage_statuses"][stage] == "running":
                metadata["translation_stage_statuses"][stage] = "failed"
        metadata["failure"] = diagnostic
        write_json(
            directory / "failure.json", {"stage": metadata["stage"], **diagnostic}
        )
        exit_code = 2
    metadata["finished_at"] = datetime.now(timezone.utc).isoformat()
    metadata["usage"] = summarize_usage(metadata["stages"])
    recorder.save()
    failure = metadata.get("failure", {})
    category = failure.get("category")
    return RunResult(
        metadata["status"],
        directory,
        exit_code,
        category,
        failure_hint(category) if category else None,
        metadata["translation_outcome"],
        metadata["usage"],
    )
