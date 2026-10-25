"""Input/output boundaries between a translation system and the shared run controller."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from ..prompts.common import CompiledPrompt


@dataclass(frozen=True)
class TranslationServices:
    """Recorded generation and input storage supplied by the outer run controller."""

    save_input: Callable[[str, dict[str, Any]], None]
    generate: Callable[[str, CompiledPrompt], str]


@dataclass(frozen=True)
class TranslationResult:
    """An unchecked candidate plus the original selected source for shared correction."""

    raw_representation: str
    selected_input: dict[str, Any]
    schema_version: str | None


class TranslationSystem(Protocol):
    name: str

    @property
    def prompt_versions(self) -> dict[str, str]: ...

    def translate(
        self,
        packet: Any,
        *,
        prompt_style: str,
        services: TranslationServices,
    ) -> TranslationResult: ...
