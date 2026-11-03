"""Deterministic paths for the fixed per-run output layout."""

from __future__ import annotations

import re

ARTIFACT_LAYOUT_VERSION = 3


def stage_directory(stage: str) -> str:
    """Keep semantic stage names stable while organizing their files on disk."""
    fixed = {
        "input": "01_inputs",
        "translator": "02_translation",
        "translation_references": "02_translation/01_references",
        "translation_decomposition": "02_translation/02_decomposition",
        "translation_graph": "02_translation/03_graph",  # Historical three-call runs.
        "translation_assembly": "02_translation/03_assembly",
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
