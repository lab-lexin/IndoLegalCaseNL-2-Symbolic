"""The one final-SR verdict, computed once at acceptance for every workflow.

Graph contract (``structure.py``) plus, for a translation, the prepared fixed
sections (``sections.py``). Staged workflows build their sections in code, so
that part only ever fails for a0, whose model writes the whole SR. Translation
steps do not report these errors again; ``translation_assembly`` and step
``mappings.json`` keep the compile-time graph result as evidence.
"""

from __future__ import annotations

from typing import Any

from spo_legal.checks.final_sr.sections import section_errors
from spo_legal.checks.final_sr.structure import validate


def final_sr_report(
    value: Any, *, expected_version: str | None = None, selected: dict | None = None,
) -> dict:
    report = validate(value, expected_version=expected_version)
    sections = section_errors(value, selected) if selected is not None else []
    if not sections:
        return report
    return {**report, "valid": False, "errors": [*report["errors"], *sections]}
