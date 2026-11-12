"""Source-free verbalizer compilation and fixture rendering."""

from __future__ import annotations

import json
from typing import Any

from spo_legal.prompts.common import CompiledPrompt, json_block, load_template
from spo_legal.representation.schema import core_sections, representation_version, semantic_core

VERBALIZER_PROMPT_VERSION = "0.7"


def verbalizer_input(representation: Any) -> dict[str, Any]:
    """Reject source/quotation extras before exposing a copy of the exact core."""
    return semantic_core(representation)


def compile_verbalizer(representation: Any) -> CompiledPrompt:
    """The verbalizer gets the core alone, without source or translator examples."""
    core = verbalizer_input(representation)
    instructions, template_hash = load_template(__package__, "verbalizer.md")
    return CompiledPrompt(
        instructions,
        "# Semantic core\n\n" + json_block(core) + "\n",
        VERBALIZER_PROMPT_VERSION,
        template_hash,
        schema_version=representation_version(core),
    )


def fixture_rendering(representation: Any) -> str:
    """Readable diagnostic notation, deliberately not a natural backtranslation."""
    core = semantic_core(representation)
    labels = core["objects"]

    def ref(value: Any) -> str:
        if isinstance(value, str):
            return f"{value} ({labels[value]})" if value in labels else value
        return json.dumps(value, ensure_ascii=False, allow_nan=False)

    lines = ["OFFLINE FIXTURE: deterministic SPO rendering; no model was called."]
    for section in core_sections(core):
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
