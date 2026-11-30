"""References: rewrite passages so supported mentions use the entity inventory (a3, b1, c1)."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from spo_legal.checks.fields import issues
from spo_legal.checks.steps.references import (
    check_references_output,
    check_rewritten_passages,
    rewrite_audit,
    rewrite_record,
)
from spo_legal.translation.rendering import RESOLVED
from spo_legal.translation.schemas import references_schema
from spo_legal.translation.stages import FIVE_CALL_PROMPT_VERSION, REFERENCES
from spo_legal.translation.step import staged_step


def resolve_entity_references(output: Any, data: dict) -> tuple[dict, dict]:
    """Retain the model rewrite and its mechanical edit audit."""
    check_references_output(output)
    resolved, audit = consume_resolved_passages({**output, "referents": data["referents"]}, data)
    resolved["issues"] = [*data.get("issues", []), *issues(output)]
    return resolved, {"rewrite_audit.json": audit}


def consume_resolved_passages(output: Any, selected: dict[str, Any]) -> tuple[dict, dict]:
    """Replace passage text with the checked, ID-matched rewrite; save a diff for review."""
    checked = check_rewritten_passages(output, selected)
    resolved = {**deepcopy(selected), "referents": checked["referents"]}
    records = []
    for area in ("passages", "context"):
        resolved[area] = checked[area]
        for item, original in zip(checked[area], selected[area]):
            records.append(rewrite_record(area, item["id"], original["text"], item["text"]))
    resolved["issues"] = issues(output)
    return resolved, rewrite_audit(records)


REFERENCES_STEP = staged_step(
    stage=REFERENCES, prompt_section="References", prompt_version=FIVE_CALL_PROMPT_VERSION,
    response_contract="staged_references_v26", response_schema=references_schema,
    reads=RESOLVED, consume=resolve_entity_references, check_issues_first=True,
)
