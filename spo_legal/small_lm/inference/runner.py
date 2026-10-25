"""Run prepared chat requests without owning translation prompts, SR rules, or repair."""

from __future__ import annotations

import math
import statistics
import threading
import time
from pathlib import Path

from .client import Endpoint
from .config import generation_body, keys
from .records import (
    EngineError,
    RunLock,
    elapsed,
    fingerprint,
    linux_required,
    read_json,
    utc_now,
    write_json,
)


def normalized_usage(usage: dict | None) -> dict:
    usage = usage if isinstance(usage, dict) else {}
    prompt_details = usage.get("prompt_tokens_details") or {}
    output_details = usage.get("completion_tokens_details") or {}
    prompt_details = prompt_details if isinstance(prompt_details, dict) else {}
    output_details = output_details if isinstance(output_details, dict) else {}
    values = {
        "input_tokens": usage.get("prompt_tokens"),
        "output_tokens": usage.get("completion_tokens"),
        "cached_input_tokens": prompt_details.get("cached_tokens"),
        "thinking_tokens": output_details.get("reasoning_tokens"),
        "total_tokens": usage.get("total_tokens"),
    }
    return {
        key: value if type(value) is int and value >= 0 else None
        for key, value in values.items()
    }


def estimate_remaining(rows: list[dict]) -> dict:
    """Heuristic range from recent matching-stage requests, not a confidence interval."""
    history = [row for row in rows if row["status"] == "completed"][-12:]
    remaining = [row for row in rows if row["status"] in {"pending", "running"}]
    if not remaining:
        return {"seconds": 0, "range_seconds": [0, 0], "method": "finished"}
    estimates, lows, highs = [], [], []
    for row in remaining:
        comparable = [
            item
            for item in history
            if item["generation_sha256"] == row["generation_sha256"]
            and item.get("stage") == row.get("stage")
        ]
        if len(comparable) < 2 or row.get("prompt_tokens") is None:
            return {"seconds": None, "range_seconds": None, "method": "warming_up"}
        comparable.sort(
            key=lambda item: abs(
                math.log(max(item["prompt_tokens"], 1) / max(row["prompt_tokens"], 1))
            )
        )
        durations = [item["attempts"][-1]["wall_seconds"] for item in comparable[:4]]
        current_elapsed = row.get("progress", {}).get("elapsed_seconds", 0)
        estimates.append(max(0, statistics.median(durations) - current_elapsed))
        lows.append(max(0, min(durations) - current_elapsed))
        highs.append(max(0, max(durations) - current_elapsed))
    return {
        "seconds": round(sum(estimates)),
        "range_seconds": [round(sum(lows)), round(sum(highs))],
        "method": "recent_same_stage_and_generation_nearest_input_length",
    }


def display(record: dict) -> str:
    rows = record.get("requests", [])
    current = next((row for row in rows if row["status"] == "running"), None)
    completed = sum(row["status"] == "completed" for row in rows)
    incomplete = sum(row["status"] == "incomplete" for row in rows)
    eta = record.get("eta", {})
    bounds = eta.get("range_seconds")
    eta_text = (
        f"{bounds[0] / 60:.1f}-{bounds[1] / 60:.1f} min" if bounds else "estimating"
    )
    lines = [
        f"{record['status']} | generation finished {completed + incomplete}/{len(rows)} | "
        f"incomplete {incomplete} | ETA {eta_text}"
    ]
    if current:
        progress = current.get("progress", {})
        last = progress.get("last_output_at", "none yet")
        lines.append(
            f"request {current['id']} | stage {current.get('stage') or 'unspecified'} | "
            f"elapsed {progress.get('elapsed_seconds', 0):.0f}s | last output {last}"
        )
    return "\n".join(lines)


def run_requests(
    profile: dict,
    server_run: Path,
    inputs: Path,
    directory: Path,
    *,
    resume: bool = False,
    retry_incomplete: bool = False,
) -> dict:
    """Resume completed requests by identity; retries of unfinished requests are explicit."""
    linux_required()
    source = read_json(inputs)
    keys(source, {"requests"})
    if not isinstance(source["requests"], list) or not source["requests"]:
        raise EngineError("nonempty_prepared_requests_required")
    bodies = [generation_body(profile, row) for row in source["requests"]]
    ids = [row["id"] for row in source["requests"]]
    if len(set(ids)) != len(ids):
        raise EngineError("duplicate_request_ids")
    endpoint = Endpoint(server_run)
    if endpoint.profile_sha256 != fingerprint(profile):
        raise EngineError("profile_does_not_match_running_server")
    if resume:
        if not directory.is_dir():
            raise EngineError("resume_directory_missing")
    else:
        directory.mkdir(parents=True, exist_ok=False, mode=0o700)
    with RunLock(directory / "batch.lock"), RunLock(server_run / "request_runner.lock"):
        endpoint.require_idle()
        record_path = directory / "batch.json"
        if resume:
            record = read_json(record_path)
            if (
                record.get("kind") != "spo_prepared_requests_v1"
                or record.get("inputs_sha256") != fingerprint(source)
                or record.get("profile_sha256") != fingerprint(profile)
            ):
                raise EngineError("resume_condition_mismatch")
            if (
                any(
                    row["status"] in {"running", "failed", "interrupted", "incomplete"}
                    for row in record["requests"]
                )
                and not retry_incomplete
            ):
                raise EngineError(
                    "unfinished_requests_require_explicit_retry_incomplete"
                )
            for row in record["requests"]:
                if row["status"] != "completed":
                    row["status"] = "pending"
        else:
            record = {
                "kind": "spo_prepared_requests_v1",
                "started_at": utc_now(),
                "inputs_sha256": fingerprint(source),
                "profile_sha256": fingerprint(profile),
                "status": "preparing",
                "semantic_quality_assessed": False,
                "requests": [
                    {
                        "id": row["id"],
                        "case_id": row.get("case_id"),
                        "stage": row.get("stage"),
                        "status": "pending",
                        "prompt_tokens": None,
                        "attempts": [],
                        "generation_sha256": fingerprint(
                            {
                                key: value
                                for key, value in body.items()
                                if key != "messages"
                            }
                        ),
                    }
                    for row, body in zip(source["requests"], bodies)
                ],
            }
            write_json(directory / "inputs.json", source)
            write_json(directory / "profile.json", profile)
        record.update(
            status="tokenizing",
            server_id=endpoint.server_id,
            last_started_at=utc_now(),
            failure_category=None,
        )
        state_lock = threading.RLock()
        stop_heartbeat = threading.Event()
        active = None
        started = time.monotonic()

        def save():
            with state_lock:
                record["heartbeat_at"] = utc_now()
                if record["status"] in {"failed", "interrupted"}:
                    record["eta"] = {
                        "seconds": None,
                        "range_seconds": None,
                        "method": "not_running",
                    }
                else:
                    record["eta"] = estimate_remaining(record["requests"])
                write_json(record_path, record)

        def heartbeat():
            while not stop_heartbeat.wait(
                profile["monitoring"]["sample_interval_seconds"]
            ):
                try:
                    with state_lock:
                        if active is not None:
                            active["progress"]["elapsed_seconds"] = elapsed(started)
                        save()
                        print(display(record), flush=True)
                except (EngineError, OSError):
                    with state_lock:
                        record["monitoring_error"] = "progress_persistence_failed"
                    stop_heartbeat.set()

        save()
        worker = threading.Thread(
            target=heartbeat, name="inference-progress", daemon=True
        )
        worker.start()
        try:
            # Exact server-side template/tokenization is checked before any generation.
            for row, body in zip(record["requests"], bodies):
                if row["status"] == "completed":
                    continue
                tokenization = endpoint.tokenize(body)
                with state_lock:
                    row["prompt_tokens"] = tokenization["count"]
                token_dir = directory / "requests" / row["id"]
                token_dir.mkdir(parents=True, exist_ok=True)
                write_json(token_dir / "tokenization.json", tokenization)
                if (
                    tokenization["count"] + body["max_tokens"]
                    > profile["server"]["max_model_len"]
                ):
                    raise EngineError(
                        "prompt_and_output_budget_exceed_context_no_truncation"
                    )
                save()
            with state_lock:
                record["status"] = "running"
            for row, body in zip(record["requests"], bodies):
                if row["status"] == "completed":
                    continue
                endpoint.require_idle()
                attempt_dir = (
                    directory
                    / "requests"
                    / row["id"]
                    / f"attempt_{len(row['attempts']) + 1:03d}"
                )
                attempt_dir.mkdir(exist_ok=False)
                write_json(attempt_dir / "request.json", body)
                started = time.monotonic()
                with state_lock:
                    active = row
                    row.update(status="running", progress={"elapsed_seconds": 0})
                    row["attempts"].append(
                        {
                            "started_at": utc_now(),
                            "status": "running",
                            "server_id": endpoint.server_id,
                            "directory": attempt_dir.relative_to(directory).as_posix(),
                        }
                    )
                save()
                last_save = 0.0

                def progress(values):
                    nonlocal last_save
                    with state_lock:
                        if record.get("monitoring_error"):
                            raise EngineError("progress_persistence_failed")
                        old = row["progress"]
                        changed = any(
                            values.get(key, 0) != old.get(key, 0)
                            for key in ["content_characters", "reasoning_characters"]
                        )
                        row["progress"] = {**old, **values}
                        if changed:
                            row["progress"]["last_output_at"] = utc_now()
                        if time.monotonic() - last_save >= 1:
                            save()
                            last_save = time.monotonic()

                result = endpoint.stream(
                    body, attempt_dir, profile["request"], progress
                )
                if record.get("monitoring_error"):
                    raise EngineError("progress_persistence_failed")
                write_json(attempt_dir / "response.json", result)
                (attempt_dir / "response.txt").write_text(
                    result["text"], encoding="utf-8"
                )
                (attempt_dir / "reasoning.txt").write_text(
                    result["reasoning"], encoding="utf-8"
                )
                with state_lock:
                    row["status"] = "completed" if result["complete"] else "incomplete"
                    row["attempts"][-1].update(
                        status=row["status"],
                        finished_at=utc_now(),
                        wall_seconds=elapsed(started),
                        finish_reason=result["finish_reason"],
                        normalized_usage=normalized_usage(result["usage"]),
                    )
                    active = None
                save()
                print(display(record), flush=True)
            with state_lock:
                record["status"] = (
                    "completed"
                    if all(row["status"] == "completed" for row in record["requests"])
                    else "completed_with_incomplete_generations"
                )
        except BaseException as error:
            category = (
                str(error)
                if isinstance(error, EngineError)
                else "request_" + type(error).__name__
            )
            with state_lock:
                record.update(
                    status="interrupted"
                    if isinstance(error, KeyboardInterrupt)
                    else "failed",
                    failure_category=category,
                )
                if active is not None:
                    active["status"] = record["status"]
                    active["attempts"][-1].update(
                        status=active["status"],
                        failure_category=category,
                        finished_at=utc_now(),
                        wall_seconds=elapsed(started),
                        server_cancellation_confirmed=False,
                    )
            raise
        finally:
            stop_heartbeat.set()
            worker.join(timeout=10)
            with state_lock:
                record["finished_at"] = utc_now()
            save()
        return record
