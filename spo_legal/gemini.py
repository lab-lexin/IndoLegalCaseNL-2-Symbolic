"""Bounded Gemini REST adapter. Credentials never enter diagnostics or artifacts."""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .network import classify_transport, failure_hint
from .schema import LEGACY_SCHEMA_VERSION, InputError, provider_schema

DEFAULT_REQUEST_TIMEOUT = 90
DEFAULT_TEMPERATURE = 1.0
MAX_REQUEST_TIMEOUT = 120
MAX_ATTEMPTS = 2


def validate_request_timeout(value: float) -> None:
    if type(value) not in (float, int) or not 0 < value <= MAX_REQUEST_TIMEOUT:
        raise InputError("invalid_timeout")


def validate_temperature(value: float) -> None:
    if type(value) not in (float, int) or not 0 <= value <= 2:
        raise InputError("invalid_temperature")


def generation_config(
    *,
    output_mode: str,
    temperature: float = DEFAULT_TEMPERATURE,
    schema_version: str = LEGACY_SCHEMA_VERSION,
    response_schema: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Select schema/legacy JSON/text explicitly; never downgrade after failure."""
    validate_temperature(temperature)
    config: dict[str, Any] = {"temperature": temperature, "maxOutputTokens": 8192}
    if output_mode == "schema":
        config["responseFormat"] = {
            "text": {
                "mimeType": "APPLICATION_JSON",
                "schema": response_schema
                if response_schema is not None
                else provider_schema(schema_version),
            }
        }
    elif output_mode == "json":
        config["responseMimeType"] = "application/json"
    elif output_mode != "text":
        raise InputError("invalid_output_mode")
    return config


def build_request(
    instructions: str,
    user_payload: str,
    *,
    output_mode: str,
    temperature: float = DEFAULT_TEMPERATURE,
    schema_version: str = LEGACY_SCHEMA_VERSION,
    response_schema: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the credential-free body once, for both artifact storage and execution."""
    return {
        "systemInstruction": {"parts": [{"text": instructions}]},
        "contents": [{"role": "user", "parts": [{"text": user_payload}]}],
        "generationConfig": generation_config(
            output_mode=output_mode,
            temperature=temperature,
            schema_version=schema_version,
            response_schema=response_schema,
        ),
    }


def encode_request(body: dict[str, Any]) -> bytes:
    """Identical UTF-8 bytes are used for the saved request and HTTP request body."""
    return (
        json.dumps(body, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    ).encode("utf-8")


@dataclass(frozen=True)
class Settings:
    api_keys: tuple[str, ...] = field(repr=False)
    translator_model: str | None = None
    verbalizer_model: str | None = None


def model_name(value: str | None) -> str | None:
    if not value:
        return None
    normalized = value.strip().removeprefix("models/")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", normalized):
        raise InputError("invalid_model_name")
    return normalized


def load_settings(
    env_file: Path | None = None,
    translator_model: str | None = None,
    verbalizer_model: str | None = None,
    *,
    environ: dict[str, str] | None = None,
    verbalizer_enabled: bool = True,
) -> Settings:
    """Read explicit settings; skip unused verbalizer names for translation-only runs."""
    values: dict[str, str] = {}
    if env_file is not None:
        try:
            lines = env_file.read_text(encoding="utf-8-sig").splitlines()
        except (OSError, UnicodeError):
            raise InputError("env_file_unavailable") from None
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            line = line.removeprefix("export ")
            key, separator, value = line.partition("=")
            if not separator or not re.fullmatch(
                r"[A-Za-z_][A-Za-z0-9_]*", key.strip()
            ):
                raise InputError("unsupported_env_file_syntax")
            value = value.strip()
            if value.startswith(("'", '"')):
                if len(value) < 2 or value[-1] != value[0]:
                    raise InputError("unsupported_env_file_syntax")
                value = value[1:-1]
            else:
                value = re.split(r"\s+#", value, maxsplit=1)[0].rstrip()
            values[key.strip()] = value
    process = os.environ if environ is None else environ
    values.update(process)
    # A process-level singular key also overrides an env-file plural key.
    if "GEMINI_API_KEYS" in process:
        raw_keys = process.get("GEMINI_API_KEYS") or process.get("GEMINI_API_KEY", "")
    elif "GEMINI_API_KEY" in process:
        raw_keys = process["GEMINI_API_KEY"]
    else:
        raw_keys = values.get("GEMINI_API_KEYS") or values.get("GEMINI_API_KEY", "")
    keys = tuple(
        dict.fromkeys(item.strip() for item in raw_keys.split(",") if item.strip())
    )
    if not keys:
        raise InputError("missing_api_key")
    fallback = values.get("NL2LEGAL_MODEL")
    return Settings(
        keys,
        model_name(translator_model or values.get("SPO_TRANSLATOR_MODEL") or fallback),
        model_name(verbalizer_model or values.get("SPO_VERBALIZER_MODEL") or fallback)
        if verbalizer_enabled
        else None,
    )


class CompletionFailure(Exception):
    def __init__(
        self,
        category: str,
        attempts: list[dict[str, Any]],
        *,
        text: str | None = None,
        metadata: dict[str, Any] | None = None,
    ):
        self.category = category
        self.attempts = attempts
        self.text = text
        self.metadata = metadata or {}
        super().__init__(category)

    def diagnostic(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "hint": failure_hint(self.category),
            "attempts": self.attempts,
            "completion_metadata": self.metadata,
        }


@dataclass(frozen=True)
class Completion:
    text: str
    metadata: dict[str, Any]


class Gemini:
    """Execute a prebuilt body with bounded retries, safe failures, and no model fallback."""

    def __init__(
        self,
        settings: Settings,
        *,
        max_attempts: int = MAX_ATTEMPTS,
        timeout: float = DEFAULT_REQUEST_TIMEOUT,
    ):
        if type(max_attempts) is not int or not 1 <= max_attempts <= MAX_ATTEMPTS:
            raise InputError("invalid_attempt_limit")
        validate_request_timeout(timeout)
        if not settings.api_keys:
            raise InputError("missing_api_key")
        self.settings = settings
        self.max_attempts = max_attempts
        self.timeout = timeout

    def complete(self, request_body: dict[str, Any], model: str | None) -> Completion:
        """Send the same body on each transient retry; never include headers in output."""
        selected = model_name(model)
        if selected is None:
            raise InputError("missing_model")
        config = request_body["generationConfig"]
        output_mode = (
            "schema"
            if "responseFormat" in config
            else "json"
            if "responseMimeType" in config
            else "text"
        )
        request_metadata = {
            "provider": "gemini",
            "requested_model": selected,
            "response_mode": output_mode,
            "schema_constrained": output_mode == "schema",
            "generation_config": config,
            "request_timeout_seconds": self.timeout,
            "max_attempts": self.max_attempts,
        }
        data = encode_request(request_body)
        attempts: list[dict[str, Any]] = []
        for index in range(self.max_attempts):
            started = time.monotonic()
            request = Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{selected}:generateContent",
                data=data,
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": self.settings.api_keys[
                        index % len(self.settings.api_keys)
                    ],
                },
                method="POST",
            )
            status: int | None = None
            category = "transport_failure"
            retryable = True
            transport: dict[str, Any] = {}
            try:
                with urlopen(request, timeout=self.timeout) as response:
                    status = response.status
                    body = response.read()
            except HTTPError as exc:
                status = exc.code
                category = f"http_{status}"
                retryable = status in (408, 429) or status >= 500
                exc.close()
            except (URLError, OSError, ValueError) as error:
                transport = classify_transport(error)
                category, retryable = transport["category"], transport["retryable"]
            else:
                attempts.append(
                    {
                        "attempt": index + 1,
                        "model": selected,
                        "status": "received",
                        "http_status": status,
                        "elapsed_seconds": round(time.monotonic() - started, 3),
                    }
                )
                try:
                    payload = json.loads(body)
                    candidate = payload["candidates"][0]
                    parts = candidate["content"]["parts"]
                    output = "".join(
                        part["text"]
                        for part in parts
                        if isinstance(part, dict)
                        and part.get("thought") is not True
                        and isinstance(part.get("text"), str)
                    )
                    version = payload.get("modelVersion")
                    finish = candidate.get("finishReason")
                    raw_usage = payload.get("usageMetadata", {})
                    if not isinstance(raw_usage, dict):
                        raw_usage = {}
                    # Keep documented numeric usage counters, never arbitrary strings.
                    usage = {
                        key: value
                        for key, value in raw_usage.items()
                        if isinstance(key, str)
                        and key.endswith("TokenCount")
                        and type(value) is int
                        and value >= 0
                    }
                    metadata = {
                        **request_metadata,
                        "returned_model_version": version
                        if isinstance(version, str)
                        else None,
                        "finish_reason": finish if isinstance(finish, str) else None,
                        "usage": usage,
                        "attempts": attempts,
                    }
                except (ValueError, TypeError, KeyError, IndexError, AttributeError):
                    raise CompletionFailure(
                        "malformed_provider_response",
                        attempts,
                        metadata=request_metadata,
                    ) from None
                if not output.strip():
                    raise CompletionFailure(
                        "empty_model_output", attempts, text=output, metadata=metadata
                    )
                if finish not in (None, "STOP"):
                    raise CompletionFailure(
                        "incomplete_model_output",
                        attempts,
                        text=output,
                        metadata=metadata,
                    )
                return Completion(output, metadata)
            attempts.append(
                {
                    "attempt": index + 1,
                    "model": selected,
                    "status": category,
                    "http_status": status,
                    "elapsed_seconds": round(time.monotonic() - started, 3),
                    **({"transport": transport} if transport else {}),
                }
            )
            if not retryable or index + 1 >= self.max_attempts:
                raise CompletionFailure(
                    category, attempts, metadata=request_metadata
                ) from None
            time.sleep(0.25)
        raise CompletionFailure(
            "attempts_exhausted", attempts, metadata=request_metadata
        )
