"""Input/output boundaries between a translation system and the shared run controller."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from spo_legal.errors import InputError
from spo_legal.prompts.common import CompiledPrompt


class TranslationStageError(InputError):
    """Identify a rejected internal handoff without coupling execution to its method."""

    def __init__(self, stage: str, code: str):
        super().__init__(code)
        self.stage = stage


@dataclass(frozen=True)
class TranslationServices:
    """Recorded generation and input storage supplied by the outer run controller."""

    save_input: Callable[[str, dict[str, Any]], None]
    generate: Callable[[str, CompiledPrompt], str]
    save_artifact: Callable[[str, str, Any], None] | None = None
    validation_mode: str = "strict"


@dataclass(frozen=True)
class TranslationResult:
    """An unchecked candidate plus the original selected source for shared correction."""

    raw_representation: str
    selected_input: dict[str, Any]
    schema_version: str | None
    validation_errors: tuple[dict[str, Any], ...] = ()
    skipped_checks: tuple[dict[str, Any], ...] = ()


class TranslationSystem(Protocol):
    name: str
    stages: tuple[str, ...]

    @property
    def prompt_versions(self) -> dict[str, str]: ...

    def translate(
        self,
        packet: Any,
        *,
        prompt_style: str,
        services: TranslationServices,
    ) -> TranslationResult: ...


def correction_limit(
    system: str, requested: int | None, enabled: bool | None
) -> int:
    """Resolve one effective repair budget; staged generation starts without repair."""
    if requested is not None and (
        type(requested) is not int or requested not in (0, 1, 2)
    ):
        raise InputError("invalid_reference_corrections")
    if enabled is not None and type(enabled) is not bool:
        raise InputError("invalid_correction_setting")
    if enabled is False:
        return 0
    if enabled is True and requested == 0:
        raise InputError("incompatible_correction_settings")
    if requested is not None:
        return requested
    return 2 if enabled is True or system == "direct" else 0


def validate_validation_mode(mode: str, system: str, repair_budget: int = 0) -> None:
    """Observation retains candidates/check failures without model repair."""
    if mode not in ("strict", "observe"):
        raise InputError("invalid_translation_validation_mode")
    if mode == "observe" and (system not in ("staged", "direct", "direct_compiled") or repair_budget):
        raise InputError("observation_requires_translation_without_correction")
