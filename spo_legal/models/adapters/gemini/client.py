"""Gemini REST requests, response parsing and provider usage conversion."""

from __future__ import annotations

import json
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from spo_legal.errors import InputError
from spo_legal.representation.schema import SECTION_SCHEMA_VERSION, provider_schema
from spo_legal.models.contracts import (
    DEFAULT_MAX_OUTPUT_TOKENS,
    DEFAULT_REQUEST_TIMEOUT,
    DEFAULT_TEMPERATURE,
    MAX_ATTEMPTS,
    Completion,
    CompletionFailure,
    validate_max_output_tokens,
    validate_request_timeout,
    validate_temperature,
)
from spo_legal.models.transport import classify_transport
from spo_legal.models.adapters.gemini.settings import (
    Settings,
    model_name,
    validate_controls,
)

GEMINI_TOKEN_COUNTERS = {
    "input_tokens": "promptTokenCount",
    "output_tokens": "candidatesTokenCount",
    "cached_input_tokens": "cachedContentTokenCount",
    "thinking_tokens": "thoughtsTokenCount",
    "total_tokens": "totalTokenCount",
}


def normalize_usage(usage: dict[str, Any]) -> dict[str, int | None]:
    """Convert Gemini counters; unavailable values remain unknown."""
    result = {}
    for name, provider_name in GEMINI_TOKEN_COUNTERS.items():
        value = usage.get(provider_name)
        result[name] = value if type(value) is int and value >= 0 else None
    return result


def generation_config(
    *,
    output_mode: str,
    temperature: float = DEFAULT_TEMPERATURE,
    schema_version: str = SECTION_SCHEMA_VERSION,
    response_schema: dict[str, Any] | None = None,
    max_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS,
    generation_controls: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Select schema/legacy JSON/text explicitly; never downgrade after failure."""
    validate_temperature(temperature)
    validate_max_output_tokens(max_output_tokens)
    config: dict[str, Any] = {
        "temperature": temperature,
        "maxOutputTokens": max_output_tokens,
    }
    controls = validate_controls(generation_controls or {})
    if "thinking_level" in controls:
        config["thinkingConfig"] = {"thinkingLevel": controls["thinking_level"]}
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
    schema_version: str = SECTION_SCHEMA_VERSION,
    response_schema: dict[str, Any] | None = None,
    max_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS,
    generation_controls: dict[str, Any] | None = None,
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
            max_output_tokens=max_output_tokens,
            generation_controls=generation_controls,
        ),
    }


def encode_request(body: dict[str, Any]) -> bytes:
    """Identical UTF-8 bytes are used for the saved request and HTTP request body."""
    return (
        json.dumps(body, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    ).encode("utf-8")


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
                        "normalized_usage": normalize_usage(usage),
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
