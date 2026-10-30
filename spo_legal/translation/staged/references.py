"""Validate a reference-annotated copy and render resolved passages in one pass."""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

from .contracts import issues, locate, record, require, string

REFERENCE = re.compile(
    r"<ref(?P<attributes>\s+[^<>]*?)>(?P<text>.*?)</ref>", re.DOTALL
)
ATTRIBUTE = re.compile(r'\s+(id|form)="([^"<>]*)"')
REFERENCE_MARKER = re.compile(r"</?ref\b")
REFERENT_ID = re.compile(r"r[1-9][0-9]*\Z")


def _registry(value: Any) -> None:
    """Referents track source identity, not the final inventory of graph objects."""
    require(isinstance(value, dict), "expected_referent_dictionary", "$.referents")
    for identifier, referent in value.items():
        path = f"$.referents.{identifier}"
        string(identifier, path)
        require(bool(REFERENT_ID.fullmatch(identifier)), "invalid_referent_id", path)
        record(referent, {"kind", "label"}, {"antecedents"}, path)
        require(
            referent["kind"] in ("entity", "event", "claim"),
            "unknown_referent_kind", path,
        )
        string(referent["label"], path)
        antecedents = referent.get("antecedents", [])
        require(isinstance(antecedents, list), "expected_antecedents_array", path)
        if referent["kind"] != "entity":
            require(bool(antecedents), "abstract_referent_without_antecedent", path)


def _resolved_boundary(position: int, mentions: list[dict[str, Any]], path: str) -> int:
    """Translate a checked source boundary without cutting a substituted mention."""
    delta = 0
    for mention in mentions:
        require(
            not mention["start"] < position < mention["end"],
            "antecedent_cuts_reference", path,
        )
        if mention["end"] <= position:
            delta += len(mention["replacement"]) - (mention["end"] - mention["start"])
    return position + delta


def _resolve_antecedents(
    registry: dict[str, Any], selected: dict[str, Any], resolved: dict[str, Any],
    links: list[dict[str, Any]], identifiers: dict[str, str],
) -> None:
    """Keep abstract antecedents inspectable in the resolved downstream text."""
    originals = {
        (area, item["id"]): item["text"]
        for area in ("passages", "context") for item in selected[area]
    }
    rendered = {
        (area, item["id"]): item["text"]
        for area in ("passages", "context") for item in resolved[area]
    }
    for identifier, referent in registry.items():
        fragments = []
        for index, fragment in enumerate(referent.get("antecedents", [])):
            path = f"$.referents.{identifier}.antecedents[{index}]"
            record(fragment, {"passage_id", "text"}, {"area", "occurrence"}, path)
            area = fragment.get("area", "passages")
            string(fragment["passage_id"], path)
            require(area in ("passages", "context"), "unknown_antecedent_area", path)
            key = (area, fragment["passage_id"])
            require(key in originals, "unknown_antecedent_passage", path)
            start, end = locate(
                originals[key], fragment["text"], fragment.get("occurrence", 1), path
            )
            mentions = [
                item for item in links if (item["area"], item["passage_id"]) == key
            ]
            if referent["kind"] != "entity":
                # Keep the described clause available for subsequent decomposition.
                require(
                    not any(
                        item["start"] <= start and end <= item["end"]
                        for item in mentions
                    ),
                    "abstract_antecedent_replaced_as_mention", path,
                )
            resolved_start = _resolved_boundary(start, mentions, path)
            resolved_end = _resolved_boundary(end, mentions, path)
            fragments.append({
                "area": area, "passage_id": key[1],
                "text": rendered[key][resolved_start:resolved_end],
                "start": resolved_start, "end": resolved_end,
                "source_start": start, "source_end": end,
            })
        if fragments:
            resolved["referents"][identifiers[identifier]]["antecedents"] = fragments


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
    annotated: str, original: str, referents: dict[str, Any], path: str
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
        require("_unk_" not in text, "unknown_marker_inside_reference", path)
        identifier = attributes["id"]
        require(identifier in referents, "unknown_referent", path)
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

    return _replace_mentions(original, mentions, path), mentions


def _replace_mentions(original: str, mentions: list[dict[str, Any]], path: str) -> str:
    """Replace complete marked spans simultaneously, including multiword mentions."""
    rendered = []
    cursor = 0
    resolved_length = 0
    for mention in mentions:
        start, end = mention["start"], mention["end"]
        if mention["form"] == "suffix":
            require(
                mention["source_text"].lower() in ("nya", "-nya")
                and start > 0
                and _word_character(original[start - 1])
                and (end == len(original) or not _word_character(original[end])),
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
    return "".join(rendered)


def resolve_references(
    output: Any, selected: dict[str, Any]
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Preserve passage membership/order and return resolved text with derived links."""
    record(output, {"referents", "passages"}, {"context", "issues"}, "$")
    _registry(output["referents"])
    issues(output)
    resolved = {"referents": deepcopy(output["referents"]), **deepcopy(selected)}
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
                item["text"], original["text"], output["referents"], path
            )
            resolved[area][index]["text"] = text
            for mention in mentions:
                links.append(
                    {"area": area, "passage_id": item["id"], **mention}
                )
    # Assign sequential IDs by selected mention order, then context/declaration order.
    order = list(dict.fromkeys(
        [item["referent_id"] for item in links] + list(output["referents"])
    ))
    identifiers = {old: f"r{index}" for index, old in enumerate(order, 1)}
    resolved["referents"] = {
        identifiers[key]: deepcopy(output["referents"][key]) for key in order
    }
    resolved["reference_id_map"] = identifiers
    for link in links:
        link["model_referent_id"] = link["referent_id"]
        link["referent_id"] = identifiers[link["referent_id"]]
    for area in ("passages", "context"):
        for index, original in enumerate(selected[area]):
            mentions = [
                item for item in links
                if item["area"] == area and item["passage_id"] == original["id"]
            ]
            resolved[area][index]["text"] = _replace_mentions(
                original["text"], mentions, area
            )
    _resolve_antecedents(output["referents"], selected, resolved, links, identifiers)
    resolved["issues"] = issues(output)
    return resolved, links
