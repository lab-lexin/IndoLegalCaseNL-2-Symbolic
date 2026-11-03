"""Resolve a translation experiment using the existing model adapters and profiles."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..errors import InputError
from ..models.contracts import (
    DEFAULT_MAX_OUTPUT_TOKENS,
    DEFAULT_REQUEST_TIMEOUT,
    DEFAULT_TEMPERATURE,
    ModelRuntime,
    validate_max_output_tokens,
    validate_request_timeout,
    validate_temperature,
)
from ..models.generation import read_generation_controls
from ..models.adapters.gemini.settings import validate_controls as validate_gemini_controls
from ..models.adapters.openrouter.settings import validate_controls as validate_openrouter_controls
from ..models.runtime import MODEL_PROVIDERS, create_model_runtime
from ..prompts.common import PROMPT_STYLES
from ..translation.contracts import correction_limit
from ..translation.registry import TRANSLATION_SYSTEMS, get_translation_system
from .scheduling import validate_concurrency

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class ResolvedExperiment:
    """Credential-free recording data plus arguments for the shared batch runner."""

    output_dir: Path
    record: dict[str, Any]
    batch_options: dict[str, Any] = field(repr=False)
    runtime: ModelRuntime = field(repr=False)


def _object(value: Any, *, required: set[str], optional: set[str]) -> dict:
    if (
        not isinstance(value, dict)
        or not required <= value.keys()
        or value.keys() - required - optional
    ):
        raise InputError("invalid_experiment_config_fields")
    return value


def _choice(value: Any, choices: Any) -> str:
    if not isinstance(value, str) or value not in choices:
        raise InputError("invalid_experiment_config_value")
    return value


def _boolean(value: Any) -> bool:
    if type(value) is not bool:
        raise InputError("invalid_experiment_config_value")
    return value


def _path(value: Any, root: Path) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise InputError("invalid_experiment_config_path")
    return (root / value).resolve()


def _unique_fields(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError("duplicate_experiment_config_field")
        result[key] = value
    return result


def _fingerprint(path: Path) -> dict[str, str]:
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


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
        value = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique_fields)
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise InputError("unreadable_experiment_config") from None
    config = _object(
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
    purpose = _choice(
        config.get("purpose", "development"), ("development", "silver_generation", "evaluation")
    )
    manifest = _path(config["manifest"], root)
    if not manifest.is_file():
        raise InputError("experiment_manifest_unavailable")
    reconstruction = _boolean(config.get("reconstruction", False))
    translation = _object(
        config["translation"],
        required={"system"},
        optional={"prompt_style", "output_mode", "correction", "reference_corrections"},
    )
    system_name = _choice(translation["system"], TRANSLATION_SYSTEMS)
    system = get_translation_system(system_name)
    prompt_style = _choice(translation.get("prompt_style", "few-shot"), PROMPT_STYLES)
    output_mode = _choice(translation.get("output_mode", "schema"), ("schema", "json"))
    correction = _boolean(translation.get("correction", False))
    requested_repairs = translation.get("reference_corrections")
    repairs = correction_limit(system_name, requested_repairs, correction)
    if not correction and requested_repairs not in (None, 0):
        raise InputError("incompatible_correction_settings")
    execution = _object(
        config.get("execution", {}),
        required=set(),
        optional={"concurrency", "stop_on_failure"},
    )
    concurrency = execution.get("concurrency", 1)
    validate_concurrency(concurrency)
    stop_on_failure = _boolean(
        execution.get("stop_on_failure", system_name == "staged")
    )
    model = _object(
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
    provider = _choice(model["provider"], MODEL_PROVIDERS)
    if concurrency > 1 and provider != "chat_endpoint":
        raise InputError("concurrent_cases_require_chat_endpoint")
    name = model.get("name")
    if name is not None and (not isinstance(name, str) or not name.strip()):
        raise InputError("invalid_model_name")
    if provider in {"gemini", "openrouter"} and name is None:
        raise InputError("experiment_model_name_required")
    connection = (
        _path(model["connection_config"], root)
        if "connection_config" in model
        else None
    )
    generation = (
        _path(model["generation_config"], root)
        if "generation_config" in model
        else None
    )
    controls = read_generation_controls(generation)
    stage_profiles = model.get("stage_generation_configs", {})
    allowed_stages = {"translator", "verbalizer", *system.stages}
    if (not isinstance(stage_profiles, dict)
            or stage_profiles.keys() - allowed_stages):
        raise InputError("invalid_stage_generation_configs")
    stage_paths = {stage: _path(filename, root) for stage, filename in stage_profiles.items()}
    stage_controls = {stage: read_generation_controls(filename)
                      for stage, filename in stage_paths.items()}
    temperature = model.get("temperature", DEFAULT_TEMPERATURE)
    validate_temperature(temperature)
    allowance = model.get(
        "max_output_tokens",
        getattr(system, "default_max_output_tokens", DEFAULT_MAX_OUTPUT_TOKENS),
    )
    validate_max_output_tokens(allowance)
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
    output = _path(config.get("output_root", "runs"), root) / purpose / identifier
    settings = {
        "provider": provider,
        "translation_system": system_name,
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
        "manifest": _fingerprint(manifest),
        "model": {
            "provider": provider,
            "name": name,
            "connection_config": (
                {"path": str(connection), "sha256": policy["connection_sha256"]}
                if connection
                else None
            ),
            "generation_config": _fingerprint(generation) if generation else None,
            "stage_generation_configs": {stage: _fingerprint(path)
                                         for stage, path in stage_paths.items()},
            "request_policy": policy,
        },
        "settings": settings,
        "execution": {"concurrency": concurrency, "stop_on_failure": stop_on_failure},
        "translation_prompt_versions": system.prompt_versions,
        "semantic_evaluation": "not_requested",
    }
    judge_options = {}
    if "evaluation" in config:
        if not reconstruction:
            raise InputError("reconstruction_required_for_evaluation")
        from .evaluation_configuration import resolve_judge

        judge = resolve_judge(config["evaluation"], root=root, env_file=environment)
        if concurrency > 1 and judge.runtime.provider != "chat_endpoint":
            raise InputError("concurrent_cases_require_chat_endpoint_judge")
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
            "manifest_file": manifest,
            "project_root": root,
            "env_file": environment,
        },
    )
