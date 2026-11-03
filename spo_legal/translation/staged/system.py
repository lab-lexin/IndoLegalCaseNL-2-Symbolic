"""Two recorded semantic calls followed by deterministic collection into SR v0.2."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from ...errors import InputError
from ...representation.schema import SECTION_SCHEMA_VERSION, parse_json
from ..contracts import TranslationResult, TranslationServices
from .contracts import ASSEMBLY_STAGE, PROMPT_VERSIONS, STAGES, StagedTranslationError
from .decomposition import inspect_decomposition, tree_view
from .graph import assemble_graph
from .prompts import compile_stage
from .references import resolve_references
from .scopes import select_staged_input


class StagedTranslationSystem:
    """Resolve references, then consume the nested SPOs without another model call."""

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
            consume: Callable[[Any], Any],
        ) -> tuple[Any, Any]:
            services.save_input(stage, data)
            try:
                prompt = compile_stage(stage, data, style=prompt_style)
                raw = services.generate(stage, prompt)
                output = parse_json(raw)
                save(stage, "output.json", output)
                consumed = consume(output)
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

        _, (resolved, rewrite_audit) = checked_stage(
            STAGES[0], selected, lambda output: resolve_references(output, selected)
        )
        save(STAGES[0], "resolved.json", resolved)
        save(STAGES[0], "rewrite_audit.json", rewrite_audit)

        decomposition, inspection = checked_stage(
            STAGES[1],
            resolved,
            lambda output: inspect_decomposition(output, resolved),
        )
        save(STAGES[1], "source_links.json", inspection)
        save(STAGES[1], "tree.json", tree_view(decomposition))

        try:
            core, mappings = assemble_graph(decomposition, resolved, inspection)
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
