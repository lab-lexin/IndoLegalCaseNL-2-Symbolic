"""Stage-specific instructions and connected fictional demonstrations."""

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
from ...representation.schema import parse_json
from .contracts import (
    PROMPT_VERSIONS,
    STAGES,
    division_schema,
    encoding_schema,
    entity_schema,
    record,
    reference_schema,
    unpacking_schema,
    require,
    string,
)
from .handoffs import advance
from .scopes import section_layout, select_staged_input

TEMPLATES = dict(zip(STAGES, (
    "entities.md", "references.md", "division.md", "unpacking.md", "encoding.md",
)))
SCHEMAS = dict(zip(STAGES, (
    entity_schema, reference_schema, division_schema, unpacking_schema, encoding_schema,
)))


def passage_document(data: dict[str, Any], *, include_units: bool = False) -> str:
    """Keep each element's source, divided units and accepted trees adjacent."""
    def display(identifier: str, text: str) -> str:
        return f"[{identifier}]\n{text}"

    sections = ["SELECTED REASONING"]
    passages = {item["id"]: item["text"] for item in data["passages"]}
    layout = {item["id"]: item for item in section_layout(data)}
    divided = (
        {item["id"]: item for item in data["division"]["sections"]}
        if include_units else {}
    )
    for analysis in data["analyses"]:
        sections.append(
            f"ANALYSIS {analysis['id']}\n"
            + "Articles: " + (" jo. ".join(analysis["articles"]) or "Not supplied")
            + "\nCharge: " + (analysis["charge"] or "Not supplied")
        )
        members = set(analysis["passage_ids"])
        for section in layout.values():
            if not members.intersection(section["passage_ids"]):
                continue
            sections.append(
                f"SECTION {section['id']}\nContainer heading: {section['heading']}"
            )
            for identifier in section["passage_ids"]:
                sections.append(display(identifier, passages[identifier]))
            if include_units:
                units = divided[section["id"]]["units"]
                sections.append("Description units in this element:\n" + json_block([
                    {key: unit[key] for key in ("id", "description", "source_fragments")}
                    for unit in units
                ]))
                if "unpacking" in data:
                    sections.append("Accepted trees in this element:\n" + json_block({
                        unit["id"]: data["unpacking"]["trees"][unit["id"]] for unit in units
                    }))
    return "\n\n".join(sections)


def stage_input(stage: str, data: dict[str, Any]) -> str:
    if stage == STAGES[0]:
        return passage_document(data)
    result = (
        "## Entity inventory\n\n"
        + json_block(data["referents"])
        + "\n\n## Selected text\n\n" + passage_document(
            data, include_units=stage in {"translation_unpacking", "translation_encoding"},
        )
        + "\n\n## Unresolved issues\n\n" + json_block(data.get("issues", []))
    )
    if stage == "translation_encoding":
        result += "\n\n## IDs requiring labels\n\n" + json_block(list(data["pending_objects"]))
    return result


def stage_snapshot(stage: str, data: dict[str, Any]) -> dict[str, Any]:
    """Save only a stage's structured inputs, not the accumulated runner state."""
    snapshot = {
        "passages": data["passages"],
        "analyses": [{key: analysis[key] for key in (
            "id", "articles", "charge", "passage_ids", "elements",
        )} for analysis in data["analyses"]],
    }
    if stage != STAGES[0]:
        snapshot.update(referents=data["referents"], issues=data.get("issues", []))
    if stage in {"translation_unpacking", "translation_encoding"}:
        snapshot["division"] = data["division"]
    if stage == "translation_encoding":
        snapshot.update(unpacking=data["unpacking"], pending_objects=list(data["pending_objects"]))
    return snapshot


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
                {"id", "input", "outputs"},
                set(),
                "$examples[]",
            )
            string(example["id"], "$examples[].id")
            require(example["id"] not in example_ids, "duplicate_example_id")
            selected = select_staged_input(example["input"])
            example_input = selected
            for previous_stage in STAGES:
                if previous_stage == stage:
                    break
                example_input, _ = advance(
                    previous_stage, example["outputs"][previous_stage], example_input,
                )
            output = example["outputs"][stage]
            identifier = example["id"]
            example_ids.append(identifier)
            canonical = json.dumps(
                {"input": stage_snapshot(stage, example_input), "output": output},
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
        version=PROMPT_VERSIONS[stage],
        template_sha256=template_hash,
        style=style,
        example_ids=tuple(example_ids),
        examples_sha256=examples_hash,
        example_hashes=tuple(example_hashes),
        response_schema=SCHEMAS[stage](),
        response_contract=(
            f"staged_{stage.removeprefix('translation_')}"
            + "_v16"
        ),
    )
