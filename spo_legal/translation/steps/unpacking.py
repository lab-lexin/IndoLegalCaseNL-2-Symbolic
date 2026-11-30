"""Unpack: one property tree per description, keyed by its fixed ID (a3, extra-a5)."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from spo_legal.checks.fields import issues
from spo_legal.checks.steps.trees import inspect_trees
from spo_legal.translation.rendering import DIVIDED
from spo_legal.translation.schemas import unpacking_schema
from spo_legal.translation.stages import FIVE_CALL_PROMPT_VERSION, UNPACKING
from spo_legal.translation.step import pending_object_count, staged_step


def unpack_descriptions(
    output: Any, data: dict, *, owners: dict[str, str] | None = None,
) -> tuple[dict, dict]:
    """Match trees to the Division units, drop broken units, reuse the source audit.

    ``owners`` (unit → section) defaults to Division's units; b1's last merge
    passes the units its sections already matched.
    """
    if owners is None:
        owners = {unit["id"]: section["id"] for section in data["division"]["sections"]
                  for unit in section["units"]}
    trees, inspection = inspect_trees(output, root_sections=owners, objects=data["referents"],
                                      source_audit=data["source_audit"])
    result = deepcopy(data)
    result.update(unpacking={**deepcopy(output), "trees": trees},
                  unit_sections=inspection["unit_sections"],
                  pending_objects=inspection["pending_objects"],
                  issues=[*data.get("issues", []), *issues(output)])
    return result, {"inspection.json": inspection}


UNPACKING_STEP = staged_step(
    stage=UNPACKING, prompt_section="Unpack", prompt_version=FIVE_CALL_PROMPT_VERSION,
    response_contract="staged_unpacking_v26", response_schema=unpacking_schema,
    reads=DIVIDED, consume=unpack_descriptions, check_issues_first=True,
    report_counts=pending_object_count,
)
