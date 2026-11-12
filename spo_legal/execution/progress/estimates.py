"""Rough stage-aware timing estimates from comparable completed case records."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path


def read_record(path: Path) -> dict:
    """A missing or temporarily unreadable monitoring record is not a run failure."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError, UnicodeError):
        return {}


def child_path(root: Path, relative: str) -> Path | None:
    """Only follow saved artifact paths inside their declared root."""
    if not isinstance(relative, str) or not relative:
        return None
    path = (root / relative).resolve()
    return path if path.is_relative_to(root.resolve()) else None


def timing_key(summary: dict, evaluation: object = None) -> str:
    """Match runtime/prompt/sampling conditions, ignoring launch-specific IDs."""
    settings = summary.get("settings", {})
    connection = settings.get("connection") or {}
    identity = connection.get("model_identity") or {}
    fields = (
        "provider",
        "translation_system",
        "mode",
        "translator_model_override",
        "verbalizer_model_override",
        "temperature",
        "generation_controls",
        "stage_generation_controls",
        "max_output_tokens",
        "prompt_style",
        "output_mode",
        "translation_prompt_versions",
        "reference_correction_prompt",
        "verbalizer_prompt",
        "reference_corrections",
        "concurrency",
    )
    return json.dumps(
        {
            "settings": {key: settings.get(key) for key in fields},
            "endpoint": connection.get("endpoint"),
            "backend": connection.get("backend"),
            "identity": {
                key: value for key, value in identity.items() if key != "server_id"
            },
            "evaluation": evaluation,
        },
        sort_keys=True,
    )


def source_size(packet: dict) -> int:
    return sum(
        len(passage.get("text", ""))
        for key in ("passages", "context")
        for passage in packet.get(key, [])
        if isinstance(passage, dict) and isinstance(passage.get("text", ""), str)
    )


@dataclass(frozen=True)
class Estimate:
    low: float
    high: float
    samples: int


@dataclass(frozen=True)
class CaseTiming:
    directory: Path
    characters: int
    seconds: dict[str, float]


class TimingHistory:
    """Keep a bounded, read-only history; no cross-model or cross-version pooling."""

    def __init__(self, output: Path, summary: dict):
        evaluation = read_record(output / "experiment.json").get("semantic_evaluation")
        self.key = timing_key(summary, evaluation)
        self.samples: dict[Path, CaseTiming] = {}
        self.seen: set[Path] = set()
        # Bound startup work on a checkout that contains many retained experiments.
        try:
            directories = sorted(
                (
                    path
                    for path in output.parent.iterdir()
                    if path.is_dir() and path != output
                ),
                key=lambda path: path.stat().st_mtime,
                reverse=True,
            )[:40]
        except OSError:
            directories = []
        for directory in directories:
            previous = read_record(directory / "summary.json")
            evaluation = read_record(directory / "experiment.json").get(
                "semantic_evaluation"
            )
            if timing_key(previous, evaluation) == self.key:
                self.add(directory, previous, limit=80 - len(self.samples))
            if len(self.samples) >= 80:
                break

    def add(self, output: Path, summary: dict, *, limit: int | None = None) -> None:
        """Learn from completed cases in this batch as well as retained runs."""
        added = 0
        for row in reversed(summary.get("cases", [])):
            if limit is not None and added >= limit:
                break
            if row.get("status") != "completed":
                continue
            directory = child_path(output, row.get("run_path"))
            if directory is None or directory in self.seen:
                continue
            self.seen.add(directory)
            run = read_record(directory / "run.json")
            if run.get("provider") == "fixture":
                continue
            seconds = {}
            for stage, metadata in run.get("stages", {}).items():
                wall = metadata.get("wall_seconds")
                if (
                    metadata.get("request_state") == "completed"
                    and isinstance(wall, (int, float))
                    and math.isfinite(wall)
                    and wall > 0
                ):
                    seconds[stage] = wall
            size = source_size(read_record(directory / "01_inputs/packet.json"))
            if size and seconds:
                self.samples[directory] = CaseTiming(directory, size, seconds)
                added += 1
                if len(self.samples) > 80:
                    self.samples.pop(next(iter(self.samples)))

    def remaining(
        self,
        characters: int,
        stages: list[str],
        elapsed: float,
    ) -> Estimate | None:
        """Estimate the remaining base path, with heuristic rather than statistical bounds.

        Source length is a rough proxy for output work. Ignore inputs outside a 2x
        size neighborhood; use the three closest samples and a 35 percent margin.
        Once the active step exceeds that upper bound, stop claiming a countdown.
        """
        if not stages:
            return Estimate(0, 0, 0)
        if not characters:
            return None
        nearby = sorted(
            (
                sample
                for sample in self.samples.values()
                if 0.5 <= characters / sample.characters <= 2
                and all(stage in sample.seconds for stage in stages)
            ),
            key=lambda sample: abs(math.log(characters / sample.characters)),
        )[:3]
        if not nearby:
            return None
        ratios = [characters / sample.characters for sample in nearby]
        active_high = max(
            sample.seconds[stages[0]] * ratio * 1.35
            for sample, ratio in zip(nearby, ratios)
        )
        if elapsed > active_high:
            return None

        def bound(margin: float) -> list[float]:
            return [
                max(0, sample.seconds[stages[0]] * ratio * margin - elapsed)
                + sum(sample.seconds[stage] * ratio * margin for stage in stages[1:])
                for sample, ratio in zip(nearby, ratios)
            ]

        return Estimate(min(bound(0.65)), max(bound(1.35)), len(nearby))
