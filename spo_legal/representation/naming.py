"""Deterministic identifiers for an already structurally valid section-based SR."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from .schema import SECTION_SCHEMA_VERSION, validate


def canonicalize_ids(
    core: dict[str, Any], event_ids: set[str]
) -> tuple[dict[str, Any], dict[str, str]]:
    """Rename identities, never labels/predicates or undeclared references.

    Record order follows the supplied source-ordered containers. Objects follow first
    graph use; unused declarations follow dictionary order. Invalid candidates retain
    their original IDs so renaming cannot accidentally turn a missing ID into a match.
    """
    if not validate(core, expected_version=SECTION_SCHEMA_VERSION)["valid"]:
        return core, {}

    result = deepcopy(core)
    identifiers: dict[str, str] = {}
    counters = {"o": 0, "e": 0, "s": 0, "g": 0}
    reserved = {section["id"] for section in core["sections"]}

    def assign(identifier: str, prefix: str) -> None:
        if identifier not in identifiers:
            counters[prefix] += 1
            while f"{prefix}{counters[prefix]}" in reserved:
                counters[prefix] += 1
            identifiers[identifier] = f"{prefix}{counters[prefix]}"

    for section in core["sections"]:
        for item in section["statements"]:
            assign(item["id"], "s")
            for endpoint in (item["spo"][0], item["spo"][2]):
                if isinstance(endpoint, str) and endpoint in core["objects"]:
                    assign(endpoint, "e" if endpoint in event_ids else "o")
        for item in section["groups"]:
            assign(item["id"], "g")
    for identifier in core["objects"]:
        assign(identifier, "e" if identifier in event_ids else "o")

    result["objects"] = {
        identifiers[key]: core["objects"][key]
        for key in identifiers if key in core["objects"]
    }
    for section in result["sections"]:
        for item in section["statements"]:
            item["id"] = identifiers[item["id"]]
            for index in (0, 2):
                endpoint = item["spo"][index]
                if isinstance(endpoint, str):
                    item["spo"][index] = identifiers[endpoint]
        for item in section["groups"]:
            item["id"] = identifiers[item["id"]]
            item["members"] = [identifiers[member] for member in item["members"]]
    return result, identifiers
