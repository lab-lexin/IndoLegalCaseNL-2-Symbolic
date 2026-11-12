"""Exact element boundaries and numbered text units; never infer prose alignment."""

from __future__ import annotations

from spo_legal.errors import InputError
from spo_legal.translation.shared.prepared import select_prepared_input, section_layout


def _units(value: object, *, empty: bool = False) -> bool:
    if not isinstance(value, list) or (not value and not empty):
        return False
    seen = set()
    for item in value:
        if not isinstance(item, dict) or set(item) != {"id", "text"}:
            return False
        if any(not isinstance(item[key], str) or not item[key].strip() for key in item):
            return False
        if item["id"] in seen:
            return False
        seen.add(item["id"])
    return True


def validate_pairs(pairs: object) -> list[dict]:
    """Accept explicit pairs only; each pair declares exactly one comparison scope."""
    if not isinstance(pairs, list) or not pairs:
        raise InputError("element_pairs_required")
    seen = set()
    for pair in pairs:
        if not isinstance(pair, dict) or set(pair) != {
            "element_id", "source_passages", "candidate_sentences",
        }:
            raise InputError("invalid_element_pair")
        identifier = pair["element_id"]
        if not isinstance(identifier, str) or not identifier.strip() or identifier in seen:
            raise InputError("invalid_or_duplicate_element_id")
        seen.add(identifier)
        if not _units(pair["source_passages"]) or not _units(pair["candidate_sentences"], empty=True):
            raise InputError("invalid_or_duplicate_text_unit")
    return pairs


def source_elements(packet: dict, representation: dict | None = None) -> list[dict]:
    """Reuse prepared membership, including separate shared blocks; retain exact text."""
    selected = select_prepared_input(packet)
    sections = section_layout(selected)
    if representation is not None and [item["id"] for item in sections] != [
        item.get("id") for item in representation.get("sections", [])
    ]:
        raise InputError("evaluation_source_sr_element_mismatch")
    passages = {item["id"]: item for item in selected["passages"]}
    return [
        {"element_id": section["id"],
         "source_passages": [dict(passages[key]) for key in section["passage_ids"]]}
        for section in sections
    ]


def align_reconstruction(sources: list[dict], reconstruction: dict) -> list[dict]:
    """Join by exact ordered IDs, never by headings, paragraph positions or similarity."""
    blocks = reconstruction.get("blocks") if isinstance(reconstruction, dict) else None
    if not isinstance(blocks, list) or [item.get("element_id") for item in blocks if isinstance(item, dict)] != [
        item["element_id"] for item in sources
    ] or len(blocks) != len(sources):
        raise InputError("evaluation_reconstruction_element_mismatch")
    return validate_pairs([
        {**source, "candidate_sentences": block.get("sentences")}
        for source, block in zip(sources, blocks)
    ])
