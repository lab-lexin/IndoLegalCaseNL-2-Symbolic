"""A reconstruction retains element ownership and model-supplied sentence boundaries."""

from __future__ import annotations

from spo_legal.errors import InputError
from spo_legal.representation.schema import parse_json


RECONSTRUCTION_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["blocks"],
    "properties": {"blocks": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["element_id", "sentences"],
        "properties": {"element_id": {"type": "string"},
                       "sentences": {"type": "array", "items": {"type": "string"}}},
    }}},
}


def parse_reconstruction(raw: str, expected_ids: list[str]) -> tuple[dict | None, dict]:
    """Check exact ordered ownership, not linguistic sentence quality or fidelity."""
    try:
        value = parse_json(raw)
    except InputError:
        return None, {"valid": False, "errors": ["invalid_reconstruction_json"], "meaning_assessed": False}
    errors = []
    blocks = value.get("blocks") if isinstance(value, dict) and set(value) == {"blocks"} else None
    if not isinstance(blocks, list):
        errors.append("invalid_reconstruction_blocks")
    else:
        ids = []
        for index, block in enumerate(blocks):
            if not isinstance(block, dict) or set(block) != {"element_id", "sentences"}:
                errors.append(f"blocks[{index}]:invalid_fields")
                continue
            ids.append(block["element_id"])
            sentences = block["sentences"]
            if not isinstance(sentences, list) or any(
                not isinstance(text, str) or not text.strip() for text in sentences
            ):
                errors.append(f"blocks[{index}]:invalid_sentences")
        if ids != expected_ids:
            errors.append("changed_reconstruction_element_ids_or_order")
    report = {"valid": not errors, "errors": errors, "meaning_assessed": False,
              "sentence_boundaries": "model_supplied_not_linguistically_verified"}
    if errors:
        return None, report
    return {"blocks": [
        {"element_id": block["element_id"], "sentences": [
            {"id": f"r{index + 1:04d}", "text": text}
            for index, text in enumerate(block["sentences"])
        ]} for block in blocks
    ]}, report
