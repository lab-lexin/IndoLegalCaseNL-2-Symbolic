"""Prepared article/element membership: IDs, passage membership, order and overlap."""

from __future__ import annotations

from typing import Any

from spo_legal.checks.fields import string
from spo_legal.checks.policy import require


def _ids(value: Any, allowed: set[str], path: str) -> list[str]:
    require(isinstance(value, list), "invalid_scope_membership", path)
    for identifier in value:
        string(identifier, path)
        require(identifier in allowed, "unknown_scope_passage", path)
    require(len(value) == len(set(value)), "duplicate_scope_passage", path)
    return list(value)


def checked_analyses(packet: dict[str, Any], selected: dict[str, Any]) -> list[dict]:
    """Check every analysis and element block; return them in normalized form."""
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
    return normalized


def require_unique_sections(layout: list[dict]) -> None:
    """Generated shared-section IDs must not collide with supplied element IDs."""
    require(
        len({item["id"] for item in layout}) == len(layout),
        "duplicate_scope_id",
    )
