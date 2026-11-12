"""Stage-specific instructions and independent, principle-grouped demonstrations."""

from __future__ import annotations

from typing import Any

from spo_legal.errors import InputError
from spo_legal.prompts.common import (
    PROMPT_STYLES,
    CompiledPrompt,
    json_block,
    load_template,
)
from spo_legal.prompts.examples import load_example_pairs, render_examples
from spo_legal.translation.staged.contracts import (
    PROMPT_VERSIONS,
    STAGES,
    division_schema,
    encoding_schema,
    entity_schema,
    reference_schema,
    unpacking_schema,
)
from spo_legal.translation.shared.prepared import section_layout

TEMPLATES = dict(zip(STAGES, (
    "entities.md", "references.md", "division.md", "unpacking.md", "encoding.md",
)))
SCHEMAS = dict(zip(STAGES, (
    entity_schema, reference_schema, division_schema, unpacking_schema, encoding_schema,
)))
EXAMPLE_FILES = {
    "translation_entities": "examples_entities.json",
    "translation_references": "examples_references.json",
    "translation_division": "examples_division.json",
    "translation_unpacking": "examples_unpacking.json",
    "translation_encoding": "examples_encoding.json",
}


def passage_document(data: dict[str, Any], *, include_units: bool = False) -> str:
    """Keep each element's source, divided units and supplied trees adjacent."""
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
                unverified = [unit["id"] for unit in units
                              if unit["id"] in data.get("unresolved_source_units", [])]
                if unverified:
                    sections.append("Unverified source links for description IDs:\n"
                                    + json_block(unverified)
                                    + "\nUse the full element text above as source; these excerpts are unverified.")
                if "unpacking" in data:
                    sections.append("Supplied trees in this element:\n" + json_block({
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
        if data.get("unresolved_source_units"):
            snapshot["unresolved_source_units"] = data["unresolved_source_units"]
    if stage == "translation_encoding":
        snapshot.update(unpacking=data["unpacking"], pending_objects=list(data["pending_objects"]))
    return snapshot


def compile_stage(
    stage: str, data: dict[str, Any], *, style: str = "few-shot"
) -> CompiledPrompt:
    """Compile one task with its own explicit, principle-grouped demonstrations."""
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
        pairs, examples_hash, hashes = load_example_pairs(
            __package__, EXAMPLE_FILES[stage],
        )
        example_ids = [pair["id"] for pair in pairs]
        example_hashes = list(hashes.items())
        blocks.append(render_examples(pairs, lambda data: stage_input(stage, data)))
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
            + "_v" + PROMPT_VERSIONS[stage].split(".")[1]
        ),
    )
