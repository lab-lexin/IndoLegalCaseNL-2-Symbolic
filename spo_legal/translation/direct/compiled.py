"""Single-call labeled decomposition followed by deterministic SPO construction."""

from __future__ import annotations

import json

from spo_legal.errors import InputError
from spo_legal.representation.schema import SECTION_SCHEMA_VERSION, parse_json
from spo_legal.translation.contracts import (
    TranslationResult,
    TranslationServices,
    TranslationStageError,
)
from spo_legal.translation.shared.prepared import model_input, select_prepared_input
from spo_legal.translation.checks.policy import ValidationAudit, validation_scope
from spo_legal.translation.direct.prompts import compile_single_call
from spo_legal.translation.direct.compile_response import compile_output

STAGE = "translation_tree"
PROMPT_VERSION = "0.2"


class DirectCompiledTranslationSystem:
    """One logical model call; labels are included in the tree response."""

    name = "direct_compiled"
    stages = (STAGE,)
    default_max_output_tokens = 65_536

    @property
    def prompt_versions(self) -> dict[str, str]:
        return {STAGE: PROMPT_VERSION}

    def translate(self, packet, *, prompt_style: str, services: TranslationServices) -> TranslationResult:
        if services.save_artifact is None:
            raise InputError("translation_recording_service_required")
        if services.validation_mode not in {"strict", "observe"}:
            raise InputError("invalid_translation_validation_mode")
        selected = select_prepared_input(packet)
        save = services.save_artifact
        services.save_input(STAGE, model_input(selected))
        audit = ValidationAudit()
        try:
            prompt = compile_single_call(selected, target="trees", style=prompt_style,
                                         version=PROMPT_VERSION)
            output = parse_json(services.generate(STAGE, prompt))
            save(STAGE, "output.json", output)
            with validation_scope(services.validation_mode) as audit:
                core, artifacts = compile_output(output, selected)
        except InputError as error:
            save(STAGE, "validation.json", {
                "valid": False, "errors": [*audit.errors, *getattr(error, "errors", [
                    {"path": "$", "code": str(error)},
                ])], "validation_mode": services.validation_mode,
                "can_continue": False, "meaning_assessed": False,
                "skipped_checks": audit.skipped_checks,
            })
            raise TranslationStageError(STAGE, str(error)) from None
        report = {**artifacts["mappings.json"]["final_structure"],
                  "validation_mode": services.validation_mode, "meaning_assessed": False}
        report["errors"] = [*report["errors"], *audit.errors]
        report["valid"] = report["valid"] and not audit.errors
        report["skipped_checks"] = audit.skipped_checks
        report["can_continue"] = services.validation_mode == "observe" or report["valid"]
        if not report["valid"]:
            artifacts["candidate.json"] = core
        save(STAGE, "validation.json", report)
        for name, value in artifacts.items():
            save(STAGE, name, value)
        retained = tuple({"stage": STAGE, **error} for error in report["errors"])
        return TranslationResult(json.dumps(core, ensure_ascii=False, allow_nan=True),
                                 selected, SECTION_SCHEMA_VERSION, retained,
                                 tuple({"stage": STAGE, **check} for check in audit.skipped_checks))
