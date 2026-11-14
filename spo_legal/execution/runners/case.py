"""Coordinate one prepared packet or supplied SR through the requested operations."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from spo_legal.artifacts.layout import ARTIFACT_LAYOUT_VERSION, stage_file
from spo_legal.artifacts.recorder import RunRecorder, write_json
from spo_legal.correction.procedure import correct_references
from spo_legal.correction.prompts import REFERENCE_CORRECTION_PROMPT_VERSION
from spo_legal.diagnostics import failure_hint
from spo_legal.errors import InputError
from spo_legal.execution.reports.usage import summarize_usage
from spo_legal.execution.results import RunResult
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
from spo_legal.prompts.common import PROMPT_STYLES, CompiledPrompt
from spo_legal.reconstruction.procedure import reconstruct
from spo_legal.reconstruction.prompts import VERBALIZER_PROMPT_VERSION
from spo_legal.representation.schema import read_json
from spo_legal.storage import (
    ArtifactIOError,
    atomic_write,
    preflight_storage,
    storage_path,
)
from spo_legal.translation.contracts import (
    TranslationServices,
    TranslationStageError,
    correction_limit,
    validate_validation_mode,
)
from spo_legal.translation.registry import get_translation_system


def _load_case_input(
    recorder,
    calls,
    *,
    packet_file,
    representation_file,
    origin_translation_dir,
    verbalize_only,
    judge_configuration,
    system,
    prompt_style,
    validation_mode,
):
    """Load a supplied SR, or translate the original packet exactly once."""
    metadata = recorder.metadata
    packet = translation = selected = None

    def fixture_translation() -> str:
        if representation_file is None:
            raise InputError("fixture_representation_required")
        return representation_file.read_text(encoding="utf-8-sig")

    def generate_translation(stage: str, prompt: CompiledPrompt) -> str:
        return calls.generate(stage, prompt, fixture=fixture_translation)

    if verbalize_only:
        if representation_file is None:
            raise InputError("representation_required")
        supplied_bytes = representation_file.read_bytes()
        raw_representation = supplied_bytes.decode("utf-8-sig")
        atomic_write(recorder.artifact("input", "representation.txt"), supplied_bytes)
        metadata["input_files"] = {"representation": {
            "path": str(representation_file),
            "sha256": hashlib.sha256(supplied_bytes).hexdigest(),
        }}
        if origin_translation_dir is not None:
            recorder.retain_translation(origin_translation_dir, supplied_bytes)
        if judge_configuration is not None:
            packet_bytes = packet_file.read_bytes()
            packet = read_json(packet_file)
            atomic_write(recorder.artifact("input", "packet.json"), packet_bytes)
            metadata["input_files"]["packet"] = {
                "path": str(packet_file),
                "sha256": hashlib.sha256(packet_bytes).hexdigest(),
            }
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
                validation_mode=validation_mode,
            ),
        )
        raw_representation = translation.raw_representation
        selected = translation.selected_input
    return raw_representation, packet, translation, selected


def _accept_representation(
    raw_representation,
    recorder,
    calls,
    *,
    translation,
    selected,
    provider,
    verbalize_only,
    origin_translation_dir,
    validation_mode,
    reference_corrections,
):
    """Keep accepted SRs separate from diagnostic candidates and restricted repair."""
    metadata, directory = recorder.metadata, recorder.directory
    initial_stage = "input" if origin_translation_dir is not None else "translator"
    representation, report = recorder.checked_representation(
        raw_representation,
        stage=initial_stage,
        expected_version=translation.schema_version
        if provider != "fixture" and not verbalize_only
        else None,
    )
    accepted_file = stage_file(initial_stage, "representation.json")
    if not verbalize_only and (validation_mode == "observe" or translation.validation_errors):
        stage_errors = list(translation.validation_errors)
        if stage_errors or not report["valid"]:
            candidate_report = {
                **report, "valid": False, "structural_valid": report["valid"],
                "errors": [*stage_errors, *report["errors"]],
                "validation_mode": validation_mode, "candidate_only": True,
                "skipped_checks": list(translation.skipped_checks),
                "meaning_assessed": False,
            }
            atomic_write(recorder.artifact("final", "candidate.json"),
                         (directory / accepted_file).read_bytes())
            write_json(recorder.artifact("final", "candidate_validation.json"), candidate_report)
            metadata["translation_outcome"] = "candidate_with_validation_errors"
            for error in stage_errors:
                stage = error.get("stage", "translator")
                if stage in metadata.get("translation_stage_statuses", {}):
                    metadata["translation_stage_statuses"][stage] = "continued_with_errors"
            metadata["validation"].update(pipeline_valid=False, accepted_representation=None)
            metadata["artifacts"].update(
                candidate_representation=stage_file("final", "candidate.json"),
                candidate_validation=stage_file("final", "candidate_validation.json"),
            )
            metadata["stage"] = "translation_observation"
            recorder.save()
            raise InputError("translation_validation_errors")
    if report["valid"]:
        if origin_translation_dir is not None:
            accepted_file = stage_file("translator", "representation.json")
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
    metadata["validation"]["pipeline_valid"] = True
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
    return representation


def _run_downstream(
    representation,
    packet,
    recorder,
    calls,
    *,
    translation_only,
    judge_configuration,
):
    """Reconstruct from SR alone; only the judge receives the original text."""
    if not translation_only:
        if judge_configuration is not None:
            from spo_legal.evaluation.inputs import source_elements
            from spo_legal.execution.runners.evaluation import judge_pair

            # Validate the original selection before spending on reconstruction.
            # Only the judge receives this text; reconstruct() receives the SR alone.
            evaluation_source = source_elements(packet, representation)
        reconstruction = reconstruct(representation, recorder=recorder, calls=calls)
        if judge_configuration is not None:
            judge_pair(evaluation_source, reconstruction,
                       judge=judge_configuration, recorder=recorder)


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
    reference_corrections: int | None = None,
    enable_correction: bool | None = None,
    translation_system: str = "direct",
    validation_mode: str = "strict",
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
    reference_corrections = correction_limit(
        translation_system, reference_corrections, enable_correction
    )
    validate_validation_mode(validation_mode, translation_system, reference_corrections)
    if verbalize_only and validation_mode != "strict":
        raise InputError("observation_requires_translation")
    if prompt_style not in PROMPT_STYLES:
        raise InputError("invalid_prompt_style")
    if output_mode not in ("schema", "json"):
        raise InputError("invalid_output_mode")
    system = None if verbalize_only else get_translation_system(translation_system)
    if max_output_tokens is None:
        max_output_tokens = getattr(
            system, "default_max_output_tokens", DEFAULT_MAX_OUTPUT_TOKENS
        )
    validate_max_output_tokens(max_output_tokens, allow_remaining_context=provider == "chat_endpoint")
    if provider == "fixture" and system is not None and system.name in {"staged", "direct_compiled"}:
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
            "validation_mode": validation_mode,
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
        resume_source=resume_source,
    )

    try:
        raw_representation, packet, translation, selected = _load_case_input(
            recorder, calls, packet_file=packet_file, representation_file=representation_file,
            origin_translation_dir=origin_translation_dir, verbalize_only=verbalize_only,
            judge_configuration=judge_configuration, system=system,
            prompt_style=prompt_style, validation_mode=validation_mode,
        )
        representation = _accept_representation(
            raw_representation, recorder, calls, translation=translation, selected=selected,
            provider=provider, verbalize_only=verbalize_only,
            origin_translation_dir=origin_translation_dir, validation_mode=validation_mode,
            reference_corrections=reference_corrections,
        )
        _run_downstream(representation, packet, recorder, calls,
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
            metadata["translation_outcome"] = "invalid_translation_intermediate"
            if translation_system == "staged":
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
        # Invalid model output is a terminal experimental outcome. Infrastructure
        # failures/interruption remain unfinished; resuming never silently retries
        # a diagnostic candidate or truncation to obtain a better answer.
        metadata["resume_terminal"] = (
            isinstance(exc, InputError) and not str(exc).startswith("resume_")
            and str(exc) not in {
                "missing_api_key", "invalid_endpoint_credential_file",
                "endpoint_credential_file_unavailable",
            }
        ) or (isinstance(exc, CompletionFailure) and exc.category in {
            "output_limit_reached", "incomplete_model_response",
            "degenerate_whitespace", "degenerate_repetition",
            "degenerate_spo_repetition", "degenerate_reference_pattern",
            "prompt_exceeds_context_no_truncation",
            "prompt_and_output_budget_exceed_context_no_truncation",
        })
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
