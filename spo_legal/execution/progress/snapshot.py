"""Read batch, case and streaming records without participating in execution."""

from __future__ import annotations

import heapq
import time
from datetime import datetime, timezone
from pathlib import Path

from spo_legal.execution.progress.estimates import (
    Estimate,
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
        if identifier not in self.directories:
            name = summary.get("case_directories", {}).get(identifier)
            if not name:
                return None
            base = child_path(self.output / "cases", name)
            paths = list(base.glob("*/run.json")) if base else []
            if len(paths) == 1:
                self.directories[identifier] = paths[0].parent
        return self.directories.get(identifier)

    def _case(self, identifier: str, summary: dict, plan: list[str]) -> dict:
        directory = self._directory(identifier, summary)
        run = read_record(directory / "run.json") if directory else {}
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
        remaining = [name for name in plan if name not in completed]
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
        size = self._size(identifier, directory)
        repairs = summary.get("settings", {}).get("enable_correction", False)
        estimate = None
        if (
            self.history
            and not repairs
            and summary.get("status") == "running"
            and run.get("status") == "running"
            and stage in remaining
        ):
            estimate = self.history.remaining(size, remaining, seconds)
        return {
            "packet_id": identifier,
            "label": self.entries.get(identifier, {}).get("case_label") or identifier,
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
        active = [
            self._case(identifier, summary, plan)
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
        if summary.get("status") == "running" and not settings.get("enable_correction"):
            active_estimates = [case["estimate"] for case in active]
            pending_estimates = [
                self.history.remaining(self._size(identifier, None), plan, 0)
                for identifier in pending
            ]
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
                       if summary.get("status") in TERMINAL else age(summary.get("started_at")))
        return {
            "status": summary.get("status"),
            "total": total,
            "completed": completed,
            "failed": failed,
            "pending": len(pending),
            "cases": active,
            "elapsed": elapsed,
            "estimate": estimate,
            "conditional": bool(settings.get("enable_correction")),
            "recent_finished": [row for row in rows if row.get("packet_id") not in unfinished][-3:],
        }


def batch_estimate(
    active: list[Estimate], pending: list[Estimate], concurrency: int
) -> Estimate:
    """Account for active work before assigning queued cases to the next free slot.

    Historical samples already match case concurrency. This is a rough scheduling
    forecast, not an assumption that doubling concurrency doubles throughput.
    """

    def schedule(bound: str) -> float:
        slots = [getattr(item, bound) for item in active]
        slots.extend([0.0] * max(0, concurrency - len(slots)))
        heapq.heapify(slots)
        for item in pending:
            heapq.heapreplace(slots, slots[0] + getattr(item, bound))
        return max(slots, default=0)

    return Estimate(
        schedule("low"),
        schedule("high"),
        min(item.samples for item in active + pending),
    )
