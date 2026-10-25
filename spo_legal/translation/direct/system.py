"""Direct translation with the existing input projection, instructions and examples."""

from __future__ import annotations

from typing import Any

from ...packets import translator_input
from ..contracts import TranslationResult, TranslationServices
from .prompts import TRANSLATOR_PROMPT_VERSION, compile_translator


class DirectTranslationSystem:
    """Ask for the complete SR once; shared code handles validation and correction."""

    name = "direct"

    @property
    def prompt_versions(self) -> dict[str, str]:
        return {"translator": TRANSLATOR_PROMPT_VERSION}

    def translate(
        self,
        packet: Any,
        *,
        prompt_style: str,
        services: TranslationServices,
    ) -> TranslationResult:
        selected = translator_input(packet)
        services.save_input("translator", selected)
        prompt = compile_translator(selected, style=prompt_style)
        raw = services.generate("translator", prompt)
        return TranslationResult(raw, selected, prompt.schema_version)
