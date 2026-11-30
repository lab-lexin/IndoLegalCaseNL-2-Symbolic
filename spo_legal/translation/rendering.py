"""What one staged call sees: its saved ``input.json`` view and its prompt input text.

Each step declares how far along the handoff it reads:

| ``reads`` | Contents |
| --- | --- |
| ``SOURCE`` | Prepared passages and analyses only (Entities, Entities+References) |
| ``RESOLVED`` | Also the entity inventory and carried issues (References, Division) |
| ``DIVIDED`` | Also the description units beside each element (all unpacking, Labels) |

A step may add its own extra fields (e.g. Labels adds the pending IDs).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from spo_legal.inputs.prepared import section_layout
from spo_legal.prompts.common import json_block

SOURCE, RESOLVED, DIVIDED = "source", "resolved", "divided"


def passage_document(data: dict[str, Any], *, include_units: bool = False) -> str:
    """Keep each element's source, divided units and supplied trees adjacent."""
    def display(identifier: str, text: str) -> str:
        return f"[{identifier}]\n{text}"

    sections = ["SELECTED REASONING"]
    passages = {item["id"]: item["text"] for item in data["passages"]}
    layout = {item["id"]: item for item in section_layout(data)}
    divided = (
        {item["id"]: item for item in data["division"]["sections"]}
        if include_units else {}
    )
    for analysis in data["analyses"]:
        sections.append(
            f"ANALYSIS {analysis['id']}\n"
            + "Articles: " + (" jo. ".join(analysis["articles"]) or "Not supplied")
            + "\nCharge: " + (analysis["charge"] or "Not supplied")
        )
        members = set(analysis["passage_ids"])
        for section in layout.values():
            if not members.intersection(section["passage_ids"]):
                continue
            sections.append(
                f"SECTION {section['id']}\nContainer heading: {section['heading']}"
            )
            for identifier in section["passage_ids"]:
                sections.append(display(identifier, passages[identifier]))
            if include_units:
                units = divided[section["id"]]["units"]
                sections.append("Description units in this element:\n" + json_block([
                    {key: unit[key] for key in ("id", "description", "source_fragments")}
                    for unit in units
                ]))
                unverified = [unit["id"] for unit in units
                              if unit["id"] in data.get("unresolved_source_units", [])]
                if unverified:
                    sections.append("Unverified source links for description IDs:\n"
                                    + json_block(unverified)
                                    + "\nUse the full element text above as source; these excerpts are unverified.")
                if "unpacking" in data:
                    sections.append("Supplied trees in this element:\n" + json_block({
                        unit["id"]: data["unpacking"]["trees"][unit["id"]] for unit in units
                    }))
    return "\n\n".join(sections)


def input_text(
    reads: str, data: dict[str, Any], extra: Callable[[dict], str] | None = None,
) -> str:
    """The prompt's input block, used for both demonstrations and the actual input."""
    if reads == SOURCE:
        return passage_document(data)
    result = (
        "## Entity inventory\n\n"
        + json_block(data["referents"])
        + "\n\n## Selected text\n\n" + passage_document(
            data, include_units=reads == DIVIDED,
        )
        + "\n\n## Unresolved issues\n\n" + json_block(data.get("issues", []))
    )
    return result + extra(data) if extra is not None else result


def input_snapshot(
    reads: str, data: dict[str, Any], extra: Callable[[dict], dict] | None = None,
) -> dict[str, Any]:
    """Save only a call's structured inputs, not the accumulated runner state."""
    snapshot = {
        "passages": data["passages"],
        "analyses": [{key: analysis[key] for key in (
            "id", "articles", "charge", "passage_ids", "elements",
        )} for analysis in data["analyses"]],
    }
    if reads != SOURCE:
        snapshot.update(referents=data["referents"], issues=data.get("issues", []))
    if reads == DIVIDED:
        snapshot["division"] = data["division"]
        if data.get("unresolved_source_units"):
            snapshot["unresolved_source_units"] = data["unresolved_source_units"]
    if extra is not None:
        snapshot.update(extra(data))
    return snapshot
