"""The boundary between a translation workflow and the case runner that calls it."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from spo_legal.errors import InputError
from spo_legal.prompts.common import CompiledPrompt


class TranslationStageError(InputError):
    """Identify a rejected internal handoff without coupling execution to its method."""

    def __init__(self, stage: str, code: str, *, boundary: str | None = None):
        super().__init__(code)
        self.stage = stage
        self.boundary = boundary


@dataclass(frozen=True)
class TranslationServices:
    """Recorded generation and input storage supplied by the outer run controller."""

    save_input: Callable[[str, dict[str, Any]], None]
    generate: Callable[[str, CompiledPrompt], str]
    save_artifact: Callable[[str, str, Any], None] | None = None
    validation_mode: str = "observe"


@dataclass(frozen=True)
class TranslationResult:
    """The SR text before its final verdict, the selected source, and the steps' findings."""

    raw_representation: str
    selected_input: dict[str, Any]
    schema_version: str | None
    repairs: tuple[dict[str, Any], ...] = ()      # 🔧 what code changed, per step
    diagnostics: tuple[dict[str, Any], ...] = ()  # 📝 doubts noted, per step
    skipped_checks: tuple[dict[str, Any], ...] = ()


class TranslationWorkflow(Protocol):
    """What the case runner reads from every workflow in ``translation/workflows/``."""

    name: str                       # config value, e.g. "staged"
    default_max_output_tokens: int

    @property
    def stages(self) -> tuple[str, ...]: ...

    @property
    def prompt_versions(self) -> dict[str, str]: ...

    def stage_plan(self, packet: Any) -> tuple[str, ...] | None:
        """Per-packet stage IDs when they differ from ``stages`` (b1); otherwise None."""

    def translate(
        self,
        packet: Any,
        *,
        prompt_style: str,
        services: TranslationServices,
    ) -> TranslationResult: ...
