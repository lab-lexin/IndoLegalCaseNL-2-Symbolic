"""Ordered run folders and a reader-facing guide; paths are relative to one run."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

ARTIFACT_LAYOUT_VERSION = 2


def stage_directory(stage: str) -> str:
    """Keep semantic stage names stable while organizing their files on disk."""
    fixed = {
        "input": "01_inputs",
        "translator": "02_translation",
        "verbalizer": "04_verbalization",
        "final": "05_final",
    }
    if stage in fixed:
        return fixed[stage]
    match = re.fullmatch(r"reference_correction(?:_([1-9][0-9]*))?", stage)
    if match:
        attempt = int(match.group(1) or 1)
        return f"03_corrections/{attempt:02d}"
    raise ValueError("unknown_artifact_stage")


def stage_file(stage: str, filename: str) -> str:
    return f"{stage_directory(stage)}/{filename}"


def write_run_guide(directory: Path, metadata: dict[str, Any]) -> None:
    """Link only artifacts that exist, including results available before a failure."""
    lines = [
        "# Read this run",
        "",
        f"Status: **{metadata['status']}**. Mode: `{metadata.get('mode', 'unknown')}`.",
        "",
        "Start with the final outputs, then trace the stages to inspect how they arose.",
        "A structurally accepted representation is not a semantic correctness result.",
        "",
        "| Folder | What to inspect |",
        "| --- | --- |",
    ]
    folders = [
        (
            "05_final",
            "Accepted representation, validation, and completed reconstruction",
        ),
        ("01_inputs", "Original source packet or supplied representation"),
        (
            "02_translation",
            "Permitted input, instructions, request, response, and checks",
        ),
        (
            "03_corrections",
            "Numbered attempts, each with its input, output, and checks",
        ),
        (
            "04_verbalization",
            "Source-free input, instructions, request, and model prose",
        ),
    ]
    for folder, description in folders:
        if (directory / folder).is_dir():
            lines.append(f"| [{folder}/]({folder}/) | {description} |")
    lines.extend(["", "## Available results", ""])
    for name in ("representation.json", "validation.json", "reconstruction.txt"):
        path = stage_file("final", name)
        if (directory / path).exists():
            lines.append(f"- [{name}]({path})")
    if not (directory / stage_directory("final")).exists():
        lines.append("No representation has been accepted; inspect the failed stage.")
    elif not (directory / stage_file("final", "reconstruction.txt")).exists():
        lines.append(
            "Reconstruction did not complete; the accepted core remains available."
        )
    lines.extend(
        [
            "",
            "## Trace and review",
            "",
            "- [run.json](run.json): versions, settings, status, and accepted-attempt path.",
        ]
    )
    for name in (
        "review.md",
        "failure.json",
        "run.original.json",
        "layout_migration.json",
    ):
        if (directory / name).exists():
            lines.append(f"- [{name}]({name})")
    lines.extend(
        [
            "",
            "Each model stage keeps `input.json`, separate `system.txt`/`user.txt`, a readable",
            "`prompt.txt`, the sent `request.json`, raw `response.txt`, and `metadata.json`",
            "when available. Translation/correction stages also keep the parsed",
            "`representation.json` and `validation.json`; corrections keep `preservation.json`.",
            "",
            "Correction `input.json` identifies the selected source, previous response, and",
            "validation feedback. The saved role files and request show the exact model input.",
            "Failed or incomplete stages retain the artifacts produced before failure.",
        ]
    )
    (directory / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
