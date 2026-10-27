"""Apply exact source-anchored referent substitutions; never rewrite free text."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from .contracts import issues, locate, object_labels, record, require, string


def resolve_references(
    output: Any, selected: dict[str, Any]
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Return complete resolved passages and original-coordinate replacement records."""
    record(output, {"objects", "resolutions"}, {"issues"}, "$")
    object_labels(output["objects"])
    issues(output)
    require(isinstance(output["resolutions"], list), "expected_resolutions_array")
    resolved = {"objects": deepcopy(output["objects"]), **deepcopy(selected)}
    originals = {
        (area, item["id"]): item["text"]
        for area in ("passages", "context")
        for item in selected[area]
    }
    edits: dict[tuple[str, str], list[dict[str, Any]]] = {}
    links = []
    for index, resolution in enumerate(output["resolutions"]):
        path = f"$.resolutions[{index}]"
        record(
            resolution,
            {"passage_id", "source_text", "occurrence", "operation", "referent_id"},
            {"area"},
            path,
        )
        area = resolution.get("area", "passages")
        require(area in ("passages", "context"), "unknown_source_area", path)
        string(resolution["passage_id"], path)
        key = (area, resolution["passage_id"])
        require(key in originals, "unknown_passage", path)
        identifier = resolution["referent_id"]
        string(identifier, path)
        require(identifier in output["objects"], "unknown_referent", path)
        start, end = locate(
            originals[key], resolution["source_text"], resolution["occurrence"], path
        )
        operation = resolution["operation"]
        require(
            operation in ("replace_mention", "resolve_suffix_nya"),
            "unknown_replacement_operation",
            path,
        )
        if operation == "resolve_suffix_nya":
            mention = resolution["source_text"]
            require(
                mention.lower().endswith("nya") and len(mention) > 3,
                "invalid_suffix_nya",
                path,
            )
            suffix_length = 4 if mention.lower().endswith("-nya") else 3
            require(len(mention) > suffix_length, "invalid_suffix_nya", path)
            start = end - suffix_length
            replacement = " " + identifier
        else:
            replacement = identifier
        entry = {
            **resolution,
            "area": area,
            "start": start,
            "end": end,
            "original_text": originals[key][start:end],
            "replacement": replacement,
        }
        edits.setdefault(key, []).append(entry)
        links.append(entry)

    for area in ("passages", "context"):
        for item in resolved[area]:
            key = (area, item["id"])
            ordered = sorted(edits.get(key, []), key=lambda entry: entry["start"])
            previous_end = 0
            offset_change = 0
            for entry in ordered:
                require(entry["start"] >= previous_end, "overlapping_substitutions")
                previous_end = entry["end"]
                entry["resolved_start"] = entry["start"] + offset_change
                entry["resolved_end"] = (
                    entry["resolved_start"] + len(entry["replacement"])
                )
                offset_change += len(entry["replacement"]) - (
                    entry["end"] - entry["start"]
                )
            text = originals[key]
            for entry in reversed(ordered):
                text = (
                    text[: entry["start"]]
                    + entry["replacement"]
                    + text[entry["end"] :]
                )
            item["text"] = text
    return resolved, links
