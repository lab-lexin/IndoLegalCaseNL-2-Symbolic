"""Entities: inventory the referents in the selected reasoning (a3, b1, c1)."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from spo_legal.checks.fields import issues
from spo_legal.checks.steps.entities import check_entities_output
from spo_legal.translation.rendering import SOURCE
from spo_legal.translation.schemas import entities_schema
from spo_legal.translation.stages import ENTITIES, FIVE_CALL_PROMPT_VERSION
from spo_legal.translation.step import staged_step


def collect_entities(output: Any, data: dict) -> tuple[dict, dict]:
    """Accept the flat entity registry; this does not verify identity or coverage."""
    entities = check_entities_output(output)
    result = deepcopy(data)
    result.update(referents=entities, issues=issues(output))
    return result, {}


ENTITIES_STEP = staged_step(
    stage=ENTITIES, prompt_section="Entities", prompt_version=FIVE_CALL_PROMPT_VERSION,
    response_contract="staged_entities_v26", response_schema=entities_schema,
    reads=SOURCE, consume=collect_entities, check_issues_first=True,
)
