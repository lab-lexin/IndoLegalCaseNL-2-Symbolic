"""Stage-specific instructions and two connected fictional demonstrations."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from ...errors import InputError
from ...prompts.common import (
    PROMPT_STYLES,
    CompiledPrompt,
    digest,
    json_block,
    load_template,
    read_resource,
)
from ...schema import parse_json
from .contracts import (
    STAGED_VERSION,
    STAGES,
    decomposition_schema,
    graph_schema,
    record,
    reference_schema,
    require,
    string,
)
from .references import resolve_references

TEMPLATES = dict(zip(STAGES, ("references.md", "decomposition.md", "graph.md")))
SCHEMAS = dict(zip(STAGES, (reference_schema, decomposition_schema, graph_schema)))


def passage_document(data: dict[str, Any]) -> str:
    """Display exact text and passage order; metadata remains in the saved packet."""
    sections = ["CONTEXT — reference resolution only"]
    for passage in data["context"]:
        sections.append(f"[{passage['id']}]\n{passage['text']}")
    if not data["context"]:
        sections.append("(No supplied context.)")
    sections.append("SELECTED PASSAGES — translation target")
    for passage in data["passages"]:
        sections.append(f"[{passage['id']}]\n{passage['text']}")
    return "\n\n".join(sections)


def stage_input(stage: str, data: dict[str, Any]) -> str:
    if stage == STAGES[0]:
        return passage_document(data)
    if stage == STAGES[1]:
        return (
            "## Original text\n\n" + passage_document(data["original"])
            + "\n\n## Shared referents\n\n" + json_block(data["resolved"]["objects"])
            + "\n\n## Resolved text\n\n" + passage_document(data["resolved"])
        )
    return (
        "## Original text for source inspection\n\n" + passage_document(data["original"])
        + "\n\n## Established objects\n\n" + json_block(data["objects"])
        + "\n\n## Decomposition to consume\n\n" + json_block(data["decomposition"])
    )


def compile_stage(
    stage: str, data: dict[str, Any], *, style: str = "few-shot"
) -> CompiledPrompt:
    """Compile exactly one stage contract; downstream examples use upstream outputs."""
    if stage not in STAGES:
        raise InputError("unknown_translation_stage")
    if style not in PROMPT_STYLES:
        raise InputError("invalid_prompt_style")
    instructions, template_hash = load_template(__package__, TEMPLATES[stage])
    blocks = []
    example_ids = []
    example_hashes = []
    examples_hash = None
    if style == "few-shot":
        raw = read_resource(__package__, "examples.json")
        examples = parse_json(raw.decode("utf-8-sig"))
        if not isinstance(examples, list) or not examples:
            raise InputError("invalid_staged_examples")
        examples_hash = hashlib.sha256(raw).hexdigest()
        for example in examples:
            record(
                example,
                {"id", "input", "references", "decomposition", "graph"},
                set(),
                "$examples[]",
            )
            string(example["id"], "$examples[].id")
            require(example["id"] not in example_ids, "duplicate_example_id")
            selected = example["input"]
            resolved, _ = resolve_references(example["references"], selected)
            if stage == STAGES[0]:
                example_input, output = selected, example["references"]
            elif stage == STAGES[1]:
                example_input = {"original": selected, "resolved": resolved}
                output = example["decomposition"]
            else:
                example_input = {
                    "original": selected, "objects": resolved["objects"],
                    "decomposition": example["decomposition"],
                }
                output = example["graph"]
            identifier = example["id"]
            example_ids.append(identifier)
            canonical = json.dumps(
                {"input": example_input, "output": output},
                ensure_ascii=False, sort_keys=True, allow_nan=False,
            )
            example_hashes.append((identifier, digest(canonical)))
            blocks.append(
                f"# Fictional example: {identifier}\n\n"
                + stage_input(stage, example_input)
                + "\n\n## Required response\n\n" + json_block(output)
            )
    blocks.append("# Actual input\n\n" + stage_input(stage, data))
    return CompiledPrompt(
        instructions=instructions,
        user_payload="\n\n".join(blocks) + "\n",
        version=STAGED_VERSION,
        template_sha256=template_hash,
        style=style,
        example_ids=tuple(example_ids),
        examples_sha256=examples_hash,
        example_hashes=tuple(example_hashes),
        response_schema=SCHEMAS[stage](),
        response_contract=f"staged_{stage.removeprefix('translation_')}_v1",
    )
