"""Carry prepared article/element membership without changing passage wording.

Translation, evaluation, SFT preparation and data screening all read the same
fixed sections from here. Membership checks live in ``checks/inputs/prepared.py``.
"""

from __future__ import annotations

from typing import Any

from spo_legal.checks.inputs.prepared import checked_analyses, require_unique_sections
from spo_legal.inputs.packets import translator_input


def select_prepared_input(packet: dict[str, Any]) -> dict[str, Any]:
    """Project the prepared hierarchy alongside the unchanged passage/context text."""
    selected = translator_input(packet)
    normalized = checked_analyses(packet, selected)
    # Translation targets already carry their article/element membership. External
    # context stays in the original packet for inspection, outside model inputs.
    selected["context"] = []
    for analysis in normalized:
        analysis["context_ids"] = []
    selected["analyses"] = normalized
    require_unique_sections(section_layout(selected))
    return selected


def section_layout(selected: dict[str, Any]) -> list[dict[str, Any]]:
    """Derive fixed sections in source order, retaining text outside element blocks."""
    result = []
    for analysis in selected["analyses"]:
        label = " jo. ".join(analysis["articles"]) or "Uraian pertimbangan"
        if analysis["charge"]:
            label += " / " + analysis["charge"]
        by_passage = {
            passage_id: element
            for element in analysis["elements"]
            for passage_id in element["passage_ids"]
        }
        previous_element = None
        shared_number = 0
        current = None
        for passage_id in analysis["passage_ids"]:
            element = by_passage.get(passage_id)
            if current is None or element is not previous_element:
                if element is None:
                    shared_number += 1
                    identifier = f"{analysis['id']}_shared_{shared_number}"
                    heading = "Uraian bersama " + str(shared_number)
                else:
                    identifier = element["id"]
                    heading = element["heading"] or "Uraian unsur"
                current = {
                    "id": identifier,
                    "heading": label + " / " + heading,
                    "passage_ids": [],
                }
                result.append(current)
            current["passage_ids"].append(passage_id)
            previous_element = element
    return result


def model_input(selected: dict[str, Any]) -> dict[str, Any]:
    """Present the same fixed article/element sections to both single-call variants."""
    passages = {item["id"]: item for item in selected["passages"]}
    return {"sections": [
        {"id": section["id"], "heading": section["heading"],
         "passages": [dict(passages[key]) for key in section["passage_ids"]]}
        for section in section_layout(selected)
    ]}
