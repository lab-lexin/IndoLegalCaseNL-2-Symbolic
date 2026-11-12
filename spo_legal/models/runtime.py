"""Choose the installed model backend without coupling it to translation systems."""

from __future__ import annotations

from pathlib import Path

from spo_legal.errors import InputError
from spo_legal.models.adapters.chat_endpoint import ChatEndpointRuntime
from spo_legal.models.adapters.gemini import GeminiRuntime
from spo_legal.models.adapters.openrouter import OpenRouterRuntime
from spo_legal.models.contracts import DEFAULT_REQUEST_TIMEOUT, ModelRuntime

MODEL_PROVIDERS = ("gemini", "chat_endpoint", "openrouter")


class JudgeRuntime:
    """Bind an independent model to the judge role using installed transports.

    Legacy adapters dispatch their default completion through a translator slot.
    This compatibility boundary maps that slot explicitly; callers and recorded
    metadata see only the judge role, never the translation experiment's model.
    """

    def __init__(self, backend: ModelRuntime):
        self.backend = backend
        self.provider = backend.provider

    @property
    def request_policy(self) -> dict:
        return {**self.backend.request_policy, "model_role": "judge"}

    @property
    def requested_models(self) -> dict:
        return {"judge": self.backend.requested_models.get("translator")}

    def prepare(self, request):
        return self.backend.prepare(request)

    def configure(self) -> None:
        self.backend.configure()

    def complete(self, request, *, stage: str, artifact_dir: Path | None = None):
        if stage != "evaluation_reconstruction" and not stage.startswith("evaluation_reconstruction_"):
            raise InputError("unsupported_judge_stage")
        return self.backend.complete(request, stage="translator", artifact_dir=artifact_dir)


def create_judge_runtime(provider: str, *, model: str | None, **options) -> ModelRuntime:
    """Construct a separate judge binding without credentials or generation calls."""
    return JudgeRuntime(create_model_runtime(
        provider, translator_model=model, verbalizer_enabled=False, **options
    ))


def create_model_runtime(
    provider: str,
    *,
    env_file: Path | None = None,
    translator_model: str | None = None,
    verbalizer_model: str | None = None,
    translator_enabled: bool = True,
    verbalizer_enabled: bool = True,
    request_timeout: float = DEFAULT_REQUEST_TIMEOUT,
    connection_file: Path | None = None,
) -> ModelRuntime:
    """Construct the runtime lazily; no credentials are read and no call is made here."""
    if provider == "openrouter":
        if connection_file is None:
            raise InputError("connection_config_required")
        return OpenRouterRuntime(
            connection_file, env_file=env_file,
            translator_model=translator_model, verbalizer_model=verbalizer_model,
            translator_enabled=translator_enabled, verbalizer_enabled=verbalizer_enabled,
            request_timeout=request_timeout,
        )
    if provider == "chat_endpoint":
        if connection_file is None:
            raise InputError("connection_config_required")
        runtime = ChatEndpointRuntime(
            connection_file,
            env_file=env_file,
            request_timeout=request_timeout,
            translator_enabled=translator_enabled,
            verbalizer_enabled=verbalizer_enabled,
        )
        if any(
            name is not None and name != runtime.connection["model"]
            for name in (translator_model, verbalizer_model)
        ):
            raise InputError("endpoint_model_override_mismatch")
        return runtime
    if provider != "gemini":
        raise InputError("unknown_provider")
    if connection_file is not None:
        raise InputError("connection_config_requires_chat_endpoint")
    return GeminiRuntime(
        env_file=env_file,
        translator_model=translator_model,
        verbalizer_model=verbalizer_model,
        translator_enabled=translator_enabled,
        verbalizer_enabled=verbalizer_enabled,
        request_timeout=request_timeout,
    )
