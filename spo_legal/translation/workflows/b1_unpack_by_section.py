"""b1 · Unpack by section: a3 with one unpacking invocation per fixed section.

Config value: ``staged_element``. Preparation stays global. Each invocation is
recorded as ``translation_unpacking__<section_id>`` with its own folder and
checkpoint, and inherits the logical ``translation_unpacking`` generation settings.
"""

from __future__ import annotations

from functools import partial

from spo_legal.inputs.prepared import section_layout, select_prepared_input
from spo_legal.translation.stages import ASSEMBLY, SECTION_UNPACKING_PREFIX
from spo_legal.translation.step import Call
from spo_legal.translation.steps.division import DIVISION_STEP
from spo_legal.translation.steps.entities import ENTITIES_STEP
from spo_legal.translation.steps.labels import LABELS_STEP
from spo_legal.translation.steps.references import REFERENCES_STEP
from spo_legal.translation.steps.section_unpacking import (
    SECTION_UNPACKING_STEP,
    consume_section_unpacking,
    section_target,
)
from spo_legal.translation.workflows.base import StagedWorkflow


class SectionUnpackingWorkflow(StagedWorkflow):
    name = "staged_element"
    prompt_folder = "b1"
    steps = (ENTITIES_STEP, REFERENCES_STEP, DIVISION_STEP, SECTION_UNPACKING_STEP, LABELS_STEP)

    def stage_plan(self, packet) -> tuple[str, ...]:
        selected = select_prepared_input(packet)
        return tuple(call.stage for call in self.calls(selected, {}))

    def calls(self, selected: dict, scratch: dict) -> list[Call]:
        scratch.update(combined={}, introduced=set(), owners={})
        sections = section_layout(selected)
        unpack = [
            Call(
                SECTION_UNPACKING_PREFIX + section["id"], SECTION_UNPACKING_STEP,
                consume=partial(
                    consume_section_unpacking, section_id=section["id"],
                    combined=scratch["combined"], introduced=scratch["introduced"],
                    owners=scratch["owners"],
                    last_section=section["id"] == sections[-1]["id"],
                ),
                inputs=partial(section_target, section["id"]),
            )
            for section in sections
        ]
        prepare = [Call(step.stage, step) for step in (ENTITIES_STEP, REFERENCES_STEP, DIVISION_STEP)]
        return [*prepare, *unpack, Call(LABELS_STEP.stage, LABELS_STEP)]

    def after_calls(self, data, scratch, services) -> None:
        services.save_artifact(ASSEMBLY, "tree.json", {"trees": scratch["combined"]})
        services.save_artifact(ASSEMBLY, "inspection.json", data["merged_tree_inspection"])
