"""References call (a3, b1, c1; a2 inside Entities+References): rewritten passages.

The model rewrites each passage so supported mentions use the entity IDs. Read
top to bottom:

1. 🛑 the response has ``referents`` and ``passages`` (``context`` optional);
2. ``referents``: as Entities (``fields.object_labels``);
3. ``passages`` / ``context``: 🛑 must be a list; then each rewrite is matched to
   its input passage **by ID** (🔧 ``matched_by_id``):

   - input ``p101, p102, p103``, response ``p101, p103`` → ``p102`` keeps its
     original text (``changed_passage_count``);
   - response ``p103, p101, p102`` → input order restored
     (``changed_passage_order_or_id``);
   - an unknown ID, a repeated ID or a malformed item is ignored (recorded);
4. each rewritten passage: 📝 line breaks changed, 📝 ``_unk_`` count changed.

``rewrite_audit`` saves a lexical diff (``rewrite_audit.json``) for review. For
example, ``belum menjual`` becoming ``menjual`` appears in the diff; whether an
edit preserves meaning is judged by the evaluation, not here.
"""

from __future__ import annotations

import re
from copy import deepcopy
from difflib import SequenceMatcher
from itertools import accumulate
from typing import Any

from spo_legal.checks.fields import issues, object_labels, record, string
from spo_legal.checks.policy import ContractError, diagnose, repair, repair_failure, require


LINE_BREAK = re.compile(r"\r\n|\r|\n")


def check_references_output(output: Any) -> None:
    record(output, {"passages"}, {"issues"}, "$")


def check_rewritten_passages(output: Any, selected: dict[str, Any]) -> dict:
    """Returns ``referents`` and the input-aligned ``passages`` and ``context``."""
    record(output, {"referents", "passages"}, {"context", "issues"}, "$")
    checked = {"referents": object_labels(output["referents"], "$.referents")}
    issues(output)
    for area in ("passages", "context"):
        supplied = output.get(area, selected[area])
        require(isinstance(supplied, list), "expected_passages_array", f"$.{area}")
        checked[area] = match_passages(supplied, selected[area], area)
    return checked


def match_passages(supplied: list, originals: list[dict], area: str) -> list[dict]:
    """Each input passage with its rewrite, or its original text when none is usable."""
    expected = [item["id"] for item in originals]
    rewrites: dict[str, str] = {}
    unknown, repeated = [], []
    for index, item in enumerate(supplied):
        path = f"$.{area}[{index}]"
        try:
            record(item, {"id", "text"}, set(), path)
            string(item["text"], path + ".text")
        except ContractError as error:
            repair_failure(error, action="passage_rewrite_ignored")
            continue
        if item["id"] not in expected:
            unknown.append(item["id"])
        elif item["id"] in rewrites:
            repeated.append(item["id"])
        else:
            rewrites[item["id"]] = item["text"]
    missing = [identifier for identifier in expected if identifier not in rewrites]
    if missing or unknown or repeated or list(rewrites) != expected:
        code = ("changed_passage_count" if len(supplied) != len(originals)
                else "changed_passage_order_or_id")
        repair(code, f"$.{area}", action="matched_by_id", kept_original_ids=missing,
               ignored_unknown_ids=unknown, ignored_repeated_ids=repeated)
    aligned = []
    for index, original in enumerate(originals):
        item = deepcopy(original)
        if original["id"] in rewrites:
            before, after = original["text"], rewrites[original["id"]]
            path = f"$.{area}[{index}]"
            diagnose(LINE_BREAK.findall(before) == LINE_BREAK.findall(after),
                     "changed_passage_line_breaks", path, passage_id=original["id"])
            diagnose(before.count("_unk_") == after.count("_unk_"),
                     "changed_unknown_marker_count", path, passage_id=original["id"])
            item["text"] = after
        aligned.append(item)
    return aligned


def rewrite_record(area: str, passage_id: str, before: str, after: str) -> dict:
    return {
        "area": area, "passage_id": passage_id,
        "source_characters": len(before), "resolved_characters": len(after),
        "changes": _changes(before, after),
    }


def rewrite_audit(records: list[dict]) -> dict:
    return {
        "alignment": "lexical_and_whitespace_diff_for_inspection",
        "meaning_assessed": False,
        "reference_only_changes_verified": False,
        "changed_passage_count": sum(bool(item["changes"]) for item in records),
        "change_count": sum(len(item["changes"]) for item in records),
        "records": records,
    }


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


def _position(text: str, offset: int) -> dict[str, int]:
    """Derive inspection coordinates in code; models never calculate these."""
    before = text[:offset]
    return {"row": before.count("\n"), "column": len(before.rsplit("\n", 1)[-1])}
