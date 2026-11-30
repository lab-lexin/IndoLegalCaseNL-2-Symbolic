"""Judge inputs: explicit element pairs with exact, uniquely numbered text units.

Source and reconstruction are joined by exact ordered element IDs only, never by
headings, paragraph positions or similarity.
"""

from __future__ import annotations

from spo_legal.errors import InputError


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


PAIR_FIELDS = {"element_id", "source_passages", "candidate_sentences"}


def validate_pairs(pairs: object) -> list[dict]:
    """Accept explicit pairs only; each pair declares exactly one comparison scope.

    Optional ``heading_passage_ids`` names source passages that are only the
    element's heading line; judges may leave them out of the comparison.
    """
    if not isinstance(pairs, list) or not pairs:
        raise InputError("element_pairs_required")
    seen = set()
    for pair in pairs:
        if not isinstance(pair, dict) or not (
            PAIR_FIELDS <= set(pair) <= PAIR_FIELDS | {"heading_passage_ids"}
        ):
            raise InputError("invalid_element_pair")
        identifier = pair["element_id"]
        if not isinstance(identifier, str) or not identifier.strip() or identifier in seen:
            raise InputError("invalid_or_duplicate_element_id")
        seen.add(identifier)
        if not _units(pair["source_passages"]) or not _units(pair["candidate_sentences"], empty=True):
            raise InputError("invalid_or_duplicate_text_unit")
        if "heading_passage_ids" in pair:
            _require_headings(pair)
    return pairs


def _require_headings(pair: dict) -> None:
    """Headings must be distinct existing passages, and some reasoning must remain."""
    headings = pair["heading_passage_ids"]
    passage_ids = [item["id"] for item in pair["source_passages"]]
    if (not isinstance(headings, list)
            or any(not isinstance(item, str) or item not in passage_ids for item in headings)
            or len(set(headings)) != len(headings)
            or len(headings) >= len(passage_ids)):
        raise InputError("invalid_heading_passage_ids")


def require_matching_sections(sections: list[dict], representation: dict) -> None:
    """The SR must keep the packet's prepared element sections, in order."""
    if [item["id"] for item in sections] != [
        item.get("id") for item in representation.get("sections", [])
    ]:
        raise InputError("evaluation_source_sr_element_mismatch")


def require_aligned_blocks(sources: list[dict], reconstruction: dict) -> list:
    """The reconstruction must have one block per source element, in the same order."""
    blocks = reconstruction.get("blocks") if isinstance(reconstruction, dict) else None
    if not isinstance(blocks, list) or [item.get("element_id") for item in blocks if isinstance(item, dict)] != [
        item["element_id"] for item in sources
    ] or len(blocks) != len(sources):
        raise InputError("evaluation_reconstruction_element_mismatch")
    return blocks
