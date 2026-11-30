"""Read credential-free OpenRouter routing and validate generation options."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from spo_legal.errors import InputError
from spo_legal.models.generation import validate_generation_controls
from spo_legal.models.retry import retry_policy
from spo_legal.checks.generation.stream import stream_guard_policy

CONTROLS = {
    "reasoning_effort", "top_p", "top_k", "min_p", "seed",
    "presence_penalty", "frequency_penalty", "repetition_penalty",
}


def model_name(value: Any) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_./:-]+", value):
        raise InputError("invalid_model_name")
    return value


def validate_controls(value: Any) -> dict:
    controls = validate_generation_controls(value)
    if controls.keys() - CONTROLS:
        raise InputError("unsupported_generation_controls")
    return controls


def load_connection(path: Path, *, api: str = "chat") -> dict:
    """Require explicit routing; never read an API key or probe an endpoint here."""
    try:
        raw = path.read_bytes()
        value = json.loads(raw.decode("utf-8-sig"))
    except (OSError, UnicodeError, ValueError):
        raise InputError("unreadable_connection_config") from None
    required = {"format_version", "base_url", "api_key_env", "provider"}
    if (not isinstance(value, dict) or not required <= value.keys()
            or value.keys() - required - {
                "idle_timeout_seconds", "model_aliases", "retry", "send_temperature",
                "stream_guard",
            }):
        raise InputError("invalid_openrouter_connection")
    if type(value["format_version"]) is not int or value["format_version"] != 1:
        raise InputError("unsupported_connection_version")
    endpoints = {"chat": "https://openrouter.ai/api/v1", "decisions": "https://openrouter.ai/api/alpha"}
    if api not in endpoints or value["base_url"] != endpoints[api]:
        raise InputError("invalid_openrouter_endpoint")
    if type(value.setdefault("send_temperature", True)) is not bool:
        raise InputError("invalid_openrouter_temperature_policy")
    if not isinstance(value["api_key_env"], str) or not re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_]*", value["api_key_env"]
    ):
        raise InputError("invalid_endpoint_credential_reference")
    routing = value["provider"]
    if not isinstance(routing, dict) or set(routing) != {
        "only", "allow_fallbacks", "require_parameters"
    }:
        raise InputError("invalid_openrouter_routing")
    hosts = routing["only"]
    if (not isinstance(hosts, list) or not hosts
            or any(not isinstance(host, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_./-]*", host)
                   for host in hosts)
            or len(set(hosts)) != len(hosts)
            or type(routing["allow_fallbacks"]) is not bool
            or routing["require_parameters"] is not True):
        raise InputError("invalid_openrouter_routing")
    idle = value.setdefault("idle_timeout_seconds", 180)
    if type(idle) not in (int, float) or not 0 < idle <= 86400:
        raise InputError("invalid_endpoint_idle_timeout")
    aliases = value.setdefault("model_aliases", {})
    if not isinstance(aliases, dict):
        raise InputError("invalid_openrouter_model_aliases")
    for requested, accepted in aliases.items():
        model_name(requested)
        if not isinstance(accepted, list):
            raise InputError("invalid_openrouter_model_aliases")
        for identifier in accepted:
            model_name(identifier)
    value["retry"] = retry_policy(value.get("retry"), default_attempts=3)
    value["stream_guard"] = stream_guard_policy(value.get("stream_guard"))
    value["configuration_sha256"] = hashlib.sha256(raw).hexdigest()
    # Shared transport skips vLLM-only tokenization for hosted gateway requests.
    value["capabilities"] = {
        "tokenize": False, "output_modes": ["text", "json", "schema"],
        "generation_controls": sorted(CONTROLS),
    } if api == "chat" else {"question_types": ["choice", "noul", "score"], "stream": False}
    return value
