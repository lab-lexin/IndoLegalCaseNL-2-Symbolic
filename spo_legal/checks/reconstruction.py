"""Verbalizer response: element ownership, non-empty sentences, and `_unk_` kept.

Read top to bottom:

1. 🛑 valid JSON ``{"blocks": [...]}``; each block ``{"element_id", "sentences"}``
   with non-empty sentence strings; the element IDs in the SR's order
   (``changed_reconstruction_element_ids_or_order``). A failure means no
   reconstruction, so the case is not judged.
2. 📝 ``unknown_marker_not_preserved``: an element whose SR content has ``_unk_``
   but whose sentences do not. Recorded in ``run.json``; the judge still runs.

Code then assigns sentence IDs r0001...; the model's sentence boundaries and the
reconstruction's fidelity are not verified here.
"""

from __future__ import annotations

from spo_legal.errors import InputError
from spo_legal.representation.schema import core_sections, parse_json


def parse_reconstruction(raw: str, expected_ids: list[str]) -> tuple[dict | None, dict]:
    """Check exact ordered ownership, not linguistic sentence quality or fidelity."""
    try:
        value = parse_json(raw)
    except InputError:
        return None, {"valid": False, "errors": ["invalid_reconstruction_json"], "meaning_assessed": False}
    errors = []
    blocks = value.get("blocks") if isinstance(value, dict) and set(value) == {"blocks"} else None
    if not isinstance(blocks, list):
        errors.append("invalid_reconstruction_blocks")
    else:
        ids = []
        for index, block in enumerate(blocks):
            if not isinstance(block, dict) or set(block) != {"element_id", "sentences"}:
                errors.append(f"blocks[{index}]:invalid_fields")
                continue
            ids.append(block["element_id"])
            sentences = block["sentences"]
            if not isinstance(sentences, list) or any(
                not isinstance(text, str) or not text.strip() for text in sentences
            ):
                errors.append(f"blocks[{index}]:invalid_sentences")
        if ids != expected_ids:
            errors.append("changed_reconstruction_element_ids_or_order")
    report = {"valid": not errors, "errors": errors, "meaning_assessed": False,
              "sentence_boundaries": "model_supplied_not_linguistically_verified"}
    if errors:
        return None, report
    return {"blocks": [
        {"element_id": block["element_id"], "sentences": [
            {"id": f"r{index + 1:04d}", "text": text}
            for index, text in enumerate(block["sentences"])
        ]} for block in blocks
    ]}, report


def unknown_marker_preservation(core: dict, reconstruction: dict) -> dict:
    """Each element whose referenced SR content has ``_unk_`` must also say ``_unk_``.

    This checks marker presence only, not that it is attached to the right content.
    """
    preservation = []
    for section, block in zip(core_sections(core), reconstruction["blocks"]):
        referenced, content = set(), []
        for item in section["statements"]:
            subject, predicate, target = item["spo"]
            content.append(predicate)
            referenced.add(subject)
            if isinstance(target, str):
                referenced.add(target)
        content.extend(core["objects"][key] for key in referenced if key in core["objects"])
        text = "\n".join(item["text"] for item in block["sentences"])
        required = any("_unk_" in value for value in content)
        preservation.append({
            "element_id": block["element_id"], "unknown_marker_required": required,
            "unknown_marker_present": "_unk_" in text, "valid": not required or "_unk_" in text,
        })
    return {
        "valid": all(item["valid"] for item in preservation),
        "elements": preservation, "meaning_assessed": False,
    }
