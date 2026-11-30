"""Load an explicit connection without reading credentials or contacting a server."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from spo_legal.errors import InputError
from spo_legal.models.generation import GENERATION_CONTROLS
from spo_legal.models.retry import retry_policy
from spo_legal.checks.generation.stream import stream_guard_policy


def load_connection(path: Path) -> dict:
    try:
        payload = path.read_bytes()
        value = json.loads(payload.decode("utf-8-sig"))
    except (OSError, UnicodeError, ValueError):
        raise InputError("unreadable_connection_config") from None
    required = {"format_version", "base_url", "model", "backend", "capabilities"}
    optional = {
        "api_key_env",
        "api_key_file",
        "anonymous",
        "idle_timeout_seconds",
        "context_capacity",
        "model_identity",
        "allow_insecure_http",
        "retry",
        "stream_guard",
        "strict_schema",
        "reasoning_format",
        "model_aliases",
    }
    if (
        not isinstance(value, dict)
        or not required <= value.keys()
        or value.keys() - required - optional
    ):
        raise InputError("invalid_connection_config")
    if type(value["format_version"]) is not int or value["format_version"] != 1:
        raise InputError("unsupported_connection_version")
    if not isinstance(value["base_url"], str):
        raise InputError("invalid_endpoint_url")
    try:
        parsed = urlsplit(value["base_url"])
        port = parsed.port
    except ValueError:
        raise InputError("invalid_endpoint_url") from None
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or not parsed.path.rstrip("/").endswith("/v1")
        or ".." in parsed.path.split("/")
        or (port is not None and not 1 <= port <= 65535)
    ):
        raise InputError("invalid_endpoint_url")
    if (
        parsed.scheme == "http"
        and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
        and value.get("allow_insecure_http") is not True
    ):
        raise InputError("endpoint_requires_https_or_explicit_insecure_http")
    if value["backend"] not in {"vllm", "chat_completions"}:
        raise InputError("unsupported_chat_endpoint_backend")
    if not isinstance(value["model"], str) or not re.fullmatch(
        r"[A-Za-z0-9_./:-]+", value["model"]
    ):
        raise InputError("invalid_model_name")
    authentication = sum(
        name in value for name in ("api_key_env", "api_key_file", "anonymous")
    )
    if authentication != 1 or ("anonymous" in value and value["anonymous"] is not True):
        raise InputError("explicit_endpoint_authentication_required")
    if "api_key_env" in value and (
        not isinstance(value["api_key_env"], str)
        or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value["api_key_env"])
    ):
        raise InputError("invalid_endpoint_credential_reference")
    if "api_key_file" in value:
        if not isinstance(value["api_key_file"], str) or not value["api_key_file"]:
            raise InputError("invalid_endpoint_credential_reference")
        value["api_key_file"] = str(
            (path.resolve().parent / value["api_key_file"]).resolve()
        )
    capabilities = value["capabilities"]
    if not isinstance(capabilities, dict) or set(capabilities) != {
        "output_modes",
        "generation_controls",
        "tokenize",
    }:
        raise InputError("invalid_endpoint_capabilities")
    for key, allowed in (
        ("output_modes", {"text", "json", "schema"}),
        ("generation_controls", GENERATION_CONTROLS),
    ):
        items = capabilities[key]
        if (
            not isinstance(items, list)
            or any(not isinstance(item, str) for item in items)
            or len(set(items)) != len(items)
            or set(items) - allowed
        ):
            raise InputError("invalid_endpoint_capabilities")
    if type(capabilities["tokenize"]) is not bool:
        raise InputError("invalid_endpoint_capabilities")
    extensions = {"thinking", "top_k", "min_p", "repetition_penalty"}
    if value["backend"] != "vllm" and (
        capabilities["tokenize"]
        or set(capabilities["generation_controls"]) & extensions
    ):
        raise InputError("backend_specific_endpoint_capability")
    if "context_capacity" in value and (
        type(value["context_capacity"]) is not int or value["context_capacity"] <= 0
    ):
        raise InputError("invalid_endpoint_context_capacity")
    if capabilities["tokenize"] and "context_capacity" not in value:
        raise InputError("tokenization_requires_context_capacity")
    idle = value.setdefault("idle_timeout_seconds", 180)
    if type(idle) not in (int, float) or not 0 < idle <= 86400:
        raise InputError("invalid_endpoint_idle_timeout")
    identity = value.get("model_identity", {})
    identity_fields = {
        "repository",
        "revision",
        "checkpoint_path",
        "base_model",
        "adapter_path",
        "adapter_revision",
        "tokenizer_revision",
        "dtype",
        "vllm_version",
        "reasoning_parser",
        "profile_sha256",
        "server_id",
        "server_run",
        "local_export_path",
        "local_export_manifest_sha256",
        "local_export_kind",
        "source_checkpoint",
    }
    if (
        not isinstance(identity, dict)
        or identity.keys() - identity_fields
        or any(not isinstance(item, str) for item in identity.values())
    ):
        raise InputError("invalid_endpoint_model_identity")
    export_fields = {
        "local_export_path",
        "local_export_manifest_sha256",
        "local_export_kind",
        "source_checkpoint",
    }
    if export_fields & identity.keys():
        if (
            not export_fields <= identity.keys()
            or any(not identity[key].strip() for key in export_fields)
            or identity["local_export_kind"] != "merged_bf16"
            or re.fullmatch(r"[0-9a-f]{64}", identity["local_export_manifest_sha256"])
            is None
        ):
            raise InputError("invalid_endpoint_local_export_identity")
    # Hosted gateways (e.g. OpenDesign) enforce nested schema rules such as
    # additionalProperties only with json_schema.strict; vLLM always enforces them.
    if type(value.setdefault("strict_schema", False)) is not bool:
        raise InputError("invalid_endpoint_strict_schema")
    # "openrouter" sends reasoning effort as {"reasoning": {"effort": ...}}, the
    # OpenRouter request shape; "openai" (default) sends top-level reasoning_effort.
    # "deepseek" sends effort "none" as {"thinking": {"type": "disabled"}}, the only
    # switch TokenRouter's DeepSeek honours (it ignores both shapes above).
    if value.setdefault("reasoning_format", "openai") not in ("openai", "openrouter", "deepseek"):
        raise InputError("invalid_endpoint_reasoning_format")
    # Returned model names accepted for a requested one (gateways report the
    # upstream snapshot name, e.g. TokenRouter's "deepseek-ai/DeepSeek-V4.1-Flash-1017").
    aliases = value.setdefault("model_aliases", {})
    if not isinstance(aliases, dict) or any(
        not isinstance(accepted, list) or not accepted
        or any(not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_./:-]+", name)
               for name in accepted)
        for accepted in aliases.values()
    ) or set(aliases) - {value["model"]}:
        raise InputError("invalid_endpoint_model_aliases")
    value["retry"] = retry_policy(value.get("retry"), default_attempts=1)
    value["stream_guard"] = stream_guard_policy(value.get("stream_guard"))
    value["base_url"] = value["base_url"].rstrip("/")
    value["configuration_sha256"] = hashlib.sha256(payload).hexdigest()
    return value
