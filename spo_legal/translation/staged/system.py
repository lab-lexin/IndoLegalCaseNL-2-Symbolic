"""Interpret source in five inspectable calls and compile the sectioned SPO core."""

from __future__ import annotations

import json
from typing import Any

from spo_legal.errors import InputError
from spo_legal.representation.schema import SECTION_SCHEMA_VERSION, parse_json
from spo_legal.translation.contracts import TranslationResult, TranslationServices
from spo_legal.translation.shared.prepared import select_prepared_input
from spo_legal.translation.checks.policy import ValidationAudit, validation_scope
from spo_legal.translation.staged.contracts import (
    ASSEMBLY_STAGE,
    PROMPT_VERSIONS,
    STAGES,
    StagedTranslationError,
)
from spo_legal.translation.staged.stages import consume_stage_output
from spo_legal.translation.staged.prompts import compile_stage, stage_snapshot


class StagedTranslationSystem:
    """Five inspectable calls with deterministic SPO and logical-group compilation."""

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
        mode = services.validation_mode
        if mode not in {"strict", "observe"}:
            raise InputError("invalid_translation_validation_mode")
        selected = select_prepared_input(packet)
        services.save_input("translator", stage_snapshot(STAGES[0], selected))
        observed_errors = []
        skipped_checks = []

        def checked_stage(
            stage: str,
            data: dict[str, Any],
        ) -> tuple[Any, Any]:
            services.save_input(stage, stage_snapshot(stage, data))
            stage_audit = ValidationAudit()
            try:
                prompt = compile_stage(stage, data, style=prompt_style)
                raw = services.generate(stage, prompt)
                output = parse_json(raw)
                save(stage, "output.json", output)
                with validation_scope(mode) as stage_audit:
                    consumed = consume_stage_output(stage, output, data)
            except InputError as error:
                save(
                    stage,
                    "validation.json",
                    {
                        "valid": False,
                        "errors": [*stage_audit.errors, *getattr(error, "errors", [
                            {"path": getattr(error, "path", "$"), "code": str(error)}
                        ])],
                        "validation_mode": mode,
                        "can_continue": False,
                        "skipped_checks": stage_audit.skipped_checks,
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
            report = {**report, "errors": [*report["errors"], *stage_audit.errors],
                      "validation_mode": mode, "skipped_checks": stage_audit.skipped_checks}
            report["valid"] = report["valid"] and not stage_audit.errors
            report["can_continue"] = mode == "observe" or report["valid"]
            if mode == "observe":
                observed_errors.extend({"stage": stage, **error} for error in report["errors"])
                skipped_checks.extend({"stage": stage, **check}
                                      for check in stage_audit.skipped_checks)
            save(stage, "validation.json", report)
            return output, consumed

        data = selected
        for index, stage in enumerate(STAGES):
            try:
                _, (data, artifacts) = checked_stage(stage, data)
            except StagedTranslationError:
                for blocked in (*STAGES[index + 1:], ASSEMBLY_STAGE):
                    save(blocked, "validation.json", {
                        "valid": False, "blocked": True, "blocked_by": stage,
                        "validation_mode": mode, "can_continue": False,
                        "errors": [], "skipped_checks": [], "meaning_assessed": False,
                    })
                raise
            for filename, value in artifacts.items():
                save(stage, filename, value)

        core, mappings = data["assembled"], data["assembly_mappings"]
        save(ASSEMBLY_STAGE, "mappings.json", mappings)
        assembly_report = {**mappings["final_structure"], "validation_mode": mode,
                           "skipped_checks": skipped_checks}
        if observed_errors:
            assembly_report.update(valid=False, errors=observed_errors,
                                   structural_valid=mappings["final_structure"]["valid"],
                                   candidate_only=True, can_continue=False)
            save(ASSEMBLY_STAGE, "candidate.json", core)
        save(ASSEMBLY_STAGE, "validation.json", assembly_report)
        # Encoding checked the full candidate. The shared runner accepts or rejects it,
        # retaining its existing final-reference repair only when explicitly enabled.
        return TranslationResult(
            json.dumps(core, ensure_ascii=False, allow_nan=True),
            selected,
            SECTION_SCHEMA_VERSION,
            tuple(observed_errors),
            tuple(skipped_checks),
        )
