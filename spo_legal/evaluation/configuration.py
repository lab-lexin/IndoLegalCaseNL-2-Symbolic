"""Resolve independently configured judge models using shared provider controls."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from spo_legal.errors import InputError
from spo_legal.models.contracts import (
    ModelRuntime, validate_max_output_tokens, validate_temperature, validate_request_timeout,
)
from spo_legal.models.generation import read_generation_controls
from spo_legal.models.runtime import MODEL_PROVIDERS, create_judge_runtime
from spo_legal.models.adapters.gemini.settings import (
    validate_controls as gemini_controls,
)
from spo_legal.models.adapters.openrouter.settings import (
    validate_controls as openrouter_controls,
)
from spo_legal.evaluation.prompts import RECONSTRUCTION_JUDGE_PROMPT_VERSION, judge_instructions
from spo_legal.evaluation.contracts import JUDGE_STYLES, VALIDATION_VERSION, response_schema


@dataclass(frozen=True)
class JudgeConfiguration:
    runtime: ModelRuntime
    call_options: dict
    record: dict


def resolve_judge(value: dict, *, root: Path, env_file: Path | None) -> JudgeConfiguration:
    """Preflight a judge without prompting, reading keys, or contacting a model."""
    from spo_legal.config_values import require_fields, project_path, choose, fingerprint

    value = require_fields(value, required={"method", "model"}, optional={"style"})
    choose(value["method"], ("reconstruction",))
    style = choose(value.get("style", "binary"), JUDGE_STYLES)
    model = require_fields(value["model"], required={"provider"}, optional={
        "name", "connection_config", "generation_config", "temperature",
        "max_output_tokens", "request_timeout_seconds",
    })
    provider = choose(model["provider"], MODEL_PROVIDERS)
    name = model.get("name")
    if name is not None and (not isinstance(name, str) or not name.strip()):
        raise InputError("invalid_model_name")
    if provider in {"gemini", "openrouter"} and name is None:
        raise InputError("judge_model_name_required")
    connection = project_path(model["connection_config"], root) if "connection_config" in model else None
    generation = project_path(model["generation_config"], root) if "generation_config" in model else None
    controls = read_generation_controls(generation)
    temperature = model.get("temperature", 0.0)
    allowance = model.get("max_output_tokens", 8192)
    validate_temperature(temperature)
    validate_max_output_tokens(allowance)
    timeout = model.get("request_timeout_seconds", 90)
    validate_request_timeout(timeout, maximum=120 if provider == "gemini" else 86400)
    runtime = create_judge_runtime(
        provider, model=name, connection_file=connection, env_file=env_file,
        request_timeout=timeout,
    )
    policy = runtime.request_policy
    if provider == "gemini":
        gemini_controls(controls)
    elif provider == "openrouter":
        openrouter_controls(controls)
    else:
        caps = policy["capabilities"]
        if "schema" not in caps["output_modes"] or controls.keys() - set(caps["generation_controls"]):
            raise InputError("unsupported_judge_controls")
    _, template_hash = judge_instructions(style)
    record = {
        "method": "reconstruction", "prompt_version": RECONSTRUCTION_JUDGE_PROMPT_VERSION,
        "assessment_scope": "element_only", "assessment_mode": "defect_detection",
        "style": style, "input_contract": "element_passages_sentences_v1",
        "template_sha256": template_hash, "provider": provider,
        "model": name or runtime.requested_models["judge"],
        "validation_version": VALIDATION_VERSION,
        "response_schema_sha256": hashlib.sha256(
            json.dumps(response_schema(style), sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "connection": fingerprint(connection) if connection else None,
        "generation_profile": fingerprint(generation) if generation else None,
        "request_policy": policy,
        "temperature": temperature if policy.get("send_temperature", True) else None,
        "max_output_tokens": allowance, "generation_controls": controls,
    }
    record["protocol_sha256"] = hashlib.sha256(
        json.dumps(record, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return JudgeConfiguration(runtime, {
        "temperature": temperature, "max_output_tokens": allowance,
        "output_mode": "schema", "generation_controls": controls,
    }, record)
