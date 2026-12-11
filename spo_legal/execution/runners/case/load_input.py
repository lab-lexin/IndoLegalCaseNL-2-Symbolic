"""Read the case input: a supplied SR, or one translation of the original packet."""

from __future__ import annotations

import hashlib

from spo_legal.errors import InputError
from spo_legal.prompts.common import CompiledPrompt
from spo_legal.representation.schema import read_json
from spo_legal.storage import atomic_write
from spo_legal.translation.interface import TranslationServices


def load_case_input(
    recorder,
    calls,
    *,
    packet_file,
    representation_file,
    origin_translation_dir,
    verbalize_only,
    judge_configuration,
    system,
    prompt_style,
    validation_mode,
):
    """Load a supplied SR, or translate the original packet exactly once."""
    metadata = recorder.metadata
    packet = translation = selected = None

    def fixture_translation() -> str:
        if representation_file is None:
            raise InputError("fixture_representation_required")
        return representation_file.read_text(encoding="utf-8-sig")

    def generate_translation(stage: str, prompt: CompiledPrompt) -> str:
        return calls.generate(stage, prompt, fixture=fixture_translation)

    if verbalize_only:
        if representation_file is None:
            raise InputError("representation_required")
        supplied_bytes = representation_file.read_bytes()
        raw_representation = supplied_bytes.decode("utf-8-sig")
        atomic_write(recorder.artifact("input", "representation.txt"), supplied_bytes)
        metadata["input_files"] = {"representation": {
            "path": str(representation_file),
            "sha256": hashlib.sha256(supplied_bytes).hexdigest(),
        }}
        if origin_translation_dir is not None:
            recorder.retain_translation(origin_translation_dir, supplied_bytes)
        if judge_configuration is not None:
            packet_bytes = packet_file.read_bytes()
            packet = read_json(packet_file)
            atomic_write(recorder.artifact("input", "packet.json"), packet_bytes)
            metadata["input_files"]["packet"] = {
                "path": str(packet_file),
                "sha256": hashlib.sha256(packet_bytes).hexdigest(),
            }
    else:
        if packet_file is None:
            raise InputError("packet_required")
        packet = read_json(packet_file)
        recorder.artifact("input", "packet.json").write_bytes(
            packet_file.read_bytes()
        )
        plan = system.stage_plan(packet)
        if plan is not None:
            metadata["translation_stage_statuses"] = dict.fromkeys(plan, "not_run")
            recorder.save()
        translation = system.translate(
            packet,
            prompt_style=prompt_style,
            services=TranslationServices(
                save_input=recorder.save_input,
                generate=generate_translation,
                save_artifact=recorder.save_translation_artifact,
                validation_mode=validation_mode,
            ),
        )
        raw_representation = translation.raw_representation
        selected = translation.selected_input
    return raw_representation, packet, translation, selected
