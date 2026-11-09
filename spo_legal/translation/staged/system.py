"""Four interpretation calls, label completion and deterministic SPO compilation."""

from __future__ import annotations

import json
from typing import Any

from ...errors import InputError
from ...representation.schema import SECTION_SCHEMA_VERSION, parse_json
from ..contracts import TranslationResult, TranslationServices
from .contracts import ASSEMBLY_STAGE, PROMPT_VERSIONS, STAGES, StagedTranslationError
from .handoffs import advance
from .prompts import compile_stage, stage_snapshot
from .scopes import select_staged_input


class StagedTranslationSystem:
    """Inventory, resolve, divide, unpack and label; compile the accepted tree in code."""

    name = "staged"
    stages = STAGES
    default_max_output_tokens = 24_576

    @property
    def prompt_versions(self) -> dict[str, str]:
        return dict(PROMPT_VERSIONS)

    def translate(
        self,
        packet: Any,
        *,
        prompt_style: str,
        services: TranslationServices,
    ) -> TranslationResult:
        if services.save_artifact is None:
            raise InputError("staged_recording_service_required")
        save = services.save_artifact
        selected = select_staged_input(packet)
        services.save_input("translator", stage_snapshot(STAGES[0], selected))

        def checked_stage(
            stage: str,
            data: dict[str, Any],
        ) -> tuple[Any, Any]:
            services.save_input(stage, stage_snapshot(stage, data))
            try:
                prompt = compile_stage(stage, data, style=prompt_style)
                raw = services.generate(stage, prompt)
                output = parse_json(raw)
                save(stage, "output.json", output)
                consumed = advance(stage, output, data)
            except InputError as error:
                save(
                    stage,
                    "validation.json",
                    {
                        "valid": False,
                        "errors": getattr(error, "errors", [
                            {"path": getattr(error, "path", "$"), "code": str(error)}
                        ]),
                        "meaning_assessed": False,
                    },
                )
                raise StagedTranslationError(stage, str(error)) from None
            report = (
                consumed[0]["encoding_validation"]
                if stage == "translation_encoding"
                else None
            )
            if report is None:
                report = {
                    "valid": True,
                    "errors": [],
                    "meaning_assessed": False,
                    "issues": output.get("issues", []),
                }
                if stage == "translation_unpacking":
                    report["pending_object_count"] = len(consumed[0]["pending_objects"])
            save(stage, "validation.json", report)
            return output, consumed

        data = selected
        for stage in STAGES:
            _, (data, artifacts) = checked_stage(stage, data)
            for filename, value in artifacts.items():
                save(stage, filename, value)

        core, mappings = data["assembled"], data["assembly_mappings"]
        save(ASSEMBLY_STAGE, "mappings.json", mappings)
        save(ASSEMBLY_STAGE, "validation.json", mappings["final_structure"])
        # Encoding checked the full candidate. The shared runner accepts or rejects it,
        # retaining its existing final-reference repair only when explicitly enabled.
        return TranslationResult(
            json.dumps(core, ensure_ascii=False, allow_nan=True),
            selected,
            SECTION_SCHEMA_VERSION,
        )
