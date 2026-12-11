"""Select an evaluation backend without coupling execution to its model protocol."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from spo_legal.artifacts.recorder import RunRecorder
from spo_legal.config_values import choose, require_fields


class EvaluationBackend(Protocol):
    def assess(
        self, pairs: list[dict], *, recorder: RunRecorder, stage: str,
    ) -> tuple[list[dict] | None, dict]:
        """Record one model request and return normalized element results plus validation."""
        ...


@dataclass(frozen=True)
class JudgeConfiguration:
    backend: EvaluationBackend
    record: dict


def resolve_judge(value: dict, *, root: Path, env_file: Path | None) -> JudgeConfiguration:
    """Only the Jev (OpenRouter Decisions) backend remains; configuration never calls a model.

    The thesis judges with scripts/eval/02_judge.py instead, outside experiments.
    """
    value = require_fields(value, required={"method", "model"}, optional={"style", "backend"})
    choose(value["method"], ("reconstruction",))
    name = choose(value.get("backend", "jev"), ("jev",))
    from spo_legal.evaluation.jev.backend import configure
    backend, record = configure(value, root=root, env_file=env_file)
    record["backend"] = name
    record.pop("protocol_sha256", None)
    record["protocol_sha256"] = hashlib.sha256(
        json.dumps(record, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return JudgeConfiguration(backend, record)
