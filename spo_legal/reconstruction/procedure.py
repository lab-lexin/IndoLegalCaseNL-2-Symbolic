"""Reconstruct from SR alone, retaining exact element ownership and sentence units."""

from __future__ import annotations

import json
from typing import Any

from spo_legal.errors import InputError
from spo_legal.models.calls import RecordedCalls
from spo_legal.artifacts.layout import stage_file
from spo_legal.artifacts.recorder import RunRecorder, write_json
from spo_legal.representation.schema import core_sections, semantic_core
from spo_legal.reconstruction.prompts import compile_verbalizer, fixture_rendering, verbalizer_input
from spo_legal.reconstruction.schema import parse_reconstruction


def reconstruct(representation: dict[str, Any], *, recorder: RunRecorder,
                calls: RecordedCalls) -> str:
    """Return readable prose while saving a machine-aligned sentence sidecar."""
    recorder.metadata["reconstruction_outcome"] = "incomplete"
    core = semantic_core(representation)
    payload = verbalizer_input(core)
    write_json(recorder.artifact("verbalizer", "input.json"), payload)
    prompt = compile_verbalizer(core)
    ids = [block["element_id"] for block in payload["reasoning"]]
    raw = calls.generate(
        "verbalizer", prompt, output_mode="schema",
        fixture=lambda: json.dumps({"blocks": [
            {"element_id": key, "sentences": [fixture_rendering(core, section_id=key)]}
            for key in ids
        ]}, ensure_ascii=False),
        fixture_origin="deterministic_spo_rendering",
    )
    reconstruction, validation = parse_reconstruction(raw, ids)
    write_json(recorder.artifact("verbalizer", "validation.json"), validation)
    if reconstruction is None:
        raise InputError("invalid_element_reconstruction")
    write_json(recorder.artifact("verbalizer", "output.json"), reconstruction)
    preservation = []
    for section, block in zip(core_sections(core), reconstruction["blocks"]):
        referenced, content = set(), []
        for item in section["statements"]:
            subject, predicate, target = item["spo"]
            content.append(predicate)
            referenced.add(subject)
            if isinstance(target, str):
                referenced.add(target)
        for members in core.get("coreference_groups", {}).values():
            if referenced.intersection(members):
                referenced.update(members)
        content.extend(core["objects"][key] for key in referenced if key in core["objects"])
        text = "\n".join(item["text"] for item in block["sentences"])
        required = any("_unk_" in value for value in content)
        preservation.append({
            "element_id": block["element_id"], "unknown_marker_required": required,
            "unknown_marker_present": "_unk_" in text, "valid": not required or "_unk_" in text,
        })
    marker_preserved = all(item["valid"] for item in preservation)
    write_json(recorder.artifact("verbalizer", "preservation.json"), {
        "valid": marker_preserved, "elements": preservation, "meaning_assessed": False,
    })
    if not marker_preserved:
        raise InputError("unknown_marker_not_preserved")
    text = "\n\n".join(
        "\n".join(item["text"] for item in block["sentences"])
        for block in reconstruction["blocks"]
    )
    recorder.artifact("final", "reconstruction.txt").write_bytes(text.encode("utf-8"))
    write_json(recorder.artifact("final", "reconstruction.json"), reconstruction)
    recorder.metadata["artifacts"].update(
        reconstruction=stage_file("final", "reconstruction.txt"),
        reconstruction_units=stage_file("final", "reconstruction.json"),
    )
    recorder.metadata["reconstruction_outcome"] = "completed"
    recorder.save()
    return text
