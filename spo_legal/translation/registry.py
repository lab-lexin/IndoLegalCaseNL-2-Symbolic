"""Map each ``translation.system`` config value to its workflow; nothing else is selectable.

| Config value | RQ2 ID | Workflow file |
| --- | --- | --- |
| ``direct`` | a0 | ``workflows/a0_direct_sr.py`` |
| ``direct_compiled`` | a1 | ``workflows/a1_direct_trees.py`` |
| ``staged`` | a3 | ``workflows/a3_five_calls.py`` |
| ``staged_element`` | b1 | ``workflows/b1_unpack_by_section.py`` |
| ``staged_core`` | a2 | ``workflows/a2_three_calls.py`` |
| ``staged_progressive`` | c1 | ``workflows/c1_progressive_unpacking.py`` |
| ``staged_coreference`` | extra-a5 | ``workflows/extra_a5_four_calls.py`` |
"""

from __future__ import annotations

from spo_legal.errors import InputError
from spo_legal.translation.interface import TranslationWorkflow
from spo_legal.translation.workflows.a0_direct_sr import DirectSRWorkflow
from spo_legal.translation.workflows.a1_direct_trees import DirectTreesWorkflow
from spo_legal.translation.workflows.a2_three_calls import ThreeCallWorkflow
from spo_legal.translation.workflows.a3_five_calls import FiveCallWorkflow
from spo_legal.translation.workflows.b1_unpack_by_section import SectionUnpackingWorkflow
from spo_legal.translation.workflows.c1_progressive_unpacking import ProgressiveUnpackingWorkflow
from spo_legal.translation.workflows.extra_a5_four_calls import FourCallWorkflow

_WORKFLOWS = {
    workflow.name: workflow
    for workflow in (
        DirectSRWorkflow,
        DirectTreesWorkflow,
        FiveCallWorkflow,
        SectionUnpackingWorkflow,
        ThreeCallWorkflow,
        ProgressiveUnpackingWorkflow,
        FourCallWorkflow,
    )
}
TRANSLATION_WORKFLOWS = tuple(_WORKFLOWS)


def get_translation_workflow(name: str) -> TranslationWorkflow:
    factory = _WORKFLOWS.get(name)
    if factory is None:
        raise InputError("unknown_translation_system")
    return factory()


def workflow_default(name: str, attribute: str, fallback):
    """Read a workflow's class-level default without constructing it."""
    return getattr(_WORKFLOWS.get(name), attribute, fallback)
