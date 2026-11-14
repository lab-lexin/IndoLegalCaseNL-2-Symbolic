"""Adapt neutral model requests to an explicitly configured chat-completions endpoint."""

from __future__ import annotations

import json
from pathlib import Path
from threading import Lock

from spo_legal.errors import InputError
from spo_legal.representation.schema import provider_schema
from spo_legal.models.chat_transport import ChatClient
from spo_legal.models.contracts import (
    Completion,
    ModelRequest,
    PreparedRequest,
    validate_max_output_tokens,
    validate_request_timeout,
    validate_temperature,
)
from spo_legal.models.environment import explicit_environment
from spo_legal.models.generation import validate_generation_controls
from spo_legal.models.adapters.chat_endpoint.settings import load_connection


class ChatEndpointRuntime:
    provider = "chat_endpoint"

    def __init__(
        self,
        connection_file: Path,
        *,
        env_file: Path | None = None,
        request_timeout: float = 90,
        translator_enabled: bool = True,
        verbalizer_enabled: bool = True,
    ):
        validate_request_timeout(request_timeout, maximum=86400)
        self.connection = load_connection(connection_file)
        self.env_file, self.timeout = env_file, request_timeout
        self.client = None
        self._configuration_lock = Lock()
        self.translator_enabled = translator_enabled
        self.verbalizer_enabled = verbalizer_enabled

    @property
    def request_policy(self) -> dict:
        return {
            "request_timeout_seconds": self.timeout,
            "idle_timeout_seconds": self.connection["idle_timeout_seconds"],
            "max_attempts": self.connection["retry"]["max_attempts"],
            "retry_policy": dict(self.connection["retry"]),
            "stream_guard": dict(self.connection["stream_guard"]),
            "backend": self.connection["backend"],
            "connection_sha256": self.connection["configuration_sha256"],
            "endpoint": self.connection["base_url"],
            "context_capacity": self.connection.get("context_capacity"),
            "model_identity": self.connection.get("model_identity", {}),
            "capabilities": self.connection["capabilities"],
            "capabilities_source": "declared_configuration_not_probed",
        }

    @property
    def requested_models(self) -> dict:
        return {
            "translator": self.connection["model"] if self.translator_enabled else None,
            "verbalizer": self.connection["model"] if self.verbalizer_enabled else None,
        }

    def prepare(self, request: ModelRequest) -> PreparedRequest:
        validate_temperature(request.temperature)
        validate_max_output_tokens(request.max_output_tokens, allow_remaining_context=True)
        options = validate_generation_controls(request.generation_controls)
        capabilities = self.connection["capabilities"]
        remaining_context = request.max_output_tokens == "remaining_context"
        if remaining_context and not capabilities["tokenize"]:
            raise InputError("remaining_context_budget_requires_endpoint_tokenization")
        if options.keys() - set(capabilities["generation_controls"]):
            raise InputError("unsupported_generation_controls")
        if request.output_mode not in capabilities["output_modes"]:
            raise InputError("unsupported_endpoint_output_mode")
        body = {
            "model": self.connection["model"],
            "messages": [
                {"role": "system", "content": request.instructions},
                {"role": "user", "content": request.user_payload},
            ],
            "temperature": request.temperature,
            "max_tokens": request.max_output_tokens,
            "stream": True,
            "stream_options": {"include_usage": True},
            **{name: value for name, value in options.items() if name != "thinking"},
        }
        if remaining_context:
            # The transport adds an integer after tokenizing these exact messages.
            del body["max_tokens"]
        if "thinking" in options:
            body["chat_template_kwargs"] = {"enable_thinking": options["thinking"]}
        if request.output_mode == "json":
            body["response_format"] = {"type": "json_object"}
        elif request.output_mode == "schema":
            schema = (
                request.response_schema
                if request.response_schema is not None
                else provider_schema(request.schema_version or "0.2")
            )
            body["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "stage_output", "schema": schema},
            }
        encoded = json.dumps(
            body, ensure_ascii=False, allow_nan=False, separators=(",", ":")
        ).encode("utf-8")
        generation = {
            key: value
            for key, value in body.items()
            if key not in {"messages", "model", "response_format"}
        }
        generation["output_mode"] = request.output_mode
        if remaining_context:
            generation["max_tokens"] = "remaining_context"
        return PreparedRequest(body, encoded, generation)

    def configure(self) -> None:
        """Initialize credentials once; the lock never covers HTTP generation."""
        with self._configuration_lock:
            if self.client is None:
                self.client = self._create_client()

    def _create_client(self) -> ChatClient:
        token = None
        if "api_key_file" in self.connection:
            try:
                path = Path(self.connection["api_key_file"])
                if path.stat().st_size > 8192:
                    raise InputError("invalid_endpoint_credential_file")
                token = path.read_text(encoding="utf-8").strip()
            except (OSError, UnicodeError):
                raise InputError("endpoint_credential_file_unavailable") from None
        elif "api_key_env" in self.connection:
            token = (
                explicit_environment(self.env_file)
                .get(self.connection["api_key_env"], "")
                .strip()
            )
        if token is not None and (not token or "\n" in token or "\r" in token):
            raise InputError("missing_api_key")
        return ChatClient(self.connection, token, self.timeout)

    def complete(
        self, request: PreparedRequest, *, stage: str, artifact_dir: Path | None = None
    ) -> Completion:
        self.configure()
        return self.client.complete(request, artifact_dir)
