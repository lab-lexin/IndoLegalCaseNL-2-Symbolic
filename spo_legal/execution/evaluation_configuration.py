"""Resolve independently configured judge models using shared provider controls."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from ..errors import InputError
from ..models.contracts import (
    ModelRuntime, validate_max_output_tokens, validate_temperature, validate_request_timeout,
)
from ..models.generation import read_generation_controls
from ..models.runtime import MODEL_PROVIDERS, create_judge_runtime
from ..models.adapters.gemini.settings import validate_controls as gemini_controls
from ..models.adapters.openrouter.settings import validate_controls as openrouter_controls
from ..evaluation.prompts import RECONSTRUCTION_JUDGE_PROMPT_VERSION
from ..evaluation.schema import JUDGMENT_SCHEMA
from ..prompts.common import load_template


@dataclass(frozen=True)
class JudgeConfiguration:
    runtime: ModelRuntime
    call_options: dict
    record: dict


def resolve_judge(value: dict, *, root: Path, env_file: Path | None) -> JudgeConfiguration:
    """Preflight a judge without prompting, reading keys, or contacting a model."""
    from .configuration import _object, _path, _choice, _fingerprint

    value = _object(value, required={"method", "model"}, optional=set())
    _choice(value["method"], ("reconstruction",))
    model = _object(value["model"], required={"provider"}, optional={
        "name", "connection_config", "generation_config", "temperature",
        "max_output_tokens", "request_timeout_seconds",
    })
    provider = _choice(model["provider"], MODEL_PROVIDERS)
    name = model.get("name")
    if name is not None and (not isinstance(name, str) or not name.strip()):
        raise InputError("invalid_model_name")
    if provider in {"gemini", "openrouter"} and name is None:
        raise InputError("judge_model_name_required")
    connection = _path(model["connection_config"], root) if "connection_config" in model else None
    generation = _path(model["generation_config"], root) if "generation_config" in model else None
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
    _, template_hash = load_template("spo_legal.evaluation", "reconstruction_judge.md")
    record = {
        "method": "reconstruction", "prompt_version": RECONSTRUCTION_JUDGE_PROMPT_VERSION,
        "template_sha256": template_hash, "provider": provider,
        "model": name or runtime.requested_models["judge"],
        "validation_version": "0.1",
        "response_schema_sha256": hashlib.sha256(
            json.dumps(JUDGMENT_SCHEMA, sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "connection": _fingerprint(connection) if connection else None,
        "generation_profile": _fingerprint(generation) if generation else None,
        "request_policy": policy, "temperature": temperature,
        "max_output_tokens": allowance, "generation_controls": controls,
    }
    record["protocol_sha256"] = hashlib.sha256(
        json.dumps(record, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return JudgeConfiguration(runtime, {
        "temperature": temperature, "max_output_tokens": allowance,
        "output_mode": "schema", "generation_controls": controls,
    }, record)
