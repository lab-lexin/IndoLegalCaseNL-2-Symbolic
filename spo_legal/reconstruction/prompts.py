"""Source-free verbalizer compilation and fixture rendering."""

from __future__ import annotations

import json
from typing import Any

from spo_legal.prompts.common import CompiledPrompt, json_block, load_template
from spo_legal.representation.schema import (
    core_sections,
    representation_version,
    semantic_core,
)
from spo_legal.reconstruction.schema import RECONSTRUCTION_SCHEMA

VERBALIZER_PROMPT_VERSION = "0.12"


def verbalizer_input(representation: Any) -> dict[str, Any]:
    """Validate the core and expose reasoning records without section metadata."""
    core = semantic_core(representation)
    payload = {
        "objects": core["objects"],
        "reasoning": [
            {"element_id": section.get("id", "reasoning_1"),
             "statements": section["statements"], "groups": section["groups"]}
            for section in core_sections(core)
        ],
    }
    if "coreference_groups" in core:
        payload["coreference_groups"] = core["coreference_groups"]
    return payload


def compile_verbalizer(representation: Any) -> CompiledPrompt:
    """Compile SR-derived reasoning only; examples are fictional interpretation pairs."""
    core = semantic_core(representation)
    payload = verbalizer_input(core)
    instructions, template_hash = load_template(__package__, "verbalizer.md")
    return CompiledPrompt(
        instructions,
        "# Reasoning to reconstruct\n\n" + json_block(payload) + "\n",
        VERBALIZER_PROMPT_VERSION,
        template_hash,
        style="few-shot",
        schema_version=representation_version(core),
        response_schema=RECONSTRUCTION_SCHEMA,
        response_contract="element_sentences_v1",
    )


def fixture_rendering(representation: Any, *, section_id: str | None = None) -> str:
    """Readable diagnostic notation, deliberately not a natural backtranslation."""
    core = semantic_core(representation)
    labels = core["objects"]

    def ref(value: Any) -> str:
        if isinstance(value, str):
            return f"{value} ({labels[value]})" if value in labels else value
        return json.dumps(value, ensure_ascii=False, allow_nan=False)

    lines = ["OFFLINE FIXTURE: deterministic SPO rendering; no model was called."]
    for identifier, members in core.get("coreference_groups", {}).items():
        lines.append(f"IDENTITY {identifier}: " + " = ".join(ref(member) for member in members))
    for section in core_sections(core):
        if section_id is not None and section.get("id", "reasoning_1") != section_id:
            continue
        if "heading" in section:
            lines.extend(("", section["heading"]))
        for record in section["statements"]:
            subject, relation, target = record["spo"]
            lines.append(
                f"{record['id']}: {ref(subject)} --{relation}--> {ref(target)}"
            )
        for record in section["groups"]:
            lines.append(
                f"{record['id']}: {record['operator']}({', '.join(record['members'])})"
            )
    return "\n".join(lines) + "\n"
