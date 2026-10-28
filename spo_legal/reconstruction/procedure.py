"""Reconstruct an SR through the shared model-call and artifact boundary."""

from __future__ import annotations

from typing import Any

from ..execution.calls import RecordedCalls
from ..execution.layout import stage_file
from ..execution.recording import RunRecorder, write_json
from .prompts import compile_verbalizer, fixture_rendering, verbalizer_input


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
    recorder.artifact("final", "reconstruction.txt").write_bytes(text.encode("utf-8"))
    recorder.metadata["artifacts"]["reconstruction"] = stage_file(
        "final", "reconstruction.txt"
    )
    recorder.metadata["reconstruction_outcome"] = "completed"
    recorder.save()
    return text
