"""Choose the installed model backend without coupling it to translation systems."""

from __future__ import annotations

from pathlib import Path

from ..errors import InputError
from .adapters.chat_endpoint import ChatEndpointRuntime
from .adapters.gemini import GeminiRuntime
from .adapters.openrouter import OpenRouterRuntime
from .contracts import DEFAULT_REQUEST_TIMEOUT, ModelRuntime

MODEL_PROVIDERS = ("gemini", "chat_endpoint", "openrouter")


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
