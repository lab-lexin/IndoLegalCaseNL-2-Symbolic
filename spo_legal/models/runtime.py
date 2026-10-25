"""Choose the installed model backend without coupling it to translation systems."""

from __future__ import annotations

from pathlib import Path

from ..errors import InputError
from .adapters.gemini import GeminiRuntime
from .contracts import DEFAULT_REQUEST_TIMEOUT, ModelRuntime

MODEL_PROVIDERS = ("gemini",)


def create_model_runtime(
    provider: str,
    *,
    env_file: Path | None = None,
    translator_model: str | None = None,
    verbalizer_model: str | None = None,
    translator_enabled: bool = True,
    verbalizer_enabled: bool = True,
    request_timeout: float = DEFAULT_REQUEST_TIMEOUT,
) -> ModelRuntime:
    """Construct the runtime lazily; no credentials are read and no call is made here."""
    if provider != "gemini":
        raise InputError("unknown_provider")
    return GeminiRuntime(
        env_file=env_file,
        translator_model=translator_model,
        verbalizer_model=verbalizer_model,
        translator_enabled=translator_enabled,
        verbalizer_enabled=verbalizer_enabled,
        request_timeout=request_timeout,
    )
