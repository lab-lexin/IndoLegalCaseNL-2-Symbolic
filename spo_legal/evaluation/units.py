"""Exact element boundaries and numbered text units for the judge; never infer alignment.

Pair and alignment checks live in ``checks/evaluation/pairs.py``.
"""

from __future__ import annotations

import re

from spo_legal.checks.evaluation.pairs import (
    require_aligned_blocks,
    require_matching_sections,
    validate_pairs,
)
from spo_legal.inputs.prepared import section_layout, select_prepared_input

# The corpus text has no punctuation while packet headings keep it
# ("bersama-sama" vs "bersama sama", "Ad 2 - ..."), so punctuation is ignored too.
HEADING_MATCH = "first_passage_equals_heading_ignoring_case_space_punctuation"


def _comparable(text: str) -> str:
    return " ".join(re.sub(r"[^\w]+", " ", text.casefold()).split())


def heading_passage_ids(packet: dict) -> dict[str, list[str]]:
    """Map element ID -> its heading passage, using the packet's recorded heading.

    Only an element's FIRST passage can be its heading, and only when its text
    equals the prepared heading ignoring letter case, whitespace and punctuation.
    Nothing is inferred from wording such as "ad" or "unsur"; shared blocks have
    no heading.
    """
    selected = select_prepared_input(packet)
    texts = {item["id"]: item["text"] for item in selected["passages"]}
    result = {}
    for analysis in selected["analyses"]:
        for element in analysis["elements"]:
            heading, ids = element.get("heading"), element["passage_ids"]
            if (isinstance(heading, str) and heading.strip() and len(ids) > 1
                    and _comparable(texts[ids[0]]) == _comparable(heading)):
                result[element["id"]] = [ids[0]]
    return result


def source_elements(packet: dict, representation: dict | None = None) -> list[dict]:
    """Reuse prepared membership, including separate shared blocks; retain exact text."""
    selected = select_prepared_input(packet)
    sections = section_layout(selected)
    if representation is not None:
        require_matching_sections(sections, representation)
    passages = {item["id"]: item for item in selected["passages"]}
    headings = heading_passage_ids(packet)
    elements = []
    for section in sections:
        element = {"element_id": section["id"],
                   "source_passages": [dict(passages[key]) for key in section["passage_ids"]]}
        if section["id"] in headings:
            element["heading_passage_ids"] = headings[section["id"]]
        elements.append(element)
    return elements


def attach_headings(pairs: list[dict], packet: dict) -> list[str]:
    """Add packet headings to saved pairs that predate the field; return the IDs added.

    A heading is attached only when the pair holds the same passage with the same
    text as the packet, so a mismatched packet cannot exclude anything.
    """
    texts = {item["id"]: item["text"] for item in select_prepared_input(packet)["passages"]}
    headings, added = heading_passage_ids(packet), []
    for pair in pairs:
        ids = headings.get(pair["element_id"])
        if "heading_passage_ids" in pair or not ids:
            continue
        own = {item["id"]: item["text"] for item in pair["source_passages"]}
        if all(own.get(key) == texts.get(key) for key in ids) and pair["source_passages"][0]["id"] == ids[0]:
            pair["heading_passage_ids"] = list(ids)
            added.extend(ids)
    return added


def align_reconstruction(sources: list[dict], reconstruction: dict) -> list[dict]:
    """Join by exact ordered IDs, never by headings, paragraph positions or similarity."""
    blocks = require_aligned_blocks(sources, reconstruction)
    return validate_pairs([
        {**source, "candidate_sentences": block.get("sentences")}
        for source, block in zip(sources, blocks)
    ])
