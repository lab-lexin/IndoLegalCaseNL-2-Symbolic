"""Bounded final-SR reference repair with restricted edits and preservation checks."""

from __future__ import annotations

import json
from typing import Any

from spo_legal.errors import InputError
from spo_legal.models.calls import RecordedCalls
from spo_legal.artifacts.layout import stage_directory, stage_file
from spo_legal.artifacts.recorder import RunRecorder, write_json
from spo_legal.representation.schema import (
    SECTION_SCHEMA_VERSIONS,
    core_sections,
    parse_json,
    representation_version,
)
from spo_legal.correction.edits import (
    REFERENCE_EDIT_FORMAT,
    REFERENCE_ERRORS,
    apply_reference_edits,
)
from spo_legal.correction.prompts import compile_reference_correction


def reference_only(report: dict[str, Any]) -> bool:
    """Only reference errors are eligible for the narrowly scoped correction stage."""
    return bool(report["errors"]) and all(
        error["code"] in REFERENCE_ERRORS for error in report["errors"]
    )


def correction_preservation(
    previous: dict[str, Any], corrected: dict[str, Any], report: dict[str, Any]
) -> dict[str, Any]:
    """Prevent reference repair from deleting records or rewriting unaffected content.

    Called only for well-shaped cores. This is an editing boundary, not a meaning check.
    """
    editable = {error["record_id"] for error in report["errors"]}
    errors = []
    version = representation_version(previous)
    if version != representation_version(corrected):
        return {
            "valid": False,
            "errors": [{"code": "changed_core_format"}],
            "meaning_assessed": False,
        }
    if version in SECTION_SCHEMA_VERSIONS:
        before_sections = core_sections(previous)
        after_sections = core_sections(corrected)
        if [item["id"] for item in before_sections] != [
            item["id"] for item in after_sections
        ]:
            errors.append({"code": "changed_section_order_or_ids"})
        headings = {item["id"]: item["heading"] for item in after_sections}
        for section in before_sections:
            if headings.get(section["id"]) != section["heading"]:
                errors.append(
                    {
                        "code": "removed_or_changed_section_heading",
                        "section_id": section["id"],
                    }
                )
    for identifier, label in previous["objects"].items():
        if corrected["objects"].get(identifier) != label:
            errors.append(
                {"code": "removed_or_changed_object", "record_id": identifier}
            )
    if previous.get("coreference_groups") != corrected.get("coreference_groups"):
        errors.append({"code": "changed_coreference_groups"})
    for container in ("statements", "groups"):
        new_records = {
            record["id"]: (record, section.get("id"))
            for section in core_sections(corrected)
            for record in section[container]
        }
        for section in core_sections(previous):
            for record in section[container]:
                identifier = record["id"]
                if identifier not in new_records:
                    errors.append({"code": "removed_record", "record_id": identifier})
                    continue
                replacement, section_id = new_records[identifier]
                if section_id != section.get("id"):
                    errors.append(
                        {"code": "changed_record_section", "record_id": identifier}
                    )
                if identifier not in editable and record != replacement:
                    errors.append(
                        {"code": "changed_unaffected_record", "record_id": identifier}
                    )
    return {"valid": not errors, "errors": errors, "meaning_assessed": False}


def correct_references(
    representation: dict[str, Any],
    report: dict[str, Any],
    selected: dict[str, Any],
    *,
    attempts: int,
    recorder: RunRecorder,
    calls: RecordedCalls,
) -> tuple[dict[str, Any], str]:
    """Repair only eligible reference failures; return the accepted candidate and path."""
    if type(attempts) is not int or attempts not in (1, 2) or not reference_only(report):
        raise InputError("invalid_representation")
    for attempt in range(1, attempts + 1):
        stage = (
            "reference_correction"
            if attempt == 1
            else f"reference_correction_{attempt}"
        )
        correction_prompt = compile_reference_correction(
            selected, json.dumps(representation, ensure_ascii=False), report
        )
        write_json(
            recorder.artifact(stage, "input.json"),
            {
                "source": selected,
                "previous_representation": representation,
                "validation": report,
            },
        )
        correction_request = calls.save_prompt(
            stage, correction_prompt, calls.output_mode
        )
        recorder.metadata["validation"]["correction_attempted"] = True
        recorder.metadata["translation_outcome"] = "reference_correction_incomplete"
        attempt_metadata = {
            "attempt": attempt,
            "stage": stage,
            "directory": stage_directory(stage),
            "valid": None,
            "error_count": None,
            "preservation_valid": None,
            "edits_valid": None,
            "edit_format": REFERENCE_EDIT_FORMAT,
        }
        recorder.metadata["corrections"].append(attempt_metadata)
        edits_raw = calls.complete(stage, correction_request)
        recorder.metadata["stage"] = stage + "_edits"
        try:
            edits = parse_json(edits_raw)
        except InputError as exc:
            edit_report = {
                "valid": False,
                "edit_format": REFERENCE_EDIT_FORMAT,
                "errors": [{"path": "$", "code": str(exc)}],
                "meaning_assessed": False,
            }
            write_json(recorder.artifact(stage, "edits_validation.json"), edit_report)
            attempt_metadata.update(edits_valid=False)
            recorder.metadata["translation_outcome"] = "rejected_reference_edits"
            raise InputError("invalid_reference_edits_json") from None
        write_json(recorder.artifact(stage, "edits.json"), edits, allow_nan=True)
        corrected, edit_report = apply_reference_edits(representation, edits, report)
        write_json(recorder.artifact(stage, "edits_validation.json"), edit_report)
        attempt_metadata["edits_valid"] = edit_report["valid"]
        if not edit_report["valid"]:
            recorder.metadata["translation_outcome"] = "rejected_reference_edits"
            raise InputError("invalid_reference_edits")
        corrected, corrected_report = recorder.checked_representation(
            json.dumps(corrected, ensure_ascii=False),
            stage=stage,
            expected_version=representation_version(representation),
        )
        attempt_metadata.update(
            valid=corrected_report["valid"],
            error_count=len(corrected_report["errors"]),
        )
        preservation = correction_preservation(representation, corrected, report)
        write_json(recorder.artifact(stage, "preservation.json"), preservation)
        attempt_metadata["preservation_valid"] = preservation["valid"]
        if not preservation["valid"]:
            recorder.metadata["stage"] = stage + "_preservation"
            recorder.metadata["translation_outcome"] = (
                "rejected_changed_reference_correction"
            )
            raise InputError("correction_changed_unaffected_content")
        # Cycles and other structural failures cannot trigger another repair.
        if not corrected_report["valid"] and not reference_only(corrected_report):
            recorder.metadata["translation_outcome"] = "invalid_after_reference_correction"
            raise InputError("invalid_representation")
        if corrected_report["valid"]:
            recorder.metadata["translation_outcome"] = "valid_after_reference_correction"
            recorder.save()
            return corrected, stage_file(stage, "representation.json")
        recorder.metadata["translation_outcome"] = "invalid_after_reference_correction"
        if attempt == attempts:
            raise InputError("invalid_representation")
        # Next attempt sees the assembled SR, never the previous edit response.
        representation, report = corrected, corrected_report
    raise InputError("invalid_representation")
