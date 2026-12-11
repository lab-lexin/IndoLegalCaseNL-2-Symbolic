"""Credential-free model requests, completion results, and runtime responsibilities."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from spo_legal.diagnostics import failure_hint
from spo_legal.errors import InputError

DEFAULT_REQUEST_TIMEOUT = 90
DEFAULT_TEMPERATURE = 1.0
DEFAULT_MAX_OUTPUT_TOKENS = 8192
MAX_REQUEST_TIMEOUT = 120
MAX_ATTEMPTS = 2


def validate_request_timeout(
    value: float, *, maximum: float = MAX_REQUEST_TIMEOUT
) -> None:
    if (
        type(value) not in (float, int)
        or not math.isfinite(value)
        or not 0 < value <= maximum
    ):
        raise InputError("invalid_timeout")


def validate_temperature(value: float) -> None:
    if type(value) not in (float, int) or not 0 <= value <= 2:
        raise InputError("invalid_temperature")


def validate_max_output_tokens(value: int | str, *, allow_remaining_context: bool = False) -> None:
    """Check the shared setting; individual providers enforce model-specific limits."""
    if allow_remaining_context and value == "remaining_context":
        return
    if type(value) is not int or value <= 0:
        raise InputError("invalid_max_output_tokens")


@dataclass(frozen=True)
class ModelRequest:
    """Instructions and output requirements before provider-specific serialization."""

    instructions: str
    user_payload: str
    output_mode: str
    temperature: float = DEFAULT_TEMPERATURE
    schema_version: str | None = None
    response_schema: dict[str, Any] | None = None
    max_output_tokens: int | str = DEFAULT_MAX_OUTPUT_TOKENS
    generation_controls: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PreparedRequest:
    """Credential-free request bytes, before optional endpoint budget resolution.

    Remaining-context requests have no wire max_tokens yet. Transport retains the
    resolved integer and exact sent bytes separately after prompt tokenization.
    """

    body: dict[str, Any]
    encoded_body: bytes
    generation_config: dict[str, Any]


@dataclass(frozen=True)
class Completion:
    """Text and safe metadata, including adapter-normalized token counters.

    normalized_usage uses input_tokens, output_tokens, cached_input_tokens,
    thinking_tokens and total_tokens; unavailable counters remain null.
    Provider-native counters can be retained separately in metadata.
    """

    text: str
    metadata: dict[str, Any]
    reasoning: str | None = None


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


class ModelRuntime(Protocol):
    """Injected model execution; exposed metadata must never contain credentials."""

    provider: str

    @property
    def request_policy(self) -> dict[str, Any]: ...

    @property
    def requested_models(self) -> dict[str, str | None]: ...

    def prepare(self, request: ModelRequest) -> PreparedRequest:
        """Build a request without reading credentials or making a model call."""
        ...

    def configure(self) -> None:
        """Resolve model settings lazily when an actual model stage is entered."""
        ...

    def complete(
        self, request: PreparedRequest, *, stage: str, artifact_dir: Path | None = None
    ) -> Completion:
        """Optional stage directory permits durable transport/partial-output evidence."""
        ...
