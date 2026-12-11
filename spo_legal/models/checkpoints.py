"""Durable completion commits and verified replay; partial streams are never reused."""

import hashlib
from pathlib import Path

from spo_legal.artifacts.layout import stage_directory
from spo_legal.artifacts.recorder import write_json
from spo_legal.errors import InputError
from spo_legal.representation.schema import read_json
from spo_legal.storage import atomic_write


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def commit(recorder, stage: str) -> None:
    directory = recorder.artifact(stage, "response.txt").parent
    write_json(
        directory / "completion.json",
        {
            "format_version": 1,
            "request_sha256": recorder.metadata["prompts"][stage]["request_sha256"],
            "response_sha256": digest(directory / "response.txt"),
        },
    )


class Replay:
    def __init__(self, source: Path | None):
        self.source = source
        self.enabled = source is not None

    def response(self, recorder, stage: str) -> str | None:
        if not self.enabled:
            return None
        source, seen = self.source, set()
        while source is not None:
            if source in seen or source.parent != self.source.parent:
                raise InputError("resume_attempt_chain_invalid")
            seen.add(source)
            directory = source / stage_directory(stage)
            checkpoint = directory / "completion.json"
            if checkpoint.is_file():
                break
            previous = read_json(source / "run.json").get("resume_source")
            source = Path(previous) if previous else None
        if source is None:
            self.enabled = False  # Regeneration invalidates downstream reuse.
            return None
        saved = read_json(checkpoint)
        if (
            saved.get("format_version") != 1
            or saved.get("request_sha256")
            != recorder.metadata["prompts"][stage]["request_sha256"]
        ):
            raise InputError("resume_stage_request_changed")
        if (
            not (directory / "response.txt").is_file()
            or digest(directory / "response.txt") != saved["response_sha256"]
        ):
            raise InputError("resume_stage_response_changed")
        raw = (directory / "response.txt").read_bytes()
        atomic_write(recorder.artifact(stage, "response.txt"), raw)
        metadata = {
            **recorder.metadata["prompts"][stage],
            "model_called": False,
            "request_state": "completed",
            "reused_from": str(directory),
            "response_sha256": saved["response_sha256"],
        }
        recorder.metadata["stages"][stage] = metadata
        write_json(recorder.artifact(stage, "metadata.json"), metadata)
        commit(recorder, stage)
        recorder.save()
        return raw.decode("utf-8")
