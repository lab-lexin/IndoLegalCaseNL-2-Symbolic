"""Run one scheduled call, record its handoff, and finish a workflow's result.

Every model call goes through ``StepRunner.run``:

1. save the call's ``input.json`` and build its request;
2. generate, parse the JSON and save ``output.json``;
3. check and consume the response inside a validation scope (``checks/policy.py``);
4. save ``validation.json`` and the step's other artifacts.

A 🛑 structural check raises ``TranslationStageError``; the workflow then marks
the remaining steps as blocked. 🔧 repairs and 📝 diagnostics are saved in each
step's ``validation.json`` and carried, tagged with their step, to the result.
They never make the SR a candidate: only the final-SR verdict does.
"""

from __future__ import annotations

import json

from spo_legal.checks.fields import issues
from spo_legal.checks.policy import Findings, validation_scope
from spo_legal.checks.reports import (
    assembly_report,
    blocked_by_report,
    consumed_handoff_report,
    failed_step_report,
    skipped_report,
    step_report,
)
from spo_legal.errors import InputError
from spo_legal.representation.schema import SECTION_SCHEMA_VERSION, parse_json
from spo_legal.translation.interface import TranslationResult, TranslationStageError
from spo_legal.translation.stages import ASSEMBLY
from spo_legal.translation.step import Call


class StepRunner:
    """Share recording, observation policy and final results across workflows."""

    def __init__(self, services, prompt_style: str, prompt_folder: str):
        if services.save_artifact is None:
            raise InputError("translation_recording_service_required")
        if services.validation_mode not in {"strict", "observe"}:
            raise InputError("invalid_translation_validation_mode")
        self.services = services
        self.style = prompt_style
        self.folder = prompt_folder
        self.mode = services.validation_mode
        self.findings = Findings()  # every step's findings, tagged with the step

    def run(self, call: Call, data: dict) -> dict:
        """Record the projected input, decode the response, then check the handoff."""
        stage, step = call.stage, call.step
        save = self.services.save_artifact
        if call.skip_reason is not None:
            reason = call.skip_reason(data)
            if reason is not None:
                save(stage, "validation.json", skipped_report(reason, self.mode))
                return data
        # The packet and earlier handoffs have already checked the supplied data.
        view = {**data, **call.inputs(data)} if call.inputs is not None else data
        self.services.save_input(stage, step.snapshot(view))
        findings = Findings()
        try:
            compiled = step.prompt(view, folder=self.folder, style=self.style)
            output = parse_json(self.services.generate(stage, compiled))
            save(stage, "output.json", output)
            with validation_scope(self.mode) as findings:
                if step.check_issues_first and isinstance(output, dict):
                    issues(output)
                data, artifacts = (call.consume or step.consume)(output, data)
        except InputError as error:
            report = failed_step_report(
                error, findings, self.mode, path=getattr(error, "path", "$"),
            )
            save(stage, "validation.json", report)
            boundary = report["errors"][-1].get("boundary") if report["errors"] else None
            raise TranslationStageError(stage, str(error), boundary=boundary) from None
        # The compiled graph's verdict is given once, at acceptance (checks/final_sr/verdict.py).
        report = consumed_handoff_report(output)
        if step.report_counts is not None:
            report.update(step.report_counts(data))
        report = step_report(report, findings, self.mode)
        for kind in ("repairs", "diagnostics", "skipped_checks"):
            getattr(self.findings, kind).extend(
                {"stage": stage, **item} for item in getattr(findings, kind))
        save(stage, "validation.json", report)
        for filename, value in artifacts.items():
            save(stage, filename, value)
        return data

    def block(self, stages, failed_stage: str) -> None:
        """Mark every stage after a blocking failure, and the assembly, as never run."""
        for stage in (*stages, ASSEMBLY):
            self.services.save_artifact(stage, "validation.json",
                                        blocked_by_report(failed_stage, self.mode))

    def finish_assembly(self, data: dict, selected: dict) -> TranslationResult:
        """Staged workflows: save the deterministic assembly and return its SR."""
        core, mappings = data["assembled"], data["assembly_mappings"]
        save = self.services.save_artifact
        save(ASSEMBLY, "mappings.json", mappings)
        if not mappings["final_structure"]["valid"]:
            save(ASSEMBLY, "candidate.json", core)
        save(ASSEMBLY, "validation.json",
             assembly_report(mappings["final_structure"], self.mode, self.findings))
        return self.result(core, selected)

    def result(self, core: dict, selected: dict) -> TranslationResult:
        """The compiled SR plus every step's repairs, diagnostics and skipped checks."""
        return TranslationResult(
            json.dumps(core, ensure_ascii=False, allow_nan=True), selected,
            SECTION_SCHEMA_VERSION, repairs=tuple(self.findings.repairs),
            diagnostics=tuple(self.findings.diagnostics),
            skipped_checks=tuple(self.findings.skipped_checks),
        )
