"""Deterministic paths for the fixed per-run output layout."""

from __future__ import annotations

import re

ARTIFACT_LAYOUT_VERSION = 9


def stage_directory(stage: str, *, layout_version: int = ARTIFACT_LAYOUT_VERSION) -> str:
    """Keep semantic stage names stable while organizing their files on disk."""
    fixed = {
        "input": "01_inputs",
        "translator": "02_translation",
        "translation_entities": "02_translation/01_entities",
        "translation_references": "02_translation/02_references",
        "translation_division": "02_translation/03_division",
        "translation_unpacking": "02_translation/04_unpacking",
        "translation_encoding": "02_translation/05_encoding",
        "translation_tree": "02_translation/01_decomposition",
        "translation_identity": "02_translation/06_identity",
        "translation_decomposition": "02_translation/02_decomposition",
        "translation_graph": "02_translation/03_graph",  # Historical three-call runs.
        "translation_assembly": (
            "02_translation/07_assembly" if layout_version == 8 else "02_translation/06_assembly"
        ),
        "verbalizer": "03_reconstruction" if layout_version >= 7 else "04_verbalization",
        "final": "05_final",
        "evaluation_reconstruction": (
            "04_evaluation/reconstruction" if layout_version >= 7 else "06_evaluation/reconstruction"
        ),
    }
    if stage in fixed:
        return fixed[stage]
    element_judge = re.fullmatch(r"evaluation_reconstruction_([0-9]{4,})", stage)
    if element_judge:
        return fixed["evaluation_reconstruction"] + "/elements/" + element_judge.group(1)
    match = re.fullmatch(r"reference_correction(?:_([1-9][0-9]*))?", stage)
    if match:
        attempt = int(match.group(1) or 1)
        folder = "02_translation/corrections" if layout_version >= 7 else "03_corrections"
        return f"{folder}/{attempt:02d}"
    raise ValueError("unknown_artifact_stage")


def stage_file(stage: str, filename: str) -> str:
    return f"{stage_directory(stage)}/{filename}"
