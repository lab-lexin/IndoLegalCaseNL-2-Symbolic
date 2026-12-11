"""Persist one run's artifacts, structural reports and execution metadata."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from spo_legal.errors import InputError
from spo_legal.checks.final_sr.repairs import repair_final_sr
from spo_legal.checks.final_sr.verdict import final_sr_report
from spo_legal.checks.outcome import stage_status
from spo_legal.checks.policy import validation_scope
from spo_legal.representation.schema import parse_json, read_json
from spo_legal.storage import atomic_json, atomic_write, storage_path
from spo_legal.artifacts.layout import stage_file


def write_json(path: Path, value: Any, *, allow_nan: bool = False) -> None:
    """Keep the previous complete record until its replacement is flushed."""
    atomic_json(path, value, allow_nan=allow_nan)


REVIEW = """# Manual comparison (pending)

No human semantic review has been assigned. Structural validity is not semantic fidelity.
Any automated judgment is retained separately under 04_evaluation/.
Fixture stages use supplied data or deterministic notation; no model was called.

Compare the packet (if present), representation, and reconstruction independently.
Record source passage ID, relevant statement/group IDs, observed difference, and correction.

| Check | Finding | Source / SPO IDs |
| --- | --- | --- |
| Explicit content omitted | Pending | |
| Unsupported content added | Pending | |
| Labels and referents | Pending | |
| Attribution / negation / modality / quantities | Pending | |
| AND / OR and scope | Pending | |
| Conclusions and their stated grounds | Pending | |
| Information lost by reconstruction | Pending | |

Reviewer:
Date:
Changes proposed (do not overwrite the retained original run):
"""


class RunRecorder:
    """Own artifact paths and mutable run metadata; acceptance belongs to procedures."""

    def __init__(self, directory: Path, metadata: dict[str, Any]):
        self.directory = directory
        self.metadata = metadata
        self.save()
        (directory / "review.md").write_text(REVIEW, encoding="utf-8")

    def save(self) -> None:
        """Persist the current execution boundary without rewriting prior outputs."""
        write_json(self.directory / "run.json", self.metadata)

    @classmethod
    def open_existing(cls, directory: Path) -> RunRecorder:
        """Attach to an explicitly selected bundle without recreating its review."""
        recorder = cls.__new__(cls)
        recorder.directory = storage_path(directory)
        recorder.metadata = read_json(recorder.directory / "run.json")
        return recorder

    def retain_translation(self, source: Path, supplied_core: bytes) -> None:
        """Copy original translation evidence, with provenance and no model-call claim."""
        source = storage_path(source)
        target = storage_path(self.directory / "02_translation")
        if target.resolve().is_relative_to(source.resolve()):
            raise InputError("translation_copy_destination_inside_origin")
        if not source.is_dir() or not (source / "representation.json").is_file():
            raise InputError("saved_translation_unavailable")
        if (source / "representation.json").read_bytes() != supplied_core:
            raise InputError("saved_translation_representation_mismatch")
        files = []
        for file in sorted(source.rglob("*")):
            if not file.is_file():
                continue
            try:
                file.resolve().relative_to(source.resolve())
            except ValueError:
                raise InputError("translation_source_outside_origin") from None
            relative = file.relative_to(source)
            content = file.read_bytes()
            atomic_write(self.artifact("translator", relative.as_posix()), content)
            files.append({"path": relative.as_posix(), "sha256": hashlib.sha256(content).hexdigest()})
        provenance = {"source_directory": str(source), "model_calls_in_this_run": 0, "files": files}
        write_json(self.artifact("input", "translation_origin.json"), provenance)
        self.metadata["imported_translation"] = {
            "directory": "02_translation", "file_count": len(files),
            "provenance": "01_inputs/translation_origin.json", "model_calls_in_this_run": 0,
        }
        self.save()

    def artifact(self, stage: str, filename: str) -> Path:
        """Locate an artifact and create only the directory needed to write it."""
        path = self.directory / stage_file(stage, filename)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def save_input(self, stage: str, value: dict[str, Any]) -> None:
        """Record a method's handoff and mark a declared internal step as running."""
        self.metadata["stage"] = stage
        if stage in self.metadata.get("translation_stage_statuses", {}):
            self.metadata["translation_stage_statuses"][stage] = "running"
        write_json(self.artifact(stage, "input.json"), value)
        self.save()

    def save_translation_artifact(self, stage: str, filename: str, value: Any) -> None:
        """Retain an internal output/check without accepting its semantic content."""
        stages = self.metadata.get("translation_stage_statuses", {})
        assembly = stage == "translation_assembly"
        if (stage not in stages and not assembly) or filename not in {
            "output.json",
            "validation.json",
            "resolved.json",
            "replacements.json",
            "rewrite_audit.json",
            "source_links.json",
            "tree.json",
            "mappings.json",
            "declarations.json",
            "descriptions.json",
            "inspection.json",
            "candidate.json",
            "compiled.json",
            "compiled_inspection.json",
            "identity_audit.json",
        }:
            raise InputError("unknown_translation_artifact")
        write_json(
            self.artifact(stage, filename), value, allow_nan=filename in {"output.json", "candidate.json"}
        )
        self.metadata["artifacts"][f"{stage}_{Path(filename).stem}"] = stage_file(
            stage, filename
        )
        if filename == "validation.json":
            self.metadata["stage"] = stage + "_validation"
            status = stage_status(value)
            if assembly:
                self.metadata["translation_assembly"] = {
                    "status": status, "model_call": False,
                }
            else:
                self.metadata["translation_stage_statuses"][stage] = status
        self.save()

    def checked_representation(
        self,
        raw: str,
        *,
        stage: str = "translator",
        expected_version: str | None = None,
        selected: dict[str, Any] | None = None,
        repair_mode: str | None = None,
    ) -> tuple[Any, dict[str, Any]]:
        """Retain each attempt separately; the caller decides eligibility and acceptance.

        ``selected`` (translations only) adds the fixed-section check to the verdict.
        ``repair_mode`` (a translation's validation mode) first applies the final-SR
        repairs (``checks/final_sr/repairs.py``); the saved SR is the repaired one
        and ``validation.json`` lists the repairs. The raw response stays as returned.
        """
        self.metadata["stage"] = "validation"
        try:
            value = parse_json(raw)
        except InputError as exc:
            write_json(
                self.artifact(stage, "validation.json"),
                {
                    "valid": False,
                    "schema_version": None,
                    "errors": [{"path": "$", "code": str(exc)}],
                    "meaning_assessed": False,
                },
            )
            self.metadata["validation"]["initial_valid"] = False
            raise InputError("invalid_representation_json") from None
        repairs = None
        if repair_mode is not None:
            with validation_scope(repair_mode) as findings:
                value = repair_final_sr(value, selected)
            repairs = findings.repairs
        report = final_sr_report(value, expected_version=expected_version, selected=selected)
        if repairs is not None:
            report = {**report, "repairs": repairs}
        if stage in self.metadata.get("translation_stage_statuses", {}):
            self.metadata["translation_stage_statuses"][stage] = (
                ("passed_with_findings" if repairs else "passed") if report["valid"]
                else "graph_invalid"
            )
        self.metadata["schema_version"] = report["schema_version"]
        # Invalid numeric outputs are retained as parsed, never silently repaired.
        write_json(self.artifact(stage, "representation.json"), value, allow_nan=True)
        write_json(self.artifact(stage, "validation.json"), report)
        self.metadata["validation"]["initial_valid"] = report["valid"]
        self.save()
        return value, report
