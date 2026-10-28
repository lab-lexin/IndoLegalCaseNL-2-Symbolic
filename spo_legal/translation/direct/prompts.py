"""Direct translator compiler and fixed synthetic demonstrations."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from ...errors import InputError
from ...packets import translator_input
from ...prompts.common import (
    PROMPT_STYLES,
    CompiledPrompt,
    digest,
    json_block,
    load_template,
    read_resource,
)
from ...representation.schema import (
    SECTION_SCHEMA_VERSION,
    parse_json,
    representation_version,
    semantic_core,
)

TRANSLATOR_PROMPT_VERSION = "0.10"
TRANSLATOR_SCHEMA_VERSION = SECTION_SCHEMA_VERSION


def load_examples() -> tuple[list[dict[str, Any]], str, dict[str, str]]:
    """Reject malformed fixed demonstrations rather than repairing them at runtime."""
    raw = read_resource(__package__, "examples.json")
    try:
        examples = parse_json(raw.decode("utf-8-sig"))
    except UnicodeError:
        raise InputError("invalid_examples_resource") from None
    if not isinstance(examples, list) or not examples:
        raise InputError("invalid_examples_resource")
    hashes: dict[str, str] = {}
    for example in examples:
        if not isinstance(example, dict) or set(example) != {"id", "input", "output"}:
            raise InputError("invalid_examples_resource")
        identifier = example["id"]
        if (
            not isinstance(identifier, str)
            or not identifier.strip()
            or identifier in hashes
        ):
            raise InputError("invalid_example_id")
        if translator_input(example["input"]) != example["input"]:
            raise InputError("invalid_example_input")
        semantic_core(example["output"])
        if representation_version(example["output"]) != TRANSLATOR_SCHEMA_VERSION:
            raise InputError("example_schema_version_mismatch")
        canonical = json.dumps(
            example,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        hashes[identifier] = digest(canonical)
    return examples, hashlib.sha256(raw).hexdigest(), hashes


def compile_translator(packet: Any, *, style: str = "few-shot") -> CompiledPrompt:
    """Compile a selected target packet, optionally preceded by fixed synthetic pairs."""
    if style not in PROMPT_STYLES:
        raise InputError("invalid_prompt_style")
    selected = translator_input(packet)
    instructions, template_hash = load_template(__package__, "translator.md")
    sections = []
    examples: list[dict[str, Any]] = []
    examples_hash = None
    hashes: dict[str, str] = {}
    if style == "few-shot":
        examples, examples_hash, hashes = load_examples()
        sections.append("# Synthetic demonstrations")
        for number, example in enumerate(examples, start=1):
            sections.append(
                f"## Example {number}: {example['id']}\n\n### Input\n\n"
                + json_block(example["input"])
                + "\n\n### Output\n\n"
                + json_block(example["output"])
            )
    sections.append("# Target packet\n\n" + json_block(selected))
    return CompiledPrompt(
        instructions,
        "\n\n".join(sections) + "\n",
        TRANSLATOR_PROMPT_VERSION,
        template_hash,
        style,
        tuple(example["id"] for example in examples),
        examples_hash,
        tuple(hashes.items()),
        schema_version=TRANSLATOR_SCHEMA_VERSION,
    )
