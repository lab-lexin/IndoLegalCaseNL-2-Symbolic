"""One packet per run, with inspectable boundaries and retained failed outputs."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from .artifacts import (
    ARTIFACT_LAYOUT_VERSION,
    stage_directory,
    stage_file,
)
from .correction.edits import (
    REFERENCE_EDIT_FORMAT,
    REFERENCE_ERRORS,
    apply_reference_edits,
)
from .correction.prompts import (
    REFERENCE_CORRECTION_PROMPT_VERSION,
    compile_reference_correction,
)
from .diagnostics import failure_hint
from .errors import InputError
from .models.contracts import (
    DEFAULT_MAX_OUTPUT_TOKENS,
    DEFAULT_REQUEST_TIMEOUT,
    DEFAULT_TEMPERATURE,
    MAX_ATTEMPTS,
    CompletionFailure,
    ModelRequest,
    ModelRuntime,
    PreparedRequest,
    validate_max_output_tokens,
    validate_request_timeout,
    validate_temperature,
)
from .models.runtime import create_model_runtime
from .prompts.common import PROMPT_STYLES, CompiledPrompt
from .reconstruction.prompts import (
    VERBALIZER_PROMPT_VERSION,
    compile_verbalizer,
    fixture_rendering,
    verbalizer_input,
)
from .schema import (
    SECTION_SCHEMA_VERSION,
    core_sections,
    parse_json,
    read_json,
    representation_version,
    validate,
)
from .translation.contracts import TranslationServices, correction_limit
from .translation.registry import get_translation_system
from .translation.staged.contracts import STAGES, StagedTranslationError
from .usage import summarize_usage


def write_json(path: Path, value: Any, *, allow_nan: bool = False) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, allow_nan=allow_nan) + "\n",
        encoding="utf-8",
    )


def reference_only(report: dict[str, Any]) -> bool:
    """Only reference errors are eligible for the narrowly scoped correction stage."""
    return bool(report["errors"]) and all(
        error["code"] in REFERENCE_ERRORS for error in report["errors"]
    )


def correction_preservation(
    previous: dict[str, Any], corrected: dict[str, Any], report: dict[str, Any]
) -> dict[str, Any]:
    """Prevent reference repair from deleting records or rewriting unaffected content.

    Called only for well-shaped cores. This is an editing boundary, not a meaning check.
    """
    editable = {error["record_id"] for error in report["errors"]}
    errors = []
    version = representation_version(previous)
    if version != representation_version(corrected):
        return {
            "valid": False,
            "errors": [{"code": "changed_core_format"}],
            "meaning_assessed": False,
        }
    if version == SECTION_SCHEMA_VERSION:
        before_sections = core_sections(previous)
        after_sections = core_sections(corrected)
        if [item["id"] for item in before_sections] != [
            item["id"] for item in after_sections
        ]:
            errors.append({"code": "changed_section_order_or_ids"})
        headings = {item["id"]: item["heading"] for item in after_sections}
        for section in before_sections:
            if headings.get(section["id"]) != section["heading"]:
                errors.append(
                    {
                        "code": "removed_or_changed_section_heading",
                        "section_id": section["id"],
                    }
                )
    for identifier, label in previous["objects"].items():
        if corrected["objects"].get(identifier) != label:
            errors.append(
                {"code": "removed_or_changed_object", "record_id": identifier}
            )
    for container in ("statements", "groups"):
        new_records = {
            record["id"]: (record, section.get("id"))
            for section in core_sections(corrected)
            for record in section[container]
        }
        for section in core_sections(previous):
            for record in section[container]:
                identifier = record["id"]
                if identifier not in new_records:
                    errors.append({"code": "removed_record", "record_id": identifier})
                    continue
                replacement, section_id = new_records[identifier]
                if section_id != section.get("id"):
                    errors.append(
                        {"code": "changed_record_section", "record_id": identifier}
                    )
                if identifier not in editable and record != replacement:
                    errors.append(
                        {"code": "changed_unaffected_record", "record_id": identifier}
                    )
    return {"valid": not errors, "errors": errors, "meaning_assessed": False}


@dataclass(frozen=True)
class RunResult:
    status: str
    output_dir: Path
    exit_code: int
    failure_category: str | None = None
    failure_hint: str | None = None
    translation_outcome: str | None = None
    usage: dict[str, Any] | None = None


REVIEW = """# Manual comparison (pending)

No semantic score has been assigned. Structural validity is not semantic fidelity.
Fixture stages use supplied data or deterministic notation; no model was called.

Compare the packet (if present), representation, and reconstruction independently.
Record source passage ID, relevant statement/group IDs, observed difference, and correction.

| Check | Finding | Source / SPO IDs |
| --- | --- | --- |
| Explicit content omitted | Pending | |
| Unsupported content added | Pending | |
| Labels and referents | Pending | |
| Attribution / negation / modality / quantities | Pending | |
| AND / OR and scope | Pending | |
| Conclusions and their stated grounds | Pending | |
| Information lost by reconstruction | Pending | |

Reviewer:
Date:
Changes proposed (do not overwrite the retained original run):
"""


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
) -> RunResult:
    """Process one packet/core, optionally stopping at SR, and retain each boundary."""
    if verbalize_only and translation_only:
        raise InputError("incompatible_run_modes")
    validate_request_timeout(request_timeout)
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
        )
    run_id = (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + uuid4().hex[:8]
    )
    directory = output_dir.resolve() / run_id
    directory.mkdir(parents=True, exist_ok=False)
    metadata: dict[str, Any] = {
        "run_id": run_id,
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
        "reconstruction_outcome": "not_requested" if translation_only else "not_started",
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
    if system is not None and system.name == "staged":
        metadata["translation_stage_statuses"] = {stage: "not_run" for stage in STAGES}
    write_json(directory / "run.json", metadata)
    (directory / "review.md").write_text(REVIEW, encoding="utf-8")

    def artifact(stage: str, filename: str) -> Path:
        path = directory / stage_file(stage, filename)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def save_prompt(
        stage: str, prompt: CompiledPrompt, mode: str
    ) -> PreparedRequest | None:
        # Keep actual role text separately; the combined file is for human inspection.
        artifact(stage, "system.txt").write_bytes(prompt.instructions.encode("utf-8"))
        artifact(stage, "user.txt").write_bytes(prompt.user_payload.encode("utf-8"))
        artifact(stage, "prompt.txt").write_bytes(prompt.readable().encode("utf-8"))
        request = (
            runtime.prepare(
                ModelRequest(
                    prompt.instructions,
                    prompt.user_payload,
                    output_mode=mode,
                    temperature=temperature,
                    schema_version=prompt.schema_version,
                    response_schema=prompt.response_schema,
                    max_output_tokens=max_output_tokens,
                )
            )
            if runtime is not None
            else None
        )
        request_bytes = request.encoded_body if request is not None else None
        if request_bytes is not None:
            artifact(stage, "request.json").write_bytes(request_bytes)
        metadata["prompts"][stage] = {
            **prompt.metadata(),
            "directory": stage_directory(stage),
            "generation_config": request.generation_config
            if request is not None
            else None,
            "request_sha256": hashlib.sha256(request_bytes).hexdigest()
            if request_bytes is not None
            else None,
        }
        write_json(directory / "run.json", metadata)
        return request

    def completion(stage: str, request: PreparedRequest) -> str:
        metadata["stage"] = stage
        if stage == "translator" or stage in STAGES:
            metadata["model_translation"] = True
        write_json(directory / "run.json", metadata)
        try:
            if runtime is None:
                raise InputError("missing_model_runtime")
            runtime.configure()
            metadata["requested_models"] = runtime.requested_models
            write_json(directory / "run.json", metadata)
            result = runtime.complete(request, stage=stage)
        except CompletionFailure as exc:
            metadata["stages"][stage] = {
                **metadata["prompts"][stage],
                **exc.diagnostic(),
            }
            write_json(artifact(stage, "metadata.json"), metadata["stages"][stage])
            if exc.text is not None:
                artifact(stage, "response.txt").write_bytes(exc.text.encode("utf-8"))
            raise
        metadata["stages"][stage] = {**metadata["prompts"][stage], **result.metadata}
        write_json(artifact(stage, "metadata.json"), metadata["stages"][stage])
        artifact(stage, "response.txt").write_bytes(result.text.encode("utf-8"))
        return result.text

    def save_translation_input(stage: str, value: dict[str, Any]) -> None:
        metadata["stage"] = stage
        if stage in metadata.get("translation_stage_statuses", {}):
            metadata["translation_stage_statuses"][stage] = "running"
        write_json(artifact(stage, "input.json"), value)
        write_json(directory / "run.json", metadata)

    def save_translation_artifact(stage: str, filename: str, value: Any) -> None:
        if stage not in STAGES or filename not in {
            "output.json", "validation.json", "resolved.json", "replacements.json",
            "source_links.json", "tree.json", "mappings.json",
        }:
            raise InputError("unknown_translation_artifact")
        write_json(artifact(stage, filename), value, allow_nan=filename == "output.json")
        metadata["artifacts"][f"{stage}_{Path(filename).stem}"] = stage_file(
            stage, filename
        )
        if filename == "validation.json":
            metadata["stage"] = stage + "_validation"
            metadata["translation_stage_statuses"][stage] = (
                "passed_structure" if value["valid"] else "failed"
            )
        write_json(directory / "run.json", metadata)

    def generate_translation(stage: str, prompt: CompiledPrompt) -> str:
        request = save_prompt(stage, prompt, output_mode)
        if provider != "fixture":
            if request is None:
                raise InputError("missing_model_runtime")
            return completion(stage, request)
        if representation_file is None:
            raise InputError("fixture_representation_required")
        raw = representation_file.read_text(encoding="utf-8-sig")
        artifact(stage, "response.txt").write_text(raw, encoding="utf-8")
        metadata["stages"][stage] = {
            **metadata["prompts"][stage],
            "provider": "fixture",
            "model_called": False,
            "origin": "supplied_representation_file",
        }
        write_json(artifact(stage, "metadata.json"), metadata["stages"][stage])
        return raw

    def checked_representation(
        raw: str, *, stage: str = "translator", expected_version: str | None = None
    ) -> tuple[Any, dict[str, Any]]:
        """Retain each attempt separately; the caller decides eligibility and acceptance."""
        is_correction = stage.startswith("reference_correction")
        metadata["stage"] = stage + "_validation" if is_correction else "validation"
        try:
            value = parse_json(raw)
        except InputError as exc:
            write_json(
                artifact(stage, "validation.json"),
                {
                    "valid": False,
                    "schema_version": None,
                    "errors": [{"path": "$", "code": str(exc)}],
                    "meaning_assessed": False,
                },
            )
            metadata["validation"][
                "corrected_valid" if is_correction else "initial_valid"
            ] = False
            metadata["translation_outcome"] = (
                "invalid_after_reference_correction"
                if is_correction
                else "invalid_initial_representation"
            )
            raise InputError("invalid_representation_json") from None
        report = validate(value, expected_version=expected_version)
        metadata["schema_version"] = report["schema_version"]
        # Invalid numeric outputs are retained as parsed, never silently repaired.
        write_json(artifact(stage, "representation.json"), value, allow_nan=True)
        write_json(artifact(stage, "validation.json"), report)
        metadata["validation"][
            "corrected_valid" if is_correction else "initial_valid"
        ] = report["valid"]
        write_json(directory / "run.json", metadata)
        return value, report

    try:
        if verbalize_only:
            if representation_file is None:
                raise InputError("representation_required")
            raw_representation = representation_file.read_text(encoding="utf-8-sig")
            artifact("input", "representation.txt").write_text(
                raw_representation, encoding="utf-8"
            )
        else:
            if packet_file is None:
                raise InputError("packet_required")
            packet = read_json(packet_file)
            artifact("input", "packet.json").write_bytes(packet_file.read_bytes())
            translation = system.translate(
                packet,
                prompt_style=prompt_style,
                services=TranslationServices(
                    save_input=save_translation_input,
                    generate=generate_translation,
                    save_artifact=save_translation_artifact,
                ),
            )
            raw_representation = translation.raw_representation
            selected = translation.selected_input

        initial_stage = "input" if verbalize_only else "translator"
        representation, report = checked_representation(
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
            if (
                provider == "fixture"
                or verbalize_only
                or not reference_corrections
                or not reference_only(report)
            ):
                raise InputError("invalid_representation")
            for attempt in range(1, reference_corrections + 1):
                stage = (
                    "reference_correction"
                    if attempt == 1
                    else f"reference_correction_{attempt}"
                )
                correction_prompt = compile_reference_correction(
                    selected, json.dumps(representation, ensure_ascii=False), report
                )
                write_json(
                    artifact(stage, "input.json"),
                    {
                        "source": selected,
                        "previous_representation": representation,
                        "validation": report,
                    },
                )
                correction_request = save_prompt(stage, correction_prompt, output_mode)
                metadata["validation"]["correction_attempted"] = True
                metadata["translation_outcome"] = "reference_correction_incomplete"
                attempt_metadata = {
                    "attempt": attempt,
                    "stage": stage,
                    "directory": stage_directory(stage),
                    "valid": None,
                    "error_count": None,
                    "preservation_valid": None,
                    "edits_valid": None,
                    "edit_format": REFERENCE_EDIT_FORMAT,
                }
                metadata["corrections"].append(attempt_metadata)
                edits_raw = completion(stage, correction_request)
                metadata["stage"] = stage + "_edits"
                try:
                    edits = parse_json(edits_raw)
                except InputError as exc:
                    edit_report = {
                        "valid": False,
                        "edit_format": REFERENCE_EDIT_FORMAT,
                        "errors": [{"path": "$", "code": str(exc)}],
                        "meaning_assessed": False,
                    }
                    write_json(artifact(stage, "edits_validation.json"), edit_report)
                    attempt_metadata.update(edits_valid=False)
                    metadata["translation_outcome"] = "rejected_reference_edits"
                    raise InputError("invalid_reference_edits_json") from None
                write_json(artifact(stage, "edits.json"), edits, allow_nan=True)
                corrected, edit_report = apply_reference_edits(
                    representation, edits, report
                )
                write_json(artifact(stage, "edits_validation.json"), edit_report)
                attempt_metadata["edits_valid"] = edit_report["valid"]
                if not edit_report["valid"]:
                    metadata["translation_outcome"] = "rejected_reference_edits"
                    raise InputError("invalid_reference_edits")
                corrected, corrected_report = checked_representation(
                    json.dumps(corrected, ensure_ascii=False),
                    stage=stage,
                    expected_version=representation_version(representation),
                )
                attempt_metadata.update(
                    valid=corrected_report["valid"],
                    error_count=len(corrected_report["errors"]),
                )
                preservation = correction_preservation(
                    representation, corrected, report
                )
                write_json(artifact(stage, "preservation.json"), preservation)
                attempt_metadata["preservation_valid"] = preservation["valid"]
                if not preservation["valid"]:
                    metadata["stage"] = stage + "_preservation"
                    metadata["translation_outcome"] = (
                        "rejected_changed_reference_correction"
                    )
                    raise InputError("correction_changed_unaffected_content")
                # Cycles and other structural failures cannot trigger another repair.
                if not corrected_report["valid"] and not reference_only(
                    corrected_report
                ):
                    metadata["translation_outcome"] = (
                        "invalid_after_reference_correction"
                    )
                    raise InputError("invalid_representation")
                if corrected_report["valid"]:
                    representation = corrected
                    accepted_file = stage_file(stage, "representation.json")
                    metadata["translation_outcome"] = "valid_after_reference_correction"
                    break
                metadata["translation_outcome"] = "invalid_after_reference_correction"
                if attempt == reference_corrections:
                    raise InputError("invalid_representation")
                # Next attempt sees the assembled SR, never the previous edit response.
                representation, report = corrected, corrected_report
        metadata["validation"]["accepted_representation"] = accepted_file
        artifact("final", "representation.json").write_bytes(
            (directory / accepted_file).read_bytes()
        )
        artifact("final", "validation.json").write_bytes(
            (directory / accepted_file).with_name("validation.json").read_bytes()
        )
        metadata["artifacts"].update(
            {
                "accepted_attempt": accepted_file,
                "final_representation": stage_file("final", "representation.json"),
                "final_validation": stage_file("final", "validation.json"),
            }
        )
        write_json(directory / "run.json", metadata)
        if not translation_only:
            metadata["reconstruction_outcome"] = "incomplete"
            core = verbalizer_input(representation)
            write_json(artifact("verbalizer", "input.json"), core)
            reconstruction_prompt = compile_verbalizer(core)
            reconstruction_request = save_prompt(
                "verbalizer", reconstruction_prompt, "text"
            )
            if provider == "fixture":
                reconstruction = fixture_rendering(core)
                metadata["stages"]["verbalizer"] = {
                    **metadata["prompts"]["verbalizer"],
                    "provider": "fixture",
                    "model_called": False,
                    "origin": "deterministic_spo_rendering",
                }
                write_json(
                    artifact("verbalizer", "metadata.json"),
                    metadata["stages"]["verbalizer"],
                )
                artifact("verbalizer", "response.txt").write_text(
                    reconstruction, encoding="utf-8"
                )
            else:
                reconstruction = completion("verbalizer", reconstruction_request)
            artifact("final", "reconstruction.txt").write_bytes(
                reconstruction.encode("utf-8")
            )
            metadata["artifacts"]["reconstruction"] = stage_file(
                "final", "reconstruction.txt"
            )
            metadata["reconstruction_outcome"] = "completed"
        metadata["status"] = (
            "completed_fixture" if provider == "fixture" else "completed"
        )
        metadata["stage"] = "complete"
        exit_code = 0
    except (
        InputError,
        CompletionFailure,
        OSError,
        UnicodeError,
        ValueError,
        TypeError,
        RecursionError,
    ) as exc:
        if isinstance(exc, StagedTranslationError):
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
        metadata["status"] = "failed"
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
    write_json(directory / "run.json", metadata)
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
