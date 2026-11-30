"""Build translation requests from each workflow's ``prompt_templates/`` folder.

A workflow folder holds ``prompt.md`` (one ``<!-- call: Name -->`` section per
model call) and ``examples.json`` (which story views each call demonstrates).
The ten shared story files live in ``prompt_templates/examples/``.
"""

from __future__ import annotations

import re
from collections.abc import Callable

from spo_legal.checks.examples import check_direct_example
from spo_legal.errors import InputError
from spo_legal.inputs.prepared import model_input, select_prepared_input
from spo_legal.prompts.common import (
    PROMPT_STYLES,
    CompiledPrompt,
    digest,
    json_block,
    load_template,
)
from spo_legal.prompts.examples import example_hashes, read_example_resource, render_examples
from spo_legal.representation.schema import SECTION_SCHEMA_VERSION, provider_schema
from spo_legal.translation.schemas import direct_trees_schema
from spo_legal.translation.stages import DIRECT_SR_PROMPT_VERSION

PROMPT_FOLDERS = {
    "a0": "a0-Coreference_Division_Unpack_FinalSPO",
    "a1": "a1-Coreference_Division_Unpack_Label",
    "a2": "a2-Coreference-Division-Unpack_Label",
    "a3": "a3-Entities-References-Division-Unpack-Label",
    "b1": "b1-Entities-References-Division-UnpackBySection-Label",
    "c1": "c1-Entities-References-Division-DraftUnpack-ExpandTargets-Label",
    "extra-a5": "extra-a5-Coreference-Division-Unpack-Label",
}
CALL_MARKER = re.compile(r"(?:\A|(?:\r?\n){2})<!-- call: (\w+) -->\r?\n")
STORY_SELECTOR = re.compile(r"([a-z0-9-]+):([A-Za-z0-9_]+)")


def load_translation_examples(workflow: str, call: str) -> tuple[list[dict], str, dict[str, str]]:
    """Read the ordered story views declared for this call."""
    selection = read_example_resource(__package__, f"{PROMPT_FOLDERS[workflow]}/examples.json")
    selectors = selection.get(call) if isinstance(selection, dict) else None
    if not isinstance(selectors, list) or not selectors:
        raise InputError(f"missing_workflow_examples:{workflow}:{call}")

    pairs = []
    for selector in selectors:
        match = STORY_SELECTOR.fullmatch(selector) if isinstance(selector, str) else None
        if match is None:
            raise InputError(f"invalid_story_selector:{workflow}:{call}")
        story_id, view = match.groups()
        story = read_example_resource(__package__, f"examples/{story_id}.json")
        views = story.get("views") if isinstance(story, dict) else None
        if not isinstance(views, dict) or view not in views:
            raise InputError(f"missing_story_view:{selector}")
        pairs.append(views[view])
    bank_hash, hashes = example_hashes(pairs)
    return pairs, bank_hash, hashes


def load_call_instructions(workflow: str, call: str) -> str:
    source, _ = load_template(__package__, f"{PROMPT_FOLDERS[workflow]}/prompt.md")
    before_first, *sections = CALL_MARKER.split(source)
    calls = dict(zip(sections[::2], sections[1::2]))
    if before_first or len(calls) * 2 != len(sections):
        raise InputError("invalid_workflow_prompt_sections")
    instructions = calls.get(call, "")
    if not instructions.strip():
        raise InputError(f"missing_workflow_prompt_call:{workflow}:{call}")
    return instructions


def compile_prompt(
    workflow: str,
    call: str,
    data: dict,
    *,
    style: str,
    version: str,
    response_schema: dict,
    response_contract: str,
    format_input: Callable[[dict], str] = json_block,
    schema_version: str | None = None,
    check_example: Callable[[dict], None] | None = None,
) -> CompiledPrompt:
    """Load task text, the matching demonstrations, and the actual input."""
    if style not in PROMPT_STYLES:
        raise InputError("invalid_prompt_style")

    instructions = load_call_instructions(workflow, call)

    blocks = []
    pairs, examples_hash, hashes = [], None, {}
    if style == "few-shot":
        pairs, examples_hash, hashes = load_translation_examples(workflow, call)
        if check_example is not None:
            for pair in pairs:
                check_example(pair)
        blocks.append(render_examples(pairs, format_input))
    blocks.append("# Actual input\n\n" + format_input(data))

    return CompiledPrompt(
        instructions=instructions,
        user_payload="\n\n".join(blocks) + "\n",
        version=version,
        template_sha256=digest(instructions),
        style=style,
        example_ids=tuple(pair["id"] for pair in pairs),
        examples_sha256=examples_hash,
        example_hashes=tuple(hashes.items()),
        schema_version=schema_version,
        response_schema=response_schema,
        response_contract=response_contract,
    )


# ----- single-call (direct) workflows ----------------------------------------

DIRECT_CALLS = {
    "sr": ("a0", "TranslateToSPO"),
    "trees": ("a1", "TranslateToTrees"),
}


def load_direct_examples(target: str = "sr") -> tuple[list[dict], str, dict[str, str]]:
    """Read and check the shared stories in the selected single-call format."""
    if target not in DIRECT_CALLS:
        raise InputError("invalid_single_call_prompt_options")
    pairs, bank_hash, hashes = load_translation_examples(*DIRECT_CALLS[target])
    for pair in pairs:
        check_direct_example(pair, target)
    return pairs, bank_hash, hashes


def compile_single_call(
    packet, *, target: str, style: str, version: str,
) -> CompiledPrompt:
    """One coherent procedure, one target schema, and no exposed reasoning trace."""
    if target not in DIRECT_CALLS or style not in PROMPT_STYLES:
        raise InputError("invalid_single_call_prompt_options")
    selected = select_prepared_input(packet)
    if target == "trees":
        schema, schema_version = direct_trees_schema(), None
    else:
        schema = provider_schema(SECTION_SCHEMA_VERSION)
        schema_version = SECTION_SCHEMA_VERSION
    workflow, call = DIRECT_CALLS[target]
    return compile_prompt(
        workflow,
        call,
        model_input(selected),
        version=version,
        style=style,
        schema_version=schema_version,
        response_schema=schema,
        response_contract=f"single_call_{target}_v1",
        check_example=lambda pair: check_direct_example(pair, target),
    )


def compile_translator(packet, *, style: str = "few-shot") -> CompiledPrompt:
    """The a0 request: the whole selection to final SR in one call."""
    return compile_single_call(
        packet, target="sr", style=style, version=DIRECT_SR_PROMPT_VERSION,
    )
