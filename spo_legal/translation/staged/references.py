"""Validate a reference-annotated copy and render resolved passages in one pass."""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

from .contracts import issues, object_labels, record, require, string

REFERENCE = re.compile(
    r"<ref(?P<attributes>\s+[^<>]*?)>(?P<text>.*?)</ref>", re.DOTALL
)
ATTRIBUTE = re.compile(r'\s+(id|form)="([^"<>]*)"')
REFERENCE_MARKER = re.compile(r"</?ref\b")


def _attributes(text: str, path: str) -> dict[str, str]:
    attributes = {}
    matches = list(ATTRIBUTE.finditer(text))
    require(
        "".join(match.group(0) for match in matches) == text.rstrip(),
        "invalid_reference_attributes",
        path,
    )
    for match in matches:
        name, value = match.groups()
        require(name not in attributes, "duplicate_reference_attribute", path)
        attributes[name] = value
    require("id" in attributes, "missing_reference_id", path)
    require(
        attributes.get("form", "mention") in ("mention", "suffix"),
        "unknown_reference_form",
        path,
    )
    return attributes


def _word_character(character: str) -> bool:
    return character.isalnum() or character == "_"


def _render_passage(
    annotated: str, original: str, objects: dict[str, str], path: str
) -> tuple[str, list[dict[str, Any]]]:
    """Strip tags exactly, then render all references against the unchanged source."""
    copied = []
    mentions = []
    cursor = 0
    source_length = 0
    for match in REFERENCE.finditer(annotated):
        literal = annotated[cursor : match.start()]
        text = match.group("text")
        require(
            not REFERENCE_MARKER.search(literal)
            and not REFERENCE_MARKER.search(text),
            "nested_or_malformed_reference",
            path,
        )
        attributes = _attributes(match.group("attributes"), path)
        string(text, path)
        identifier = attributes["id"]
        require(identifier in objects, "unknown_referent", path)
        start = source_length + len(literal)
        end = start + len(text)
        mentions.append({
            "referent_id": identifier,
            "form": attributes.get("form", "mention"),
            "source_text": text,
            "start": start,
            "end": end,
        })
        copied.extend((literal, text))
        source_length = end
        cursor = match.end()
    tail = annotated[cursor:]
    require(not REFERENCE_MARKER.search(tail), "malformed_reference", path)
    copied.append(tail)
    require("".join(copied) == original, "annotated_source_changed", path)

    rendered = []
    cursor = 0
    resolved_length = 0
    for mention in mentions:
        start, end = mention["start"], mention["end"]
        if mention["form"] == "suffix":
            require(
                mention["source_text"].lower() in ("nya", "-nya")
                and start > 0
                and _word_character(original[start - 1]),
                "invalid_suffix_annotation",
                path,
            )
            replacement = " " + mention["referent_id"]
        else:
            require(
                (start == 0 or not _word_character(original[start - 1]))
                and (end == len(original) or not _word_character(original[end])),
                "reference_cuts_word",
                path,
            )
            replacement = mention["referent_id"]
        literal = original[cursor:start]
        resolved_start = resolved_length + len(literal)
        rendered.extend((literal, replacement))
        mention.update({
            "replacement": replacement,
            "resolved_start": resolved_start,
            "resolved_end": resolved_start + len(replacement),
        })
        resolved_length = mention["resolved_end"]
        cursor = end
    rendered.append(original[cursor:])
    return "".join(rendered), mentions


def resolve_references(
    output: Any, selected: dict[str, Any]
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Preserve passage membership/order and return resolved text with derived links."""
    record(output, {"objects", "passages"}, {"context", "issues"}, "$")
    object_labels(output["objects"])
    issues(output)
    resolved = {"objects": deepcopy(output["objects"]), **deepcopy(selected)}
    links = []
    for area in ("passages", "context"):
        if area == "context" and area not in output:
            continue
        annotated = output[area]
        require(isinstance(annotated, list), "expected_passages_array", f"$.{area}")
        require(
            len(annotated) == len(selected[area]),
            "changed_passage_count",
            f"$.{area}",
        )
        for index, (item, original) in enumerate(zip(annotated, selected[area])):
            path = f"$.{area}[{index}]"
            record(item, {"id", "text"}, set(), path)
            require(item["id"] == original["id"], "changed_passage_order_or_id", path)
            string(item["text"], path)
            text, mentions = _render_passage(
                item["text"], original["text"], output["objects"], path
            )
            resolved[area][index]["text"] = text
            for mention in mentions:
                links.append(
                    {"area": area, "passage_id": item["id"], **mention}
                )
    return resolved, links
