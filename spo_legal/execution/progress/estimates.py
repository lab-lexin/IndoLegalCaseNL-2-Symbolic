"""Rough stage-aware timing estimates from comparable completed case records."""

from __future__ import annotations

import hashlib
import json
import math
import statistics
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
        "request_timeout_seconds",
    )
    return json.dumps(
        {
            "settings": {key: settings.get(key) for key in fields},
            "endpoint": connection.get("endpoint"),
            "backend": connection.get("backend"),
            "routing": connection.get("upstream_preferences"),
            "retry": connection.get("retry_policy"),
            "stream_guard": connection.get("stream_guard"),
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
        for key in ("passages",)
        for passage in packet.get(key, [])
        if isinstance(passage, dict) and isinstance(passage.get("text", ""), str)
    )


@dataclass(frozen=True)
class Estimate:
    low: float
    high: float
    samples: int
    typical: float | None = None
    draws: tuple[float, ...] = ()
    notes: tuple[str, ...] = ()


def quantile(values: list[float], fraction: float, *, ordered: bool = False) -> float:
    values = values if ordered else sorted(values)
    position = (len(values) - 1) * fraction
    left = int(position)
    right = min(left + 1, len(values) - 1)
    return values[left] + (values[right] - values[left]) * (position - left)


def forecast(values: list[float], samples: int, notes=()) -> Estimate:
    ordered = sorted(values)
    return Estimate(
        quantile(ordered, 0.1, ordered=True), quantile(ordered, 0.9, ordered=True),
        samples, quantile(ordered, 0.5, ordered=True), tuple(values),
        tuple(sorted(set(notes))),
    )


@dataclass(frozen=True)
class CaseTiming:
    directory: Path
    characters: int
    seconds: dict[str, float]
    generated: dict[str, int]


class TimingHistory:
    """Keep a bounded, read-only history; no cross-model or cross-version pooling."""

    def __init__(self, output: Path, summary: dict):
        evaluation = read_record(output / "experiment.json").get("semantic_evaluation")
        self.key = timing_key(summary, evaluation)
        self.samples: dict[Path, CaseTiming] = {}
        self.seen: dict[Path, int] = {}
        self.finished: dict[Path, str] = {}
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
        """Completed requests remain timing evidence even when a case fails validation."""
        added = 0
        for row in reversed(summary.get("cases", [])):
            if limit is not None and added >= limit:
                break
            directory = child_path(output, row.get("run_path"))
            if directory is not None and self.add_case(directory):
                added += 1

    def add_case(self, directory: Path) -> bool:
        """Read a case only when its metadata changes; include passed active stages."""
        path = directory / "run.json"
        try:
            modified = path.stat().st_mtime_ns
        except OSError:
            return False
        if self.seen.get(directory) == modified:
            return False
        run = read_record(path)
        if not run or run.get("provider") == "fixture":
            return False
        self.seen[directory] = modified
        if run.get("finished_at"):
            self.finished[directory] = run["finished_at"]
        seconds, generated = {}, {}
        from spo_legal.artifacts.layout import stage_directory

        for stage, metadata in run.get("stages", {}).items():
            wall = metadata.get("wall_seconds")
            if (metadata.get("request_state") != "completed"
                    or not isinstance(wall, (int, float))
                    or not math.isfinite(wall) or wall <= 0):
                continue
            seconds[stage] = wall
            try:
                folder = directory / stage_directory(
                    stage, layout_version=run.get("artifact_layout_version", 6),
                ) / "transport/attempts"
            except ValueError:
                continue
            attempts = sorted(folder.glob("*/progress.json"))
            record = read_record(attempts[-1]) if attempts else {}
            generated[stage] = (
                record.get("content_characters", 0) or 0
            ) + (record.get("reasoning_characters", 0) or 0)
        if not seconds:
            return False
        size = source_size(read_record(directory / "01_inputs/packet.json"))
        self.samples[directory] = CaseTiming(directory, size, seconds, generated)
        while len(self.samples) > 80:
            self.samples.pop(next(iter(self.samples)))
        return True

    def remaining(
        self, characters: int, stages: list[str], elapsed: float,
        *, generated: int = 0, speed: float | None = None, seed: str = "",
        exclude: Path | None = None,
    ) -> Estimate | None:
        """Condition on an unfinished stage; an overrun widens rather than deletes ETA.

        The empirical 10-90% band is a heuristic prediction range, not a calibrated
        confidence interval. Live character speed is only a modest adjustment:
        final reasoning/output volume is unknown.
        """
        if not stages:
            return Estimate(0, 0, 0, 0)
        draws = [0.0] * 48
        notes, counts = [], []
        for stage_index, stage in enumerate(stages):
            samples = [sample for sample in self.samples.values()
                       if sample.directory != exclude and stage in sample.seconds]
            if not samples:
                return None
            counts.append(len(samples))
            # Use source-size scaling only when this stage's observed relationship
            # supports it; shrink its influence with small histories.
            usable = [sample for sample in samples if sample.characters > 0]
            power = 0.0
            if len(usable) >= 8 and characters:
                xs = [math.log(sample.characters) for sample in usable]
                ys = [math.log(sample.seconds[stage]) for sample in usable]
                if statistics.pstdev(xs) > 0 and statistics.pstdev(ys) > 0:
                    correlation = statistics.correlation(xs, ys)
                    if correlation > 0.3:
                        slope = (correlation * statistics.pstdev(ys)
                                 / statistics.pstdev(xs))
                        power = min(1.0, max(0.0, slope)) * len(usable) / (len(usable) + 12)
            values, stream_remaining = [], []
            active = stage_index == 0 and elapsed > 0
            for sample in samples:
                factor = ((characters / sample.characters) ** power
                          if characters and sample.characters else 1.0)
                factor = min(2.0, max(0.5, factor))
                duration = sample.seconds[stage] * factor
                if not active or duration > elapsed:
                    values.append(max(0.0, duration - elapsed) if active else duration)
                count = sample.generated.get(stage, 0) * factor
                if active and speed and speed > 0 and count > generated:
                    stream_remaining.append((count - generated) / speed)
            if active and not values:
                values = [sample.seconds[stage] for sample in samples]
                notes.append("active stage exceeds timing history; long-tail fallback")
            values.sort()
            stream_remaining.sort()
            if active and generated:
                if stream_remaining and speed:
                    # Do not equate text emitted with known work remaining.
                    values = [0.75 * value + 0.25 * quantile(
                        stream_remaining, (index + 0.5) / len(values), ordered=True,
                    ) for index, value in enumerate(values)]
                elif (any(sample.generated.get(stage, 0) for sample in samples)
                      and all(generated > sample.generated.get(stage, 0)
                              for sample in samples if sample.generated.get(stage, 0))):
                    notes.append("stream exceeds observed output volume")
            if len(samples) < 5:
                notes.append("limited timing history")
            offset = int.from_bytes(hashlib.sha256(
                (seed + stage).encode("utf-8"),
            ).digest()[:4], "big")
            for index in range(len(draws)):
                # Stable, differently phased draws avoid random display jitter and
                # perfectly synchronized optimistic/pessimistic queued cases.
                fraction = (((index * 37 + offset) % len(draws)) + 0.5) / len(draws)
                draws[index] += quantile(values, fraction, ordered=True)
        return forecast(draws, min(counts), notes)
