"""Read batch, case and streaming records without participating in execution."""

from __future__ import annotations

import heapq
from collections import deque
import time
from datetime import datetime, timezone
from pathlib import Path

from spo_legal.execution.progress.estimates import (
    Estimate,
    forecast,
    TimingHistory,
    child_path,
    read_record,
    source_size,
)
from spo_legal.artifacts.layout import stage_directory

TERMINAL = {"completed", "failed", "interrupted", "invalid_input"}


def age(value: str | None) -> float:
    try:
        return max(
            0,
            (
                datetime.now(timezone.utc) - datetime.fromisoformat(value)
            ).total_seconds(),
        )
    except (ValueError, TypeError):
        return 0


class ExperimentSnapshot:
    """Reuse durable artifacts so reconnecting does not lose progress visibility."""

    def __init__(self, output: Path):
        self.output = output.resolve()
        self.history: TimingHistory | None = None
        self.entries: dict[str, dict] = {}
        self.sizes: dict[str, int] = {}
        self.directories: dict[str, Path] = {}
        self.stream_samples: dict[tuple, deque] = {}
        self.forecast_cache: dict[str, Estimate | None] = {}
        self.forecast_at = 0.0
        self.forecast_due = True
        self.forecast_boundary = None
        self.batch_forecast: Estimate | None = None

    def _size(self, identifier: str, directory: Path | None) -> int:
        if identifier not in self.sizes:
            packet = (
                read_record(directory / "01_inputs/packet.json") if directory else {}
            )
            if not packet:
                record = read_record(self.output / "experiment.json")
                project = record.get("project_root")
                relative = self.entries.get(identifier, {}).get("packet_path")
                path = (
                    child_path(Path(project), relative)
                    if project and relative
                    else None
                )
                packet = read_record(path) if path else {}
            size = source_size(packet)
            if size:
                self.sizes[identifier] = size
            return size
        return self.sizes[identifier]

    def _directory(self, identifier: str, summary: dict) -> Path | None:
        name = summary.get("case_directories", {}).get(identifier)
        if not name:
            return None
        base = child_path(self.output / "cases", name)
        paths = list(base.glob("*/run.json")) if base else []
        if paths:
            self.directories[identifier] = max(paths, key=lambda p: p.stat().st_mtime_ns).parent
        return self.directories.get(identifier)

    def _speed(self, key: tuple, count: int) -> float | None:
        samples = self.stream_samples.setdefault(key, deque(maxlen=40))
        now = time.monotonic()
        samples.append((now, count))
        while len(samples) > 2 and now - samples[0][0] > 30:
            samples.popleft()
        seconds = now - samples[0][0]
        increase = count - samples[0][1]
        return increase / seconds if seconds >= 5 and increase >= 0 else None

    def _case(self, identifier: str, summary: dict, plan: list[str]) -> dict:
        directory = self._directory(identifier, summary)
        run = read_record(directory / "run.json") if directory else {}
        case_plan = run.get("translation_stage_statuses")
        if case_plan:
            plan = [*case_plan, *[name for name in plan if name in {
                "verbalizer", "evaluation_reconstruction",
            }]]
        if directory and self.history and self.forecast_due:
            self.history.add_case(directory)
        stages = run.get("stages", {})
        completed = [
            stage
            for stage in plan
            if stages.get(stage, {}).get("request_state") == "completed"
        ]
        if ("evaluation_reconstruction" in plan
                and run.get("evaluation", {}).get("status") == "completed"
                and "evaluation_reconstruction" not in completed):
            completed.append("evaluation_reconstruction")
        current = run.get("stage", "initializing")
        stage = current.removesuffix("_validation")
        remaining = [
            name for name in plan
            if name not in completed and (case_plan or {}).get(name) != "skipped"
        ]
        # Generic final validation/input states do not identify a model request.
        if stage not in plan:
            stage = remaining[0] if current == "input" and remaining else stage
        transport, progress = None, {}
        if directory:
            try:
                folder = directory / stage_directory(
                    stage, layout_version=run.get("artifact_layout_version", 6),
                )
            except ValueError:
                folder = None
            if folder:
                transport = folder / "transport/progress.json"
                progress = read_record(transport)
        seconds, silence = 0.0, None
        if progress and transport:
            # The saved wall time freezes during a blocked read. Advance it locally.
            seconds = progress.get("wall_seconds", 0) + max(
                0, time.time() - transport.stat().st_mtime
            )
            attempt = progress.get("attempt", 1)
            partials = [
                transport.parent / "attempts" / f"{attempt:02d}" / name
                for name in ("response.partial.txt", "reasoning.partial.txt")
            ]
            modified = [
                path.stat().st_mtime
                for path in partials
                if path.exists() and path.stat().st_size
            ]
            if modified:
                silence = max(0, time.time() - max(modified))
        elif directory and stage in stages and stage in plan:
            path = directory / stage_directory(
                stage, layout_version=run.get("artifact_layout_version", 6),
            ) / "metadata.json"
            if path.exists():
                seconds = max(0, time.time() - path.stat().st_mtime)
        attempt_progress = {}
        if transport and progress:
            attempt_progress = read_record(
                transport.parent / "attempts" / f"{progress.get('attempt', 1):02d}" / "progress.json"
            )
        counters = attempt_progress or progress
        generated = (counters.get("content_characters", 0) or 0) + (
            counters.get("reasoning_characters", 0) or 0
        )
        speed = self._speed((str(directory), stage, progress.get("attempt")), generated)
        attempt_elapsed = seconds
        if attempt_progress and transport:
            attempt_file = transport.parent / "attempts" / f"{progress.get('attempt', 1):02d}" / "progress.json"
            attempt_elapsed = attempt_progress.get("wall_seconds", 0)
            if attempt_progress.get("status") in {"preparing", "generating"}:
                attempt_elapsed += max(0, time.time() - attempt_file.stat().st_mtime)
        size = self._size(identifier, directory)
        estimate = None
        if (
            self.history
            and summary.get("status") == "running"
            and run.get("status") == "running"
            and stage in remaining
        ):
            if self.forecast_due:
                retry_wait = progress.get("status") == "retry_wait"
                estimate = self.history.remaining(
                    size, remaining, 0 if retry_wait else attempt_elapsed,
                    generated=0 if retry_wait else generated, speed=None if retry_wait else speed,
                    seed=identifier, exclude=directory,
                )
                self.forecast_cache[identifier] = estimate
            else:
                estimate = self.forecast_cache.get(identifier)
        return {
            "packet_id": identifier,
            "label": (self.entries.get(identifier, {}).get("case_label")
                      or summary.get("case_directories", {}).get(identifier) or identifier),
            "stage": current,
            "completed_stages": len(completed),
            "total_stages": len(plan),
            "elapsed": age(run.get("continuation", {}).get("started_at", run.get("started_at"))),
            "stage_elapsed": seconds,
            "characters": progress.get("content_characters"),
            "reasoning_characters": progress.get("reasoning_characters"),
            "stream_status": progress.get("status"),
            "last_output_age": silence,
            "attempt": progress.get("attempt"),
            "estimate": estimate,
            "characters_per_second": speed,
        }

    def read(self) -> dict:
        summary = read_record(self.output / "summary.json")
        if not summary:
            return {"status": "waiting_for_records", "cases": []}
        if not self.entries:
            self.entries = {
                row["packet_id"]: row
                for row in read_record(self.output / "packets.json").get("entries", [])
            }
        if self.history is None:
            self.history = TimingHistory(self.output, summary)
        boundary = (
            summary.get("status"), len(summary.get("cases", [])),
            tuple(summary.get("active_packet_ids", [])),
        )
        self.forecast_due = (
            time.time() - self.forecast_at >= 10 or boundary != self.forecast_boundary
        )
        if self.forecast_due:
            self.history.add(self.output, summary)
        settings = summary.get("settings", {})
        plan = list(settings.get("translation_prompt_versions", {}))
        if settings.get("mode") in {"translate_then_verbalize", "verbalize"}:
            plan.append("verbalizer")
        experiment = read_record(self.output / "experiment.json")
        if isinstance(experiment.get("semantic_evaluation"), dict):
            plan.append("evaluation_reconstruction")
        continuation = summary.get("continuation")
        if continuation:
            plan = ["verbalizer"]
            if continuation.get("evaluation_protocol"):
                plan.append("evaluation_reconstruction")
        if self.forecast_due:
            self.forecast_boundary = boundary
        active = [
            {
                **self._case(identifier, summary, plan),
                "display_label": summary.get("case_directories", {}).get(identifier),
            }
            for identifier in summary.get("active_packet_ids", [])
        ]
        pending = summary.get("not_run_packet_ids", [])
        rows = summary.get("cases", [])
        unfinished = set(pending) | set(summary.get("active_packet_ids", []))
        completed = sum(row.get("status") == "completed" and row.get("packet_id") not in unfinished
                        for row in rows)
        interrupted = int(bool(summary.get("interrupted_case")))
        failed = sum(row.get("status") in {"failed", "interrupted", "invalid_input"}
                     for row in rows) + interrupted
        total = len(summary.get("case_directories", {}))
        estimate = None
        if summary.get("status") == "running":
            active_estimates = [case["estimate"] for case in active]
            if self.forecast_due:
                for identifier in pending:
                    case_plan = self.entries.get(identifier, {}).get("translation_stage_plan")
                    pending_plan = ([*case_plan, *[name for name in plan if name in {
                        "verbalizer", "evaluation_reconstruction",
                    }]] if case_plan else plan)
                    self.forecast_cache[identifier] = self.history.remaining(
                        self._size(identifier, None), pending_plan, 0, seed=identifier,
                    )
            pending_estimates = [self.forecast_cache.get(identifier) for identifier in pending]
            if active_estimates + pending_estimates and all(
                item is not None for item in active_estimates + pending_estimates
            ):
                estimate = batch_estimate(
                    active_estimates, pending_estimates, settings.get("concurrency", 1)
                )
        if continuation:
            elapsed = (continuation.get("elapsed_seconds", 0)
                       if continuation.get("status") != "running"
                       else age(continuation.get("started_at")))
        else:
            elapsed = (summary.get("elapsed_seconds", 0)
                       if summary.get("status") in TERMINAL else
                       summary.get("elapsed_before_session", 0)
                       + age(summary.get("session_started_at", summary.get("started_at"))))
        previous_forecast_at = self.forecast_at
        rate = (completed + failed) * 3600 / elapsed if elapsed > 0 else None
        finished_times = []
        for row in rows:
            directory = child_path(self.output, row.get("run_path"))
            value = self.history.finished.get(directory)
            if value:
                try:
                    finished_times.append(datetime.fromisoformat(value).timestamp())
                except (ValueError, TypeError):
                    pass
        recent = sorted(finished_times)[-10:]
        recent_rate = ((len(recent) - 1) * 3600 / (recent[-1] - recent[0])
                       if len(recent) >= 3 and recent[-1] > recent[0] else None)
        # A fallback forecasts terminal outcomes, not successful/faithful SRs.
        if (estimate is None and rate and len(rows) >= 3
                and summary.get("status") == "running"):
            center = len(unfinished) * 3600 / rate
            alternatives = [center]
            if recent_rate:
                alternatives.append(len(unfinished) * 3600 / recent_rate)
            estimate = Estimate(
                min(alternatives), max(alternatives), len(rows), center,
                notes=("throughput fallback; stage coverage incomplete",),
            )
        if self.forecast_due:
            now = time.time()
            previous = self.batch_forecast
            if (estimate and previous and estimate.typical is not None
                    and previous.typical is not None and estimate.samples >= 5
                    and not estimate.notes):
                projected = max(0.0, previous.typical - (now - previous_forecast_at))
                typical = min(estimate.high, max(
                    estimate.low, 0.5 * projected + 0.5 * estimate.typical,
                ))
                estimate = Estimate(estimate.low, estimate.high, estimate.samples,
                                    typical, estimate.draws, estimate.notes)
            self.batch_forecast = estimate
            self.forecast_at = now
            self.forecast_cache = {
                key: value for key, value in self.forecast_cache.items()
                if key in unfinished
            }
            active_keys = {(str(self._directory(key, summary)), case["stage"].removesuffix("_validation"),
                            case["attempt"]) for key, case in zip(
                                summary.get("active_packet_ids", []), active
                            )}
            self.stream_samples = {key: value for key, value in self.stream_samples.items()
                                   if key in active_keys}
        elif summary.get("status") == "running":
            estimate = self.batch_forecast
        return {
            "status": summary.get("status"),
            "translation_outcome_counts": summary.get("translation_outcome_counts"),
            "total": total,
            "completed": completed,
            "failed": failed,
            "pending": len(pending),
            "cases": active,
            "elapsed": elapsed,
            "estimate": estimate,
            "estimate_at": self.forecast_at,
            "cases_per_hour": rate,
            "recent_cases_per_hour": recent_rate,
            "input_characters": sum(self._size(key, None) for key in self.entries),
            "remaining_case_characters": sum(self._size(key, None) for key in unfinished),
            "recent_finished": [
                {**row, "display_label": summary.get("case_directories", {}).get(
                    row.get("packet_id"), row.get("case_label") or row.get("packet_id"),
                )}
                for row in rows if row.get("packet_id") not in unfinished
            ][-3:],
        }


def batch_estimate(
    active: list[Estimate], pending: list[Estimate], concurrency: int,
) -> Estimate:
    """Simulate the actual queue across worker slots using empirical duration draws."""
    def value(item: Estimate, index: int) -> float:
        if item.draws:
            return item.draws[index % len(item.draws)]
        return item.typical if item.typical is not None else (item.low + item.high) / 2

    outcomes = []
    for index in range(48):
        slots = [value(item, index) for item in active]
        slots.extend([0.0] * max(0, concurrency - len(slots)))
        heapq.heapify(slots)
        for item in pending:
            heapq.heapreplace(slots, slots[0] + value(item, index))
        outcomes.append(max(slots, default=0))
    items = active + pending
    return forecast(
        outcomes, min((item.samples for item in items), default=0),
        [note for item in items for note in item.notes],
    )
