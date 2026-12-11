"""Decide what the case keeps: an accepted SR or a candidate.

The final SR is first repaired where code can do it exactly
(``checks/final_sr/repairs.py``), then gets its one verdict
(``checks/final_sr/verdict.py``):

- valid → accepted: ``succeeded`` (nothing found) or ``succeeded_with_findings``
  (some step, or the final SR, recorded repairs or diagnostics);
- invalid → candidate (``failed_final_sr``): saved under 05_final/candidate*.json,
  never reconstructed or judged.

Step repairs and diagnostics never reject an SR; the evaluation judges meaning.
"""

from __future__ import annotations

from spo_legal.artifacts.layout import stage_file
from spo_legal.artifacts.recorder import write_json
from spo_legal.checks.outcome import classify_translation
from spo_legal.checks.policy import Findings
from spo_legal.checks.reports import candidate_report
from spo_legal.errors import InputError
from spo_legal.storage import atomic_write


def accept_representation(
    raw_representation,
    recorder,
    *,
    translation,
    selected,
    provider,
    verbalize_only,
    origin_translation_dir,
    validation_mode,
):
    """Keep accepted SRs separate from candidates."""
    metadata, directory = recorder.metadata, recorder.directory
    initial_stage = "input" if origin_translation_dir is not None else "translator"
    representation, report = recorder.checked_representation(
        raw_representation,
        stage=initial_stage,
        expected_version=translation.schema_version
        if provider != "fixture" and not verbalize_only
        else None,
        selected=None if verbalize_only else selected,
        repair_mode=None if verbalize_only or provider == "fixture" else validation_mode,
    )
    accepted_file = stage_file(initial_stage, "representation.json")
    findings = Findings()
    if not verbalize_only:
        findings = Findings(
            repairs=[*translation.repairs,
                     *({"stage": "final_sr", **item} for item in report.get("repairs", []))],
            diagnostics=list(translation.diagnostics),
            skipped_checks=list(translation.skipped_checks),
        )
        metadata["translation_report"] = classify_translation(
            findings.repairs, findings.diagnostics, report, path=accepted_file,
        )
    # A supplied fixture SR is a test input, not a model output: always rejected outright.
    rejected_fixture = provider == "fixture"
    if not verbalize_only and not (report["valid"] or rejected_fixture):
        atomic_write(recorder.artifact("final", "candidate.json"),
                     (directory / accepted_file).read_bytes())
        write_json(recorder.artifact("final", "candidate_validation.json"),
                   candidate_report(report, findings, validation_mode))
        metadata["validation"].update(pipeline_valid=False, accepted_representation=None)
        metadata["artifacts"].update(
            candidate_representation=stage_file("final", "candidate.json"),
            candidate_validation=stage_file("final", "candidate_validation.json"),
        )
        metadata["translation_report"]["candidate_path"] = metadata["artifacts"][
            "candidate_representation"
        ]
        metadata["stage"] = "translation_candidate"
        recorder.save()
        raise InputError("translation_validation_errors")
    if not report["valid"]:  # a supplied SR (fixture or verbalize-only) that fails the verdict
        raise InputError("invalid_representation")
    if origin_translation_dir is not None:
        accepted_file = stage_file("translator", "representation.json")
    metadata["validation"]["accepted_representation"] = accepted_file
    metadata["validation"]["pipeline_valid"] = True
    atomic_write(recorder.artifact("final", "representation.json"),
                 (directory / accepted_file).read_bytes())
    atomic_write(recorder.artifact("final", "validation.json"),
                 (directory / accepted_file).with_name("validation.json").read_bytes())
    metadata["artifacts"].update(
        {
            "accepted_attempt": accepted_file,
            "final_representation": stage_file("final", "representation.json"),
            "final_validation": stage_file("final", "validation.json"),
        }
    )
    if not verbalize_only:
        metadata["translation_report"]["accepted_path"] = metadata["artifacts"]["final_representation"]
    recorder.save()
    return representation
