"""Check minimally rewritten passages and derive source/output diffs for inspection."""

from __future__ import annotations

import re
from copy import deepcopy
from difflib import SequenceMatcher
from itertools import accumulate
from typing import Any

from .contracts import issues, readable_id, record, require, string


def _registry(value: Any) -> None:
    """Check declared entity records, without judging whether their identity is right."""
    require(isinstance(value, dict), "expected_referent_dictionary", "$.referents")
    for identifier, referent in value.items():
        path = f"$.referents.{identifier}"
        readable_id(identifier, path)
        record(referent, {"kind", "label"}, set(), path)
        require(referent["kind"] == "entity", "non_entity_referent", path)
        string(referent["label"], path)


def _position(text: str, offset: int) -> dict[str, int]:
    """Derive inspection coordinates in code; models never calculate these."""
    before = text[:offset]
    return {"row": before.count("\n"), "column": len(before.rsplit("\n", 1)[-1])}


def _changes(original: str, rewritten: str) -> list[dict]:
    """Align lexical/whitespace tokens for an audit, never to apply or repair edits."""
    source = re.findall(r"\s+|\S+", original)
    target = re.findall(r"\s+|\S+", rewritten)
    source_offsets = [0, *accumulate(map(len, source))]
    target_offsets = [0, *accumulate(map(len, target))]
    changes = []
    for operation, a, b, c, d in SequenceMatcher(
        None, source, target, autojunk=False
    ).get_opcodes():
        if operation == "equal":
            continue
        start, end = source_offsets[a], source_offsets[b]
        resolved_start, resolved_end = target_offsets[c], target_offsets[d]
        changes.append({
            "operation": operation,
            "before": original[start:end],
            "after": rewritten[resolved_start:resolved_end],
            "source_start": _position(original, start),
            "source_end": _position(original, end),
            "resolved_start": _position(rewritten, resolved_start),
            "resolved_end": _position(rewritten, resolved_end),
        })
    return changes


def resolve_references(output: Any, selected: dict[str, Any]) -> tuple[dict, dict]:
    """Retain the model's full rewrite after structural checks, with an explicit audit.

    A valid shape, preserved line breaks and unknown markers do not establish that
    every edit is a faithful entity substitution. No source search, edit application,
    semantic correction or reference-only certification happens in this function.
    """
    record(output, {"referents", "passages"}, {"context", "issues"}, "$")
    _registry(output["referents"])
    issues(output)
    resolved = {**deepcopy(selected), "referents": deepcopy(output["referents"])}
    records = []
    for area in ("passages", "context"):
        supplied = output.get(area, selected[area])
        require(isinstance(supplied, list), "expected_passages_array", f"$.{area}")
        require(len(supplied) == len(selected[area]), "changed_passage_count", f"$.{area}")
        for index, (item, original) in enumerate(zip(supplied, selected[area])):
            path = f"$.{area}[{index}]"
            record(item, {"id", "text"}, set(), path)
            require(item["id"] == original["id"], "changed_passage_order_or_id", path)
            string(item["text"], path + ".text")
            before, after = original["text"], item["text"]
            require(
                re.findall(r"\r\n|\r|\n", before) == re.findall(r"\r\n|\r|\n", after),
                "changed_passage_line_breaks", path,
            )
            require(before.count("_unk_") == after.count("_unk_"),
                    "changed_unknown_marker_count", path)
            resolved[area][index]["text"] = after
            records.append({
                "area": area, "passage_id": item["id"],
                "source_characters": len(before), "resolved_characters": len(after),
                "changes": _changes(before, after),
            })
    resolved["issues"] = issues(output)
    audit = {
        "alignment": "lexical_and_whitespace_diff_for_inspection",
        "meaning_assessed": False,
        "reference_only_changes_verified": False,
        "changed_passage_count": sum(bool(item["changes"]) for item in records),
        "change_count": sum(len(item["changes"]) for item in records),
        "records": records,
    }
    return resolved, audit
