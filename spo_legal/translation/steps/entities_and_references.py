"""Entities and References in one call (a2, extra-a5): list referents, rewrite passages.

The saved stage ID stays ``translation_coreference``; prompt.md calls it ``Coreference``.
"""

from __future__ import annotations

from typing import Any

from spo_legal.checks.steps.entities import check_entities_and_references_output
from spo_legal.translation.rendering import SOURCE
from spo_legal.translation.schemas import entities_and_references_schema
from spo_legal.translation.stages import COMBINED_CALL_PROMPT_VERSION, ENTITIES_AND_REFERENCES
from spo_legal.translation.step import staged_step
from spo_legal.translation.steps.entities import collect_entities
from spo_legal.translation.steps.references import resolve_entity_references


def consume_entities_and_references(output: Any, data: dict) -> tuple[dict, dict]:
    """Check a combined response as Entities, then References."""
    check_entities_and_references_output(output)
    data, _ = collect_entities({"entities": output["entities"]}, data)
    return resolve_entity_references({
        "passages": output["passages"], "issues": output.get("issues", []),
    }, data)


ENTITIES_AND_REFERENCES_STEP = staged_step(
    stage=ENTITIES_AND_REFERENCES, prompt_section="Coreference",
    prompt_version=COMBINED_CALL_PROMPT_VERSION, response_contract="staged_coreference_v1",
    response_schema=entities_and_references_schema, reads=SOURCE,
    consume=consume_entities_and_references,
)
