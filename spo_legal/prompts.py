"""Compile packaged instructions and data while preserving each input boundary."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from importlib import resources
from typing import Any

from .corrections import (
    REFERENCE_EDIT_FORMAT,
    reference_edit_schema,
    reference_edit_scope,
)
from .schema import (
    LEGACY_SCHEMA_VERSION,
    SECTION_SCHEMA_VERSION,
    InputError,
    core_records,
    core_sections,
    parse_json,
    representation_version,
    semantic_core,
)

TRANSLATOR_PROMPT_VERSION = "0.8"
VERBALIZER_PROMPT_VERSION = "0.5"
REFERENCE_CORRECTION_PROMPT_VERSION = "0.7"
TRANSLATOR_SCHEMA_VERSION = SECTION_SCHEMA_VERSION
PROMPT_STYLES = ("zero-shot", "few-shot")


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _resource_bytes(name: str) -> bytes:
    try:
        return (
            resources.files("spo_legal").joinpath("prompt_templates", name).read_bytes()
        )
    except (OSError, ModuleNotFoundError):
        raise InputError("prompt_resource_unavailable") from None


def load_template(stage: str) -> tuple[str, str]:
    """Read the installed Markdown resource and return its text and byte hash."""
    if stage not in ("translator", "verbalizer", "reference_correction"):
        raise InputError("unknown_prompt_stage")
    raw = _resource_bytes(stage + ".md")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeError:
        raise InputError("invalid_prompt_resource") from None
    if not text.strip():
        raise InputError("empty_prompt_resource")
    return text, hashlib.sha256(raw).hexdigest()


def translator_input(packet: Any) -> dict[str, Any]:
    """Select only passage/context IDs and text, retaining explicit conclusions."""
    if not isinstance(packet, dict):
        raise InputError("invalid_packet")

    def select(items: Any, required: bool) -> list[dict[str, str]]:
        if not isinstance(items, list) or (required and not items):
            raise InputError("invalid_packet_passages")
        result = []
        seen: set[str] = set()
        for item in items:
            if not isinstance(item, dict):
                raise InputError("invalid_packet_passages")
            identifier, text = item.get("id"), item.get("text")
            if (
                not isinstance(identifier, str)
                or not identifier.strip()
                or identifier in seen
            ):
                raise InputError("invalid_packet_passage_id")
            if not isinstance(text, str) or not text.strip():
                raise InputError("invalid_packet_passage_text")
            seen.add(identifier)
            result.append({"id": identifier, "text": text})
        return result

    return {
        "passages": select(packet.get("passages"), True),
        "context": select(packet.get("context", []), False),
    }


def load_examples() -> tuple[list[dict[str, Any]], str, dict[str, str]]:
    """Reject malformed fixed demonstrations rather than repairing them at runtime."""
    raw = _resource_bytes("examples.json")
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
        hashes[identifier] = _digest(canonical)
    return examples, hashlib.sha256(raw).hexdigest(), hashes


def _json_block(data: Any) -> str:
    return (
        "```json\n"
        + json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
        + "\n```"
    )


@dataclass(frozen=True)
class CompiledPrompt:
    """System instructions and user data sent as distinct Gemini request fields."""

    instructions: str
    user_payload: str
    version: str
    template_sha256: str
    style: str | None = None
    example_ids: tuple[str, ...] = ()
    examples_sha256: str | None = None
    example_hashes: tuple[tuple[str, str], ...] = ()
    schema_version: str | None = None
    response_schema: dict[str, Any] | None = None
    response_contract: str | None = None

    def readable(self) -> str:
        """Human inspection artifact; the API receives the two fields separately."""
        return (
            "# System instructions\n\n"
            + self.instructions.rstrip()
            + "\n\n# User payload\n\n"
            + self.user_payload
        )

    def metadata(self) -> dict[str, Any]:
        metadata = {
            "version": self.version,
            "schema_version": self.schema_version,
            "sha256": _digest(self.readable()),
            "system_sha256": _digest(self.instructions),
            "user_sha256": _digest(self.user_payload),
            "template_sha256": self.template_sha256,
            "prompt_style": self.style,
            "example_ids": list(self.example_ids),
            "examples_sha256": self.examples_sha256,
            "example_hashes": dict(self.example_hashes),
        }
        if self.response_contract is not None:
            metadata["response_contract"] = self.response_contract
        return metadata


def compile_translator(packet: Any, *, style: str = "few-shot") -> CompiledPrompt:
    """Compile a selected target packet, optionally preceded by fixed synthetic pairs."""
    if style not in PROMPT_STYLES:
        raise InputError("invalid_prompt_style")
    selected = translator_input(packet)
    instructions, template_hash = load_template("translator")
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
                + _json_block(example["input"])
                + "\n\n### Output\n\n"
                + _json_block(example["output"])
            )
    sections.append("# Target packet\n\n" + _json_block(selected))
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


def compile_reference_correction(
    packet: Any, original_raw: str, report: dict[str, Any]
) -> CompiledPrompt:
    """Request restricted edits against the current SR and freshly computed errors."""
    selected = translator_input(packet)
    current = parse_json(original_raw)
    version = representation_version(current)
    if version not in (LEGACY_SCHEMA_VERSION, SECTION_SCHEMA_VERSION):
        raise InputError("invalid_representation")
    inventory = {
        "schema_version": version,
        "objects": current.get("objects", {}),
        "statement_ids": [item["id"] for item in core_records(current, "statements")],
        "group_ids": [item["id"] for item in core_records(current, "groups")],
        "editable_statement_or_group_ids": sorted(
            {error["record_id"] for error in report["errors"] if "record_id" in error}
        ),
        **reference_edit_scope(current, report),
    }
    if version == SECTION_SCHEMA_VERSION:
        inventory["sections"] = [
            {
                "id": section["id"],
                "heading": section["heading"],
                "statement_ids": [item["id"] for item in section["statements"]],
                "group_ids": [item["id"] for item in section["groups"]],
            }
            for section in core_sections(current)
        ]
    # Edits target the current core's format, independent of translation defaults.
    instructions, template_hash = load_template("reference_correction")
    payload = (
        "# Selected source packet\n\n"
        + _json_block(selected)
        + "\n\n# Current representation (data)\n\n"
        + _json_block(current)
        + "\n\n# Declared IDs and editable records\n\n"
        + _json_block(inventory)
        + "\n\n# Local validation errors\n\n"
        + _json_block(report["errors"])
        + "\n"
    )
    return CompiledPrompt(
        instructions,
        payload,
        REFERENCE_CORRECTION_PROMPT_VERSION,
        template_hash,
        schema_version=version,
        response_schema=reference_edit_schema(),
        response_contract=REFERENCE_EDIT_FORMAT,
    )


def verbalizer_input(representation: Any) -> dict[str, Any]:
    """Reject source/quotation extras before exposing a copy of the exact core."""
    return semantic_core(representation)


def compile_verbalizer(representation: Any) -> CompiledPrompt:
    """The verbalizer gets the core alone, without source or translator examples."""
    core = verbalizer_input(representation)
    instructions, template_hash = load_template("verbalizer")
    return CompiledPrompt(
        instructions,
        "# Semantic core\n\n" + _json_block(core) + "\n",
        VERBALIZER_PROMPT_VERSION,
        template_hash,
        schema_version=representation_version(core),
    )


def prompt_text(instructions: str, data: Any) -> str:
    """Compatibility helper for readable inspection; never used as an API role."""
    return (
        "# System instructions\n\n"
        + instructions.rstrip()
        + "\n\n# User payload\n\n"
        + _json_block(data)
        + "\n"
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
