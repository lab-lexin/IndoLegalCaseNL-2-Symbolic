"""Coordinate one prepared packet or supplied SR through the requested operations.

Order: validate settings → create the run directory and metadata → load or
translate the input (``load_input``) → repair and accept the SR, or keep it as a candidate
(``acceptance``) → reconstruct and judge (``downstream``). A stop at any point is
classified by ``failures``.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from spo_legal.artifacts.layout import ARTIFACT_LAYOUT_VERSION
from spo_legal.artifacts.recorder import RunRecorder, write_json
from spo_legal.diagnostics import failure_hint
from spo_legal.errors import InputError
from spo_legal.execution.reports.usage import summarize_usage
from spo_legal.execution.results import RunResult
from spo_legal.execution.runners.case.acceptance import accept_representation
from spo_legal.execution.runners.case.downstream import run_downstream
from spo_legal.execution.runners.case.failures import (
    failure_diagnostic,
    interrupted_translation_report,
    is_terminal_failure,
    mark_running_stages,
    record_failed_translation,
)
from spo_legal.execution.runners.case.load_input import load_case_input
from spo_legal.models.calls import RecordedCalls
from spo_legal.models.contracts import (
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
from spo_legal.models.generation import (
    validate_generation_controls,
    validate_stage_generation_controls,
)
from spo_legal.models.runtime import create_model_runtime
from spo_legal.prompts.common import PROMPT_STYLES
from spo_legal.reconstruction.prompts import VERBALIZER_PROMPT_VERSION
from spo_legal.storage import preflight_storage, storage_path
from spo_legal.translation.registry import get_translation_workflow
from spo_legal.translation.settings import validate_validation_mode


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
    max_output_tokens: int | str | None = None,
    translation_system: str = "direct",
    validation_mode: str | None = None,
    model_runtime: ModelRuntime | None = None,
    connection_file: Path | None = None,
    generation_controls: dict[str, Any] | None = None,
    stage_generation_controls: dict[str, dict[str, Any]] | None = None,
    judge_configuration=None,
    origin_translation_dir: Path | None = None,
    resume_source: Path | None = None,
) -> RunResult:
    """Process one packet/core, optionally stopping at SR, and retain each boundary."""
    if verbalize_only and translation_only:
        raise InputError("incompatible_run_modes")
    if origin_translation_dir is not None and not verbalize_only:
        raise InputError("saved_translation_requires_verbalize_only")
    if judge_configuration is not None and (
        translation_only or (verbalize_only and packet_file is None)
    ):
        raise InputError("evaluation_requires_source_and_reconstruction")
    validate_request_timeout(
        request_timeout, maximum=86400 if provider in {"chat_endpoint", "openrouter"} else 120
    )
    generation_controls = validate_generation_controls(generation_controls or {})
    stage_generation_controls = validate_stage_generation_controls(stage_generation_controls or {})
    if provider == "fixture" and (connection_file is not None or generation_controls or stage_generation_controls):
        raise InputError("fixture_model_settings_not_supported")
    validate_temperature(temperature)
    if validation_mode is None:  # observe by default; supplied SRs are always checked strictly
        validation_mode = "strict" if verbalize_only else "observe"
    validate_validation_mode(validation_mode, translation_system)
    if verbalize_only and validation_mode != "strict":
        raise InputError("observation_requires_translation")
    if prompt_style not in PROMPT_STYLES:
        raise InputError("invalid_prompt_style")
    if output_mode not in ("schema", "json"):
        raise InputError("invalid_output_mode")
    system = None if verbalize_only else get_translation_workflow(translation_system)
    if max_output_tokens is None:
        max_output_tokens = getattr(
            system, "default_max_output_tokens", DEFAULT_MAX_OUTPUT_TOKENS
        )
    validate_max_output_tokens(max_output_tokens, allow_remaining_context=provider == "chat_endpoint")
    # A fixture supplies a finished SR, which only a0 (the model writes the SR) can use.
    if provider == "fixture" and system is not None and system.name != "direct":
        raise InputError("tree_translation_fixture_not_supported")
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
    from spo_legal.execution.resume import attempts
    previous_attempts = attempts(storage_path(output_dir)) if resume_source else []
    directory = storage_path(output_dir) / run_id
    directory.mkdir(parents=True, exist_ok=False)
    storage_report = preflight_storage(directory)
    metadata: dict[str, Any] = {
        "run_id": run_id,
        "attempt_number": len(previous_attempts) + 1,
        "resume_source": str(resume_source) if resume_source else None,
        "resume_terminal": False,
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
            "validation_mode": validation_mode,
        },
        "reconstruction_outcome": "not_requested"
        if translation_only
        else "not_started",
        "evaluation": {"status": "not_run" if judge_configuration is not None else "not_requested"},
        "validation": {
            "initial_valid": None,
            "accepted_representation": None,
        },
        "prompts": {},
        "stages": {},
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
        resume_source=resume_source,
    )

    try:
        raw_representation, packet, translation, selected = load_case_input(
            recorder, calls, packet_file=packet_file, representation_file=representation_file,
            origin_translation_dir=origin_translation_dir, verbalize_only=verbalize_only,
            judge_configuration=judge_configuration, system=system,
            prompt_style=prompt_style, validation_mode=validation_mode,
        )
        representation = accept_representation(
            raw_representation, recorder, translation=translation, selected=selected,
            provider=provider, verbalize_only=verbalize_only,
            origin_translation_dir=origin_translation_dir, validation_mode=validation_mode,
        )
        run_downstream(representation, packet, recorder, calls,
                        translation_only=translation_only, judge_configuration=judge_configuration)
        metadata["status"] = (
            "completed_fixture" if provider == "fixture" else "completed"
        )
        metadata["stage"] = "complete"
        metadata["resume_terminal"] = True
        exit_code = 0
    except KeyboardInterrupt:
        metadata["status"] = "interrupted"
        metadata["finished_at"] = datetime.now(timezone.utc).isoformat()
        metadata["failure"] = {"category": "interrupted"}
        if not verbalize_only and "translation_report" not in metadata:
            metadata["translation_report"] = interrupted_translation_report(metadata)
        if judge_configuration is not None and metadata["evaluation"]["status"] == "not_run":
            metadata["evaluation"] = {"status": "skipped", "reason": "preceding_stage_interrupted"}
        metadata["usage"] = summarize_usage(metadata["stages"])
        mark_running_stages(metadata, "interrupted")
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
        diagnostic = failure_diagnostic(exc, metadata)
        metadata["status"] = "failed"
        metadata["resume_terminal"] = is_terminal_failure(exc)
        if judge_configuration is not None and metadata["evaluation"]["status"] == "not_run":
            metadata["evaluation"] = {"status": "skipped", "reason": "preceding_stage_failed"}
        mark_running_stages(metadata, "failed")
        metadata["failure"] = diagnostic
        if not verbalize_only:
            record_failed_translation(metadata, diagnostic)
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
        (metadata.get("translation_report") or {}).get("outcome"),
        metadata["usage"],
    )
