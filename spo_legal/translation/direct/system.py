"""Single-call referent resolution, connected decomposition and SPO construction."""

from __future__ import annotations

from typing import Any

from spo_legal.errors import InputError
from spo_legal.representation.schema import parse_json
from spo_legal.translation.contracts import TranslationResult, TranslationServices
from spo_legal.translation.shared.prepared import (
    model_input,
    section_errors,
    select_prepared_input,
)
from spo_legal.translation.direct.prompts import (
    TRANSLATOR_PROMPT_VERSION,
    compile_translator,
)


class DirectTranslationSystem:
    """Ask for the complete SR once; shared code handles validation and correction."""

    name = "direct"
    stages = ("translator",)
    default_max_output_tokens = 65_536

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
        selected = select_prepared_input(packet)
        services.save_input("translator", model_input(selected))
        prompt = compile_translator(selected, style=prompt_style)
        raw = services.generate("translator", prompt)
        try:
            output = parse_json(raw)
        except InputError:
            return TranslationResult(raw, selected, prompt.schema_version)
        errors = section_errors(output, selected)
        if services.save_artifact is not None:
            services.save_artifact("translator", "output.json", output)
            services.save_artifact("translator", "inspection.json", {
                "valid": not errors, "errors": errors, "meaning_assessed": False,
                "check": "prepared_section_ids_order_and_headings",
            })
        return TranslationResult(raw, selected, prompt.schema_version, tuple(errors))
