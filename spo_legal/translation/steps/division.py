"""Division: split each fixed element into ordered descriptions with cited excerpts.

Code assigns the description IDs ``d_<section>_<n>``. Their source excerpts are
audited once here; later steps reuse that report as ``source_audit``.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from spo_legal.checks.fields import issues
from spo_legal.checks.steps.division import check_division_output
from spo_legal.checks.steps.source_alignment import audit_description_sources
from spo_legal.inputs.prepared import section_layout
from spo_legal.translation.rendering import RESOLVED
from spo_legal.translation.schemas import division_schema
from spo_legal.translation.stages import DIVISION, FIVE_CALL_PROMPT_VERSION
from spo_legal.translation.step import staged_step


def divide_reasoning(output: Any, data: dict) -> tuple[dict, dict]:
    """Keep fixed section ownership and audit source citations once."""
    expected = section_layout(data)
    check_division_output(output, expected)
    sections = []
    for section, fixed in zip(output["sections"], expected):
        units = [
            {"id": f"d_{fixed['id']}_{index}",
             "description": description["description"],
             "source_fragments": deepcopy(description.get("source_fragments"))}
            for index, description in enumerate(section["descriptions"], 1)
        ]
        sections.append({"id": fixed["id"], "units": units})
    audit = audit_description_sources(sections, data)
    result = deepcopy(data)
    result.update(division={"sections": sections}, source_audit=audit,
                  unresolved_source_units=audit["unresolved_source_units"],
                  issues=[*data.get("issues", []), *issues(output)])
    return result, {"source_links.json": audit, "descriptions.json": result["division"]}


DIVISION_STEP = staged_step(
    stage=DIVISION, prompt_section="Division", prompt_version=FIVE_CALL_PROMPT_VERSION,
    response_contract="staged_division_v26", response_schema=division_schema,
    reads=RESOLVED, consume=divide_reasoning, check_issues_first=True,
)
