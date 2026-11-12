"""Carry prepared article/element membership without changing passage wording."""

from __future__ import annotations

from typing import Any

from spo_legal.packets import translator_input
from spo_legal.translation.checks.structure import require, string


def _ids(value: Any, allowed: set[str], path: str) -> list[str]:
    require(isinstance(value, list), "invalid_scope_membership", path)
    for identifier in value:
        string(identifier, path)
        require(identifier in allowed, "unknown_scope_passage", path)
    require(len(value) == len(set(value)), "duplicate_scope_passage", path)
    return list(value)


def select_prepared_input(packet: dict[str, Any]) -> dict[str, Any]:
    """Project the prepared hierarchy alongside the unchanged passage/context text."""
    selected = translator_input(packet)
    analyses = packet.get("analyses")
    require(
        isinstance(analyses, list) and bool(analyses),
        "missing_analysis_structure",
        "$.analyses",
    )
    passage_ids = [item["id"] for item in selected["passages"]]
    context_ids = {item["id"] for item in selected["context"]}
    normalized = []
    identifiers: set[str] = set()
    covered = []
    for index, analysis in enumerate(analyses):
        path = f"$.analyses[{index}]"
        require(isinstance(analysis, dict), "invalid_analysis", path)
        identifier = analysis.get("id")
        string(identifier, path)
        require(identifier not in identifiers, "duplicate_scope_id", path)
        identifiers.add(identifier)
        articles = analysis.get("articles")
        require(isinstance(articles, list), "invalid_article_labels", path)
        for article in articles:
            string(article, path)
        charge = analysis.get("charge")
        if charge is not None:
            string(charge, path)
        members = _ids(analysis.get("passage_ids"), set(passage_ids), path)
        covered.extend(members)
        elements = analysis.get("elements")
        require(isinstance(elements, list), "invalid_elements", path)
        prepared_elements = []
        previous_end = -1
        for element in elements:
            require(isinstance(element, dict), "invalid_element", path)
            element_id = element.get("id")
            string(element_id, path)
            require(element_id not in identifiers, "duplicate_scope_id", path)
            identifiers.add(element_id)
            heading = element.get("heading")
            string(heading, path, empty=True)
            inside = _ids(element.get("passage_ids"), set(members), path)
            require(bool(inside), "empty_element_scope", path)
            positions = [members.index(item) for item in inside]
            require(
                positions == list(range(positions[0], positions[-1] + 1))
                and positions[0] > previous_end,
                "unordered_or_overlapping_elements",
                path,
            )
            previous_end = positions[-1]
            prepared_elements.append({
                "id": element_id, "heading": heading, "passage_ids": inside,
            })
        normalized.append({
            "id": identifier,
            "articles": list(articles),
            "charge": charge,
            "passage_ids": members,
            "context_ids": _ids(analysis.get("context_ids", []), context_ids, path),
            "elements": prepared_elements,
        })
    require(covered == passage_ids, "incomplete_or_unordered_analysis_membership")
    # Translation targets already carry their article/element membership. External
    # context stays in the original packet for inspection, outside model inputs.
    selected["context"] = []
    for analysis in normalized:
        analysis["context_ids"] = []
    selected["analyses"] = normalized
    # Also check generated shared-section IDs against supplied element IDs.
    layout = section_layout(selected)
    require(
        len({item["id"] for item in layout}) == len(layout),
        "duplicate_scope_id",
    )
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


def section_errors(value: Any, selected: dict[str, Any]) -> list[dict]:
    """Check fixed SR containers; the shared SR validator checks malformed shapes."""
    if not isinstance(value, dict) or not isinstance(value.get("sections"), list):
        return []
    expected = section_layout(selected)
    sections = value["sections"]
    errors = []
    if len(sections) != len(expected):
        errors.append({"path": "$.sections", "code": "changed_section_count",
                       "expected": len(expected), "actual": len(sections)})
    for index, (section, fixed) in enumerate(zip(sections, expected)):
        if not isinstance(section, dict):
            continue
        for field in ("id", "heading"):
            if section.get(field) != fixed[field]:
                errors.append({"path": f"$.sections[{index}].{field}",
                               "code": "changed_prepared_section_" + field,
                               "expected": fixed[field], "actual": section.get(field)})
    return errors
