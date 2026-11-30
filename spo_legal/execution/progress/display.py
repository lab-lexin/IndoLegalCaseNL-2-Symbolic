"""Dependency-free terminal progress for configured translation experiments."""

from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path
from threading import Event, Lock, Thread

from spo_legal.errors import InputError
from spo_legal.execution.progress.estimates import Estimate, read_record
from spo_legal.execution.progress.snapshot import TERMINAL, ExperimentSnapshot
from spo_legal.checks.outcome import TRANSLATION_OUTCOMES


def duration(seconds: float) -> str:
    seconds = max(0, int(seconds))
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours}h {minutes:02d}m" if hours else f"{minutes:02d}:{seconds:02d}"


def eta_text(estimate: Estimate | None, elapsed: float = 0) -> str:
    if estimate is None:
        return "learning; insufficient comparable stage history"
    typical = estimate.typical if estimate.typical is not None else (estimate.low + estimate.high) / 2
    return (
        f"~{duration(typical - elapsed)} remaining "
        f"| rough range {duration(estimate.low - elapsed)}-{duration(estimate.high - elapsed)} "
        f"| n={estimate.samples}"
    )


def clean(value: object) -> str:
    """Keep labels and IDs on one terminal line, without control sequences."""
    return " ".join("".join(char for char in str(value) if char.isprintable()).split())


def progress_lines(snapshot: dict) -> list[str]:
    if "total" not in snapshot:
        return ["Waiting for experiment progress records..."]
    total = snapshot["total"]
    forecast_age = max(0.0, time.time() - snapshot.get("estimate_at", time.time()))
    finished = snapshot["completed"] + snapshot["failed"]
    filled = min(20, int(20 * finished / total)) if total else 0
    lines = [
        f"Cases [{'#' * filled}{'-' * (20 - filled)}] {finished}/{total} finished "
        f"| {snapshot['completed']} successful | {snapshot['failed']} failed/interrupted",
        f"{snapshot['status']} | {len(snapshot['cases'])} active | {snapshot['pending']} pending "
        f"| elapsed {duration(snapshot['elapsed'])}",
    ]
    if snapshot["status"] in TERMINAL:
        lines.append("Batch ended; elapsed time and terminal outcomes above are final.")
    elif snapshot["status"] == "draining":
        lines.append(
            "Dispatch stopped; waiting for active cases to finish. No completion ETA."
        )
    else:
        estimate = snapshot["estimate"]
        lines.append("Batch ETA: " + eta_text(estimate, forecast_age))
        if estimate is not None:
            basis = snapshot.get("estimate_at", time.time())
            low = time.strftime("%d %b %H:%M", time.localtime(basis + estimate.low))
            high = time.strftime("%d %b %H:%M", time.localtime(basis + estimate.high))
            lines.append(f"Approximate finish window: {low}-{high} local time")
            if estimate.notes:
                lines.append("ETA note: " + "; ".join(estimate.notes))
    rate = snapshot.get("recent_cases_per_hour") or snapshot.get("cases_per_hour")
    if rate is not None:
        label = "recent" if snapshot.get("recent_cases_per_hour") else "overall"
        lines.append(f"Throughput: {rate:.1f} finished cases/hour ({label}, includes failed cases)")
    if snapshot.get("input_characters") is not None:
        lines.append(
            f"Source: {snapshot['input_characters']:,} chars total | "
            f"{snapshot['remaining_case_characters']:,} chars in unfinished cases"
        )
    counts = snapshot.get("translation_outcome_counts")
    if counts is not None:
        lines.extend([
            "",
            f"Translation | {counts['succeeded']} succeeded clean "
            f"| {counts['succeeded_with_findings']} succeeded with repairs/diagnostics",
            f"  {counts['failed_no_sr']} no SR | {counts['failed_final_sr']} final SR invalid",
        ])
    for case in snapshot["cases"]:
        lines.append("")
        lines.append(
            f"{clean(case.get('display_label') or case.get('label') or case['packet_id'])} "
            f"| {clean(case['stage'])} "
            f"| {case['completed_stages']}/{case['total_stages']} calls complete "
            f"| case elapsed {duration(case['elapsed'])}"
        )
        activity = (
            f"  {case['characters'] or 0:,} output chars; "
            f"{case['reasoning_characters'] or 0:,} reasoning chars"
        )
        speed = case.get("characters_per_second")
        if speed is not None:
            activity += f" | {speed:.1f} chars/s (recent, both channels)"
        if case["attempt"]:
            activity += f" | attempt {case['attempt']}"
        if case["last_output_age"] is not None:
            activity += f" | last data {case['last_output_age']:.0f}s ago"
        else:
            activity += " | awaiting first data"
        lines.append(activity)
        lines.append(
            f"  stage elapsed {duration(case['stage_elapsed'])} | Case ETA: "
            + eta_text(case["estimate"], forecast_age)
        )
    for row in snapshot.get("recent_finished", []):
        lines.append("")
        lines.append(
            f"Saved outcome: {clean(row.get('display_label') or row.get('case_label') or row.get('packet_id'))} "
            f"| {clean(row.get('status'))}"
        )
        report = row.get("translation_report") or {}
        outcome = report.get("outcome")
        if outcome in TRANSLATION_OUTCOMES:
            lines.append("  " + TRANSLATION_OUTCOMES[outcome])
        if row.get("failure_category"):
            lines.append(f"  Case failure: {clean(row['failure_category'])}")
    return lines


class LiveProgress:
    """CLI-only observer; display failures must never fail or retry model execution."""

    def __init__(self, mode: str = "auto"):
        self.mode = mode
        self.stream = sys.stderr
        self.terminal = mode == "auto" and self.stream.isatty()
        self.reader: ExperimentSnapshot | None = None
        self.stopped = Event()
        self.lock = Lock()
        self.thread: Thread | None = None
        self.failed = False
        self.lines = 0
        self.last_print = 0.0
        self.last_boundary = None

    def __call__(self, event: dict) -> None:
        if self.mode == "json":
            print(json.dumps(event, ensure_ascii=True), flush=True)
        elif event.get("event") == "batch_started":
            self.start(Path(event["output_dir"]))
        elif self.reader is None:
            # Evaluation-only experiments retain their existing event output.
            print(json.dumps(event, ensure_ascii=True), flush=True)

    def _warning(self) -> None:
        self.failed = True
        try:
            self.stream.write(
                "\nLive progress unavailable; execution and saved run records continue.\n"
            )
            self.stream.flush()
        except OSError:
            pass

    def start(self, output: Path) -> None:
        try:
            self.reader = ExperimentSnapshot(output)
            self.stream.write(f"Experiment artifacts: {output}\n")
            self.stream.flush()
            self.thread = Thread(target=self._observe, name="spo-progress", daemon=True)
            self.thread.start()
        except Exception:
            self._warning()

    def _observe(self) -> None:
        while not self.stopped.is_set() and not self.failed:
            self.refresh()
            self.stopped.wait(1)

    def refresh(self, *, final: bool = False) -> dict:
        try:
            with self.lock:
                if self.reader is None or self.failed:
                    return {}
                snapshot = self.reader.read()
                boundary = (
                    snapshot.get("status"),
                    snapshot.get("completed"),
                    snapshot.get("failed"),
                    tuple(
                        (case["packet_id"], case["stage"]) for case in snapshot["cases"]
                    ),
                )
                if (
                    not self.terminal
                    and not final
                    and boundary == self.last_boundary
                    and time.monotonic() - self.last_print < 15
                ):
                    return snapshot
                lines = progress_lines(snapshot)
                if self.terminal:
                    width, height = shutil.get_terminal_size((100, 30))
                    if len(lines) > height - 3:
                        lines = lines[: max(1, height - 4)] + [
                            "More active cases omitted on this screen; --progress plain shows all."
                        ]
                    if self.lines:
                        self.stream.write(f"\x1b[{self.lines}A")
                    for index in range(max(self.lines, len(lines))):
                        text = (
                            lines[index][: max(1, width - 1)]
                            if index < len(lines)
                            else ""
                        )
                        self.stream.write("\r\x1b[2K" + text + "\n")
                    surplus = max(0, self.lines - len(lines))
                    if surplus:
                        self.stream.write(f"\x1b[{surplus}A")
                    self.lines = len(lines)
                else:
                    stamp = time.strftime("%H:%M:%S")
                    self.stream.write(f"\n[{stamp}] " + "\n".join(lines) + "\n")
                self.stream.flush()
                self.last_print = time.monotonic()
                self.last_boundary = boundary
                return snapshot
        except Exception:
            self._warning()
            return {}

    def close(self) -> None:
        self.stopped.set()
        if self.thread is not None and self.thread.ident is not None:
            self.thread.join(timeout=2)
        if not self.failed:
            self.refresh(final=True)


def watch(output: Path, *, mode: str = "auto") -> int:
    """Observe an existing experiment. Ctrl-C stops this observer, never the run."""
    if not (output / "summary.json").is_file():
        raise InputError("experiment_summary_unavailable")
    if not isinstance(
        read_record(output / "summary.json").get("case_directories"), dict
    ):
        raise InputError("experiment_monitoring_requires_translation_batch")
    monitor = LiveProgress(mode)
    monitor.reader = ExperimentSnapshot(output)
    try:
        while True:
            snapshot = monitor.refresh()
            if monitor.failed:
                return 2
            if snapshot.get("status") in TERMINAL:
                return 0 if snapshot["status"] == "completed" else 2
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopped monitoring; the experiment was not stopped.", file=sys.stderr)
        return 0
