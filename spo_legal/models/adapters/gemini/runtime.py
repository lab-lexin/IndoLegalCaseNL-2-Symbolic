"""Runtime binding for Gemini transport and provider-specific settings."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from spo_legal.errors import InputError
from spo_legal.representation.schema import SECTION_SCHEMA_VERSION
from spo_legal.models.contracts import (
    MAX_ATTEMPTS,
    Completion,
    ModelRequest,
    PreparedRequest,
)
from spo_legal.models.adapters.gemini.client import (
    Gemini,
    build_request,
    encode_request,
)
from spo_legal.models.adapters.gemini.settings import Settings, load_settings


class GeminiRuntime:
    """Keep provider details and model selection outside the translation procedure."""

    provider = "gemini"

    def __init__(
        self,
        *,
        env_file: Path | None,
        translator_model: str | None,
        verbalizer_model: str | None,
        translator_enabled: bool,
        verbalizer_enabled: bool,
        request_timeout: float,
    ):
        self._env_file = env_file
        self._translator_model = translator_model
        self._verbalizer_model = verbalizer_model
        self._translator_enabled = translator_enabled
        self._verbalizer_enabled = verbalizer_enabled
        self._request_timeout = request_timeout
        self._settings: Settings | None = None
        self._client: Gemini | None = None

    @property
    def request_policy(self) -> dict[str, Any]:
        return {
            "request_timeout_seconds": self._request_timeout,
            "max_attempts": MAX_ATTEMPTS,
        }

    @property
    def requested_models(self) -> dict[str, str | None]:
        settings = self._settings
        return {
            "translator": settings.translator_model
            if settings is not None and self._translator_enabled
            else None,
            "verbalizer": settings.verbalizer_model
            if settings is not None and self._verbalizer_enabled
            else None,
        }

    def prepare(self, request: ModelRequest) -> PreparedRequest:
        body = build_request(
            request.instructions,
            request.user_payload,
            output_mode=request.output_mode,
            temperature=request.temperature,
            schema_version=request.schema_version or SECTION_SCHEMA_VERSION,
            response_schema=request.response_schema,
            max_output_tokens=request.max_output_tokens,
            generation_controls=request.generation_controls,
        )
        return PreparedRequest(body, encode_request(body), body["generationConfig"])

    def configure(self) -> None:
        if self._client is not None:
            return
        settings = load_settings(
            self._env_file,
            self._translator_model,
            self._verbalizer_model,
            verbalizer_enabled=self._verbalizer_enabled,
        )
        if (self._translator_enabled and settings.translator_model is None) or (
            self._verbalizer_enabled and settings.verbalizer_model is None
        ):
            raise InputError("missing_model")
        self._settings = settings
        self._client = Gemini(settings, timeout=self._request_timeout)

    def complete(
        self, request: PreparedRequest, *, stage: str, artifact_dir: Path | None = None
    ) -> Completion:
        self.configure()
        model = self.requested_models[
            "verbalizer" if stage == "verbalizer" else "translator"
        ]
        # configure() creates the client or raises before execution.
        if self._client is None:
            raise InputError("missing_model_runtime")
        return self._client.complete(request.body, model)
