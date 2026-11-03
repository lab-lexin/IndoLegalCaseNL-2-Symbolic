"""Five focused model calls followed by deterministic collection into SR v0.2."""

from __future__ import annotations

import json
from typing import Any

from ...errors import InputError
from ...representation.schema import SECTION_SCHEMA_VERSION, parse_json
from ..contracts import TranslationResult, TranslationServices
from .contracts import ASSEMBLY_STAGE, PROMPT_VERSIONS, STAGES, StagedTranslationError
from .graph import assemble_graph
from .handoffs import advance
from .prompts import compile_stage
from .scopes import select_staged_input


class StagedTranslationSystem:
    """Inventory, resolve, divide, unpack and encode in separate recorded calls."""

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
        services.save_input("translator", selected)

        def checked_stage(
            stage: str,
            data: dict[str, Any],
        ) -> tuple[Any, Any]:
            services.save_input(stage, data)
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
                        "errors": [
                            {"path": getattr(error, "path", "$"), "code": str(error)}
                        ],
                        "meaning_assessed": False,
                    },
                )
                raise StagedTranslationError(stage, str(error)) from None
            save(
                stage,
                "validation.json",
                {
                    "valid": True,
                    "errors": [],
                    "meaning_assessed": False,
                    "issues": output.get("issues", []),
                },
            )
            return output, consumed

        data = selected
        for stage in STAGES:
            _, (data, artifacts) = checked_stage(stage, data)
            for filename, value in artifacts.items():
                save(stage, filename, value)

        try:
            core, mappings = assemble_graph(data["encoded"], data, data["encoding_inspection"])
        except InputError as error:
            save(
                ASSEMBLY_STAGE,
                "validation.json",
                {
                    "valid": False,
                    "errors": [{"path": getattr(error, "path", "$"), "code": str(error)}],
                    "meaning_assessed": False,
                },
            )
            raise StagedTranslationError(ASSEMBLY_STAGE, str(error)) from None
        save(ASSEMBLY_STAGE, "mappings.json", mappings)
        save(ASSEMBLY_STAGE, "validation.json", mappings["final_structure"])
        # Preserve invalid numeric candidates for the shared SR validator to report.
        return TranslationResult(
            json.dumps(core, ensure_ascii=False, allow_nan=True),
            selected,
            SECTION_SCHEMA_VERSION,
        )
