"""Resolve a translation experiment using the existing model adapters and profiles."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from spo_legal.errors import InputError
from spo_legal.config_values import (
    require_fields,
    choose,
    boolean,
    project_path,
    unique_fields,
    fingerprint,
)
from spo_legal.models.contracts import (
    DEFAULT_MAX_OUTPUT_TOKENS,
    DEFAULT_REQUEST_TIMEOUT,
    DEFAULT_TEMPERATURE,
    ModelRuntime,
    validate_max_output_tokens,
    validate_request_timeout,
    validate_temperature,
)
from spo_legal.models.generation import read_generation_controls
from spo_legal.models.adapters.gemini.settings import (
    validate_controls as validate_gemini_controls,
)
from spo_legal.models.adapters.openrouter.settings import (
    validate_controls as validate_openrouter_controls,
)
from spo_legal.models.runtime import MODEL_PROVIDERS, create_model_runtime
from spo_legal.prompts.common import PROMPT_STYLES
from spo_legal.translation.contracts import correction_limit, validate_validation_mode
from spo_legal.translation.registry import TRANSLATION_SYSTEMS, get_translation_system
from spo_legal.execution.scheduling import CONCURRENT_PROVIDERS, validate_concurrency

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class ResolvedExperiment:
    """Credential-free recording data plus arguments for the shared batch runner."""

    output_dir: Path
    record: dict[str, Any]
    batch_options: dict[str, Any] = field(repr=False)
    runtime: ModelRuntime = field(repr=False)


def resolve_experiment(
    config_file: Path,
    *,
    project_root: Path = PROJECT_ROOT,
    env_file: Path | None = None,
) -> ResolvedExperiment:
    """Read settings without credentials, model calls, server control or output writes.

    Config paths and references are project-relative. Adapter construction validates
    the selected connection; its credential lookup remains deferred until execution.
    """
    root = project_root.resolve()
    path = (root / config_file).resolve()
    try:
        raw = path.read_bytes()
        value = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise InputError("unreadable_experiment_config") from None
    config = require_fields(
        value,
        required={
            "format_version",
            "experiment_id",
            "manifest",
            "translation",
            "model",
        },
        optional={"purpose", "reconstruction", "execution", "output_root", "evaluation"},
    )
    if type(config["format_version"]) is not int or config["format_version"] != 1:
        raise InputError("unsupported_experiment_config_version")
    identifier = config["experiment_id"]
    if not isinstance(identifier, str) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_-]*", identifier
    ):
        raise InputError("invalid_experiment_id")
    purpose = choose(
        config.get("purpose", "development"), ("development", "silver_generation", "evaluation")
    )
    manifest = project_path(config["manifest"], root)
    if not manifest.is_file():
        raise InputError("experiment_manifest_unavailable")
    reconstruction = boolean(config.get("reconstruction", False))
    translation = require_fields(
        config["translation"],
        required={"system"},
        optional={"prompt_style", "output_mode", "correction", "reference_corrections", "validation_mode"},
    )
    system_name = choose(translation["system"], TRANSLATION_SYSTEMS)
    system = get_translation_system(system_name)
    prompt_style = choose(translation.get("prompt_style", "few-shot"), PROMPT_STYLES)
    output_mode = choose(translation.get("output_mode", "schema"), ("schema", "json"))
    correction = boolean(translation.get("correction", False))
    requested_repairs = translation.get("reference_corrections")
    repairs = correction_limit(system_name, requested_repairs, correction)
    validation_mode = translation.get("validation_mode", "strict")
    validate_validation_mode(validation_mode, system_name, repairs)
    if not correction and requested_repairs not in (None, 0):
        raise InputError("incompatible_correction_settings")
    execution = require_fields(
        config.get("execution", {}),
        required=set(),
        optional={"concurrency", "stop_on_failure", "continuable"},
    )
    concurrency = execution.get("concurrency", 1)
    validate_concurrency(concurrency)
    stop_on_failure = boolean(
        execution.get("stop_on_failure", system_name == "staged")
    )
    continuable = boolean(execution.get("continuable", False))
    if continuable and (reconstruction or repairs):
        raise InputError("continuable_requires_translation_only_correction_off")
    model = require_fields(
        config["model"],
        required={"provider"},
        optional={
            "name",
            "connection_config",
            "generation_config",
            "stage_generation_configs",
            "temperature",
            "max_output_tokens",
            "request_timeout_seconds",
        },
    )
    provider = choose(model["provider"], MODEL_PROVIDERS)
    if concurrency > 1 and provider not in CONCURRENT_PROVIDERS:
        raise InputError("concurrent_cases_require_supported_provider")
    name = model.get("name")
    if name is not None and (not isinstance(name, str) or not name.strip()):
        raise InputError("invalid_model_name")
    if provider in {"gemini", "openrouter"} and name is None:
        raise InputError("experiment_model_name_required")
    connection = (
        project_path(model["connection_config"], root)
        if "connection_config" in model
        else None
    )
    generation = (
        project_path(model["generation_config"], root)
        if "generation_config" in model
        else None
    )
    controls = read_generation_controls(generation)
    stage_profiles = model.get("stage_generation_configs", {})
    allowed_stages = {"translator", "verbalizer", *system.stages}
    if (not isinstance(stage_profiles, dict)
            or stage_profiles.keys() - allowed_stages):
        raise InputError("invalid_stage_generation_configs")
    stage_paths = {stage: project_path(filename, root) for stage, filename in stage_profiles.items()}
    stage_controls = {stage: read_generation_controls(filename)
                      for stage, filename in stage_paths.items()}
    temperature = model.get("temperature", DEFAULT_TEMPERATURE)
    validate_temperature(temperature)
    allowance = model.get(
        "max_output_tokens",
        getattr(system, "default_max_output_tokens", DEFAULT_MAX_OUTPUT_TOKENS),
    )
    validate_max_output_tokens(allowance, allow_remaining_context=provider == "chat_endpoint")
    timeout = model.get("request_timeout_seconds", DEFAULT_REQUEST_TIMEOUT)
    validate_request_timeout(
        timeout, maximum=86400 if provider in {"chat_endpoint", "openrouter"} else 120
    )
    environment = (root / env_file).resolve() if env_file is not None else None
    if environment is not None and not environment.is_file():
        raise InputError("experiment_env_file_unavailable")
    runtime = create_model_runtime(
        provider,
        env_file=environment,
        translator_model=name,
        verbalizer_model=name if reconstruction else None,
        verbalizer_enabled=reconstruction,
        connection_file=connection,
        request_timeout=timeout,
    )
    # Reuse adapter-declared capabilities without constructing a synthetic prompt.
    policy = runtime.request_policy
    if provider == "gemini":
        validate_gemini_controls(controls)
    if provider == "openrouter":
        validate_openrouter_controls(controls)
    for override in stage_controls.values():
        effective = {**controls, **override}
        if provider == "gemini":
            validate_gemini_controls(effective)
        elif provider == "openrouter":
            validate_openrouter_controls(effective)
        elif effective.keys() - set(policy["capabilities"]["generation_controls"]):
            raise InputError("unsupported_generation_controls")
    if provider == "chat_endpoint":
        capabilities = policy["capabilities"]
        if controls.keys() - set(capabilities["generation_controls"]):
            raise InputError("unsupported_generation_controls")
        if output_mode not in capabilities["output_modes"] or (
            reconstruction and "text" not in capabilities["output_modes"]
        ):
            raise InputError("unsupported_endpoint_output_mode")
        name = runtime.requested_models["translator"]
    output = project_path(config.get("output_root", "runs"), root) / purpose / identifier
    settings = {
        "provider": provider,
        "translation_system": system_name,
        "validation_mode": validation_mode,
        "translation_only": not reconstruction,
        "translator_model": name,
        "verbalizer_model": name if reconstruction else None,
        "temperature": temperature,
        "max_output_tokens": allowance,
        "prompt_style": prompt_style,
        "output_mode": output_mode,
        "reference_corrections": repairs,
        "enable_correction": repairs > 0,
        "stop_on_failure": stop_on_failure,
        "generation_controls": controls,
        "stage_generation_controls": stage_controls,
        "request_timeout": timeout,
    }
    record = {
        "format_version": 1,
        "experiment_id": identifier,
        "purpose": purpose,
        "project_root": str(root),
        "output_dir": str(output),
        "configuration": {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()},
        "manifest": fingerprint(manifest),
        "model": {
            "provider": provider,
            "name": name,
            "connection_config": (
                {"path": str(connection), "sha256": policy["connection_sha256"]}
                if connection
                else None
            ),
            "generation_config": fingerprint(generation) if generation else None,
            "stage_generation_configs": {stage: fingerprint(path)
                                         for stage, path in stage_paths.items()},
            "request_policy": policy,
        },
        "settings": settings,
        "execution": {"concurrency": concurrency, "stop_on_failure": stop_on_failure,
                      "continuable": continuable},
        "translation_prompt_versions": system.prompt_versions,
        "semantic_evaluation": "not_requested",
    }
    judge_options = {}
    if "evaluation" in config:
        if not reconstruction:
            raise InputError("reconstruction_required_for_evaluation")
        from spo_legal.evaluation.configuration import resolve_judge

        judge = resolve_judge(config["evaluation"], root=root, env_file=environment)
        if concurrency > 1 and judge.record["provider"] not in CONCURRENT_PROVIDERS:
            raise InputError("concurrent_cases_require_supported_judge_provider")
        record["semantic_evaluation"] = judge.record
        judge_options["judge_configuration"] = judge
    return ResolvedExperiment(
        output_dir=output,
        record=record,
        runtime=runtime,
        batch_options={
            **judge_options,
            **settings,
            "concurrency": concurrency,
            "continuable": continuable,
            "manifest_file": manifest,
            "project_root": root,
            "env_file": environment,
        },
    )
