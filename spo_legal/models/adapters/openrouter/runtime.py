"""Map neutral model requests to OpenRouter reasoning, schema and provider routing."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from threading import Lock

from spo_legal.errors import InputError
from spo_legal.representation.schema import provider_schema
from spo_legal.models.contracts import (
    ModelRequest, PreparedRequest, validate_max_output_tokens,
    validate_request_timeout, validate_temperature,
)
from spo_legal.models.environment import explicit_environment
from spo_legal.models.adapters.openrouter.client import OpenRouterClient
from spo_legal.models.adapters.openrouter.settings import (
    load_connection,
    model_name,
    validate_controls,
)


class OpenRouterRuntime:
    provider = "openrouter"

    def __init__(
        self, connection_file: Path, *, env_file: Path | None,
        translator_model: str | None, verbalizer_model: str | None,
        translator_enabled: bool, verbalizer_enabled: bool, request_timeout: float,
    ):
        validate_request_timeout(request_timeout, maximum=86400)
        self.connection = load_connection(connection_file)
        self.env_file, self.timeout = env_file, request_timeout
        self.models = {
            "translator": model_name(translator_model) if translator_enabled else None,
            "verbalizer": model_name(verbalizer_model or translator_model)
            if verbalizer_enabled else None,
        }
        if (self.models["translator"] and self.models["verbalizer"]
                and self.models["translator"] != self.models["verbalizer"]):
            raise InputError("openrouter_stage_model_override_not_supported")
        self.client = None
        self._configuration_lock = Lock()

    @property
    def requested_models(self) -> dict:
        return dict(self.models)

    @property
    def request_policy(self) -> dict:
        return {
            "request_timeout_seconds": self.timeout,
            "idle_timeout_seconds": self.connection["idle_timeout_seconds"],
            "max_attempts": self.connection["retry"]["max_attempts"],
            "retry_policy": deepcopy(self.connection["retry"]),
            "stream_guard": dict(self.connection["stream_guard"]),
            "backend": "openrouter_chat_completions",
            "endpoint": self.connection["base_url"],
            "connection_sha256": self.connection["configuration_sha256"],
            "upstream_preferences": deepcopy(self.connection["provider"]),
            "accepted_model_aliases": deepcopy(self.connection["model_aliases"]),
            "capabilities": self.connection["capabilities"],
            "capabilities_source": "request_requirements_not_provider_guarantees",
            "send_temperature": self.connection["send_temperature"],
        }

    def prepare(self, request: ModelRequest) -> PreparedRequest:
        validate_temperature(request.temperature)
        validate_max_output_tokens(request.max_output_tokens)
        options = validate_controls(request.generation_controls)
        body = {
            "messages": [{"role": "system", "content": request.instructions},
                         {"role": "user", "content": request.user_payload}],
            "temperature": request.temperature,
            "max_tokens": request.max_output_tokens,
            "stream": True, "stream_options": {"include_usage": True},
            "provider": deepcopy(self.connection["provider"]),
            **{key: value for key, value in options.items() if key != "reasoning_effort"},
        }
        if not self.connection["send_temperature"]:
            # Some model routes reject sampling temperature. Omission is explicit
            # connection policy and remains visible in the exact recorded request.
            body.pop("temperature")
        # The neutral request has no stage; initial routing uses one configured model
        # for every enabled stage and refuses unequal stage model overrides above.
        body["model"] = self.models["translator"] or self.models["verbalizer"]
        if "reasoning_effort" in options:
            body["reasoning"] = {"effort": options["reasoning_effort"]}
        if request.output_mode == "schema":
            body["response_format"] = {
                "type": "json_schema", "json_schema": {
                    "name": "stage_output", "strict": True,
                    "schema": request.response_schema if request.response_schema is not None
                    else provider_schema(request.schema_version or "0.2"),
                },
            }
        elif request.output_mode == "json":
            body["response_format"] = {"type": "json_object"}
        elif request.output_mode != "text":
            raise InputError("invalid_output_mode")
        encoded = (json.dumps(body, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode("utf-8")
        generation = {key: value for key, value in body.items()
                      if key not in {"messages", "model", "response_format"}}
        generation["output_mode"] = request.output_mode
        return PreparedRequest(body, encoded, generation)

    def configure(self) -> None:
        with self._configuration_lock:
            if self.client is None:
                token = explicit_environment(self.env_file).get(self.connection["api_key_env"], "").strip()
                if not token or "\n" in token or "\r" in token:
                    raise InputError("missing_api_key")
                self.client = OpenRouterClient(self.connection, token, self.timeout)

    def complete(self, request: PreparedRequest, *, stage: str, artifact_dir: Path | None = None):
        expected = self.models["verbalizer" if stage == "verbalizer" else "translator"]
        if request.body["model"] != expected:
            raise InputError("openrouter_stage_model_mismatch")
        self.configure()
        return self.client.complete(request, artifact_dir)
