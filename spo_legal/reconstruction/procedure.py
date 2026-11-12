"""Reconstruct an SR through the shared model-call and artifact boundary."""

from __future__ import annotations

from typing import Any

from spo_legal.errors import InputError
from spo_legal.models.calls import RecordedCalls
from spo_legal.artifacts.layout import stage_file
from spo_legal.artifacts.recorder import RunRecorder, write_json
from spo_legal.representation.schema import core_sections
from spo_legal.reconstruction.prompts import compile_verbalizer, fixture_rendering, verbalizer_input


def reconstruct(
    representation: dict[str, Any],
    *,
    recorder: RunRecorder,
    calls: RecordedCalls,
) -> str:
    """Use only the SR as model input; retain accepted SR if reconstruction fails."""
    recorder.metadata["reconstruction_outcome"] = "incomplete"
    core = verbalizer_input(representation)
    write_json(recorder.artifact("verbalizer", "input.json"), core)
    prompt = compile_verbalizer(core)
    text = calls.generate(
        "verbalizer",
        prompt,
        output_mode="text",
        fixture=lambda: fixture_rendering(core),
        fixture_origin="deterministic_spo_rendering",
    )
    content = list(core["objects"].values())
    for section in core_sections(core):
        content.append(section.get("heading", ""))
        content.extend(item["spo"][1] for item in section["statements"])
    # IDs are identifiers, so a name such as o_unk_amount is not source text.
    has_unknown = any("_unk_" in value for value in content)
    marker_preserved = not has_unknown or "_unk_" in text
    write_json(
        recorder.artifact("verbalizer", "preservation.json"),
        {
            "valid": marker_preserved,
            "unknown_marker_required": has_unknown,
            "unknown_marker_present": "_unk_" in text,
            "meaning_assessed": False,
        },
    )
    if not marker_preserved:
        raise InputError("unknown_marker_not_preserved")
    recorder.artifact("final", "reconstruction.txt").write_bytes(text.encode("utf-8"))
    recorder.metadata["artifacts"]["reconstruction"] = stage_file(
        "final", "reconstruction.txt"
    )
    recorder.metadata["reconstruction_outcome"] = "completed"
    recorder.save()
    return text
