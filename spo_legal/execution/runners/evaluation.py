"""Run and record a standalone evaluation experiment."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic
from uuid import uuid4

from spo_legal.errors import InputError
from spo_legal.evaluation.aggregation import save_evaluation_reports
from spo_legal.evaluation.procedure import judge_pair
from spo_legal.models.contracts import CompletionFailure
from spo_legal.inputs.packets import translator_input
from spo_legal.evaluation.configuration import resolve_judge
from spo_legal.artifacts.layout import ARTIFACT_LAYOUT_VERSION
from spo_legal.artifacts.recorder import RunRecorder, write_json
from spo_legal.execution.reports.cases import evaluation_row
from spo_legal.execution.reports.usage import combine_usage, summarize_usage
from spo_legal.execution.runners.resume_folder import require_same_experiment, set_aside
from spo_legal.execution.scheduling import (
    CONCURRENT_PROVIDERS, run_concurrent_cases, validate_concurrency,
)


def original_source_text(packet: dict) -> str:
    """Join original selected reasoning verbatim, without injecting scope metadata."""
    passages = translator_input(packet)["passages"]
    return "\n\n".join(item["text"] for item in passages)


def _attach_origin_headings(pairs: list[dict], item: dict, root: Path) -> dict | None:
    """Saved pairs predating heading IDs take them from the origin run's packet, if any."""
    from spo_legal.config_values import project_path
    from spo_legal.evaluation.units import attach_headings
    from spo_legal.representation.schema import read_json

    if "origin_run" not in item or all("heading_passage_ids" in pair for pair in pairs):
        return None
    packet_path = project_path(item["origin_run"], root) / "01_inputs" / "packet.json"
    if not packet_path.is_file():
        return None
    added = attach_headings(pairs, read_json(packet_path))
    return {"path": str(packet_path), "sha256": hashlib.sha256(packet_path.read_bytes()).hexdigest(),
            "heading_passage_ids": added}


def execute_evaluation_experiment(
    config_file: Path,
    *,
    project_root: Path,
    env_file: Path | None = None,
    progress=None,
):
    """Run explicit saved text pairs once, incrementally saving every selected row."""
    from spo_legal.execution.results import BatchResult
    from spo_legal.config_values import require_fields, project_path, unique_fields, choose

    root = project_root.resolve()
    config_path = (root / config_file).resolve()
    raw = config_path.read_bytes()
    try:
        value = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
    except (ValueError, UnicodeError):
        raise InputError("unreadable_experiment_config") from None
    config = require_fields(
        value,
        required={"format_version", "operation", "experiment_id", "manifest", "evaluation"},
        optional={"purpose", "output_root", "execution"},
    )
    if type(config["format_version"]) is not int or config["format_version"] != 1:
        raise InputError("unsupported_experiment_config_version")
    choose(config["operation"], ("evaluate",))
    purpose = choose(config.get("purpose", "evaluation"), ("development", "evaluation"))
    identifier = config["experiment_id"]
    if not isinstance(identifier, str) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_-]*", identifier
    ):
        raise InputError("invalid_experiment_id")
    execution = require_fields(config.get("execution", {}), required=set(),
                               optional={"stop_on_failure", "concurrency"})
    stop = execution.get("stop_on_failure", False)
    if type(stop) is not bool:
        raise InputError("invalid_experiment_config_value")
    concurrency = execution.get("concurrency", 1)
    validate_concurrency(concurrency)
    environment = (root / env_file).resolve() if env_file is not None else None
    if environment is not None and not environment.is_file():
        raise InputError("experiment_env_file_unavailable")
    judge = resolve_judge(config["evaluation"], root=root, env_file=environment)
    if concurrency > 1 and judge.record.get("provider") not in CONCURRENT_PROVIDERS:
        raise InputError("concurrent_cases_require_supported_judge_provider")
    manifest_path = project_path(config["manifest"], root)
    manifest_raw = manifest_path.read_bytes()
    try:
        manifest = json.loads(manifest_raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
    except (ValueError, UnicodeError):
        raise InputError("invalid_evaluation_manifest") from None
    manifest = require_fields(manifest, required={"entries"}, optional=set())
    if not isinstance(manifest["entries"], list) or not manifest["entries"]:
        raise InputError("empty_evaluation_manifest")
    prepared = []
    seen = set()
    for item in manifest["entries"]:
        item = require_fields(
            item,
            required={"evaluation_id", "pair_file"},
            optional={"origin_run"},
        )
        key = item["evaluation_id"]
        if (not isinstance(key, str)
                or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", key)
                or key in seen):
            raise InputError("invalid_or_duplicate_evaluation_id")
        seen.add(key)
        prepared.append((
            item, project_path(item["pair_file"], root)
        ))
    from spo_legal.storage import preflight_storage, storage_path

    output = storage_path(project_path(config.get("output_root", "runs"), root) / purpose / identifier)
    keys = [item["evaluation_id"] for item, _ in prepared]
    prior_elapsed, resumes = 0.0, []
    if output.exists():
        # Same command again = resume in the same folder (same config and manifest only).
        require_same_experiment(output, config_path=config_path, manifest_path=manifest_path,
                                operation="evaluate")
        previous = json.loads((output / "summary.json").read_text(encoding="utf-8"))
        rows = previous["cases"]
        if [row["evaluation_id"] for row in rows] != keys:
            raise InputError("resume_manifest_mismatch")
        if previous.get("status") == "completed":
            aggregate = json.loads((output / "evaluation_summary.json").read_text(encoding="utf-8"))
            return BatchResult("completed", output, 0, {"cases": rows, "evaluation": aggregate})
        unfinished = [index for index, row in enumerate(rows) if row.get("status") != "completed"]
        moved, abandoned_usage = set_aside(output, [f"c{index + 1:04d}" for index in unfinished])
        for index in unfinished:
            rows[index] = {"evaluation_id": keys[index], "status": "not_run"}
        prior_elapsed = previous.get("elapsed_seconds") or 0.0
        resumes = previous.get("resumes", []) + [{
            "at": datetime.now(timezone.utc).isoformat(),
            "completed_before": len(rows) - len(unfinished),
            "abandoned_attempts": moved, "abandoned_usage": abandoned_usage,
        }]
    else:
        output.mkdir(parents=True, exist_ok=False)
        storage_report = preflight_storage(output)
        write_json(output / "experiment.json", {
            "operation": "evaluate", "configuration_sha256": hashlib.sha256(raw).hexdigest(),
            "storage_preflight": storage_report,
            "manifest_sha256": hashlib.sha256(manifest_raw).hexdigest(), "entries": manifest["entries"],
            "configuration_path": str(config_path), "manifest_path": str(manifest_path),
            "execution": {"stop_on_failure": stop, "concurrency": concurrency},
            "evaluation": judge.record,
        })
        rows = [{"evaluation_id": key, "status": "not_run"} for key in keys]
    started = monotonic()

    def save(status):
        aggregate = save_evaluation_reports(output, rows, protocol=judge.record)
        record = {"status": status, "cases": rows,
                  "evaluation_summary": "evaluation_summary.json", "usage": aggregate["usage"],
                  "elapsed_seconds": round(prior_elapsed + monotonic() - started, 3)}
        if resumes:
            # Usage of attempts set aside by a resume still counts toward cost.
            record["resumes"] = resumes
            record["usage_including_abandoned"] = combine_usage(
                [aggregate["usage"], *(item["abandoned_usage"] for item in resumes)])
        write_json(output / "summary.json", record)

    save("running")

    def start_case(work):
        index, item, _ = work
        rows[index]["status"] = "running"
        save("running")
        if progress:
            progress({"event": "evaluation_started", "evaluation_id": item["evaluation_id"]})

    def evaluate_case(work):
        """One case's own folder and judge requests; no shared summary writes (may run on a thread)."""
        index, item, pair_path = work
        run_id = uuid4().hex[:8]
        directory = output / "cases" / f"c{index + 1:04d}" / run_id
        directory.mkdir(parents=True, exist_ok=False)
        metadata = {"status": "running", "stage": "input", "mode": "evaluate",
                    "started_at": datetime.now(timezone.utc).isoformat(),
                    "artifact_layout_version": ARTIFACT_LAYOUT_VERSION,
                    "semantic_fidelity_assessed": False,
                    "evaluation": {"status": "running", "method": "reconstruction"},
                    "evaluation_origin": item, "artifacts": {}, "prompts": {}, "stages": {}}
        recorder = RunRecorder(directory, metadata)
        interrupted = False
        try:
            from spo_legal.checks.evaluation.pairs import validate_pairs

            pair_raw = pair_path.read_bytes()
            recorder.artifact("input", "element_pairs.json").write_bytes(pair_raw)
            pair_document = json.loads(pair_raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
            if not isinstance(pair_document, dict) or set(pair_document) != {"elements"}:
                raise InputError("element_pair_file_required")
            pairs = validate_pairs(pair_document["elements"])
            metadata["input_files"] = {
                "element_pairs": {"path": str(pair_path), "sha256": hashlib.sha256(pair_raw).hexdigest()},
            }
            heading_source = _attach_origin_headings(pairs, item, root)
            if heading_source is not None:
                metadata["input_files"]["heading_packet"] = heading_source
            judge_pair(pairs, judge=judge, recorder=recorder)
            metadata["status"] = "completed"
        except (
            InputError, CompletionFailure, OSError, UnicodeError,
            ValueError, TypeError, RecursionError, KeyboardInterrupt,
        ) as exc:
            interrupted = isinstance(exc, KeyboardInterrupt)
            diagnostic = (exc.diagnostic() if isinstance(exc, CompletionFailure)
                          else {"category": str(exc) if isinstance(exc, InputError)
                                else "interrupted" if interrupted else "evaluation_processing_failure"})
            evaluation_failure = {
                **metadata["evaluation"], "status": "failed", "method": "reconstruction"
            }
            metadata.update(
                status="interrupted" if interrupted else "failed",
                failure=diagnostic,
                evaluation=evaluation_failure,
            )
            write_json(directory / "failure.json", diagnostic)
        finally:
            metadata["finished_at"] = datetime.now(timezone.utc).isoformat()
            metadata["usage"] = summarize_usage(metadata["stages"])
            recorder.save()
        return directory, metadata, interrupted

    def finish_case(work, outcome) -> bool:
        """Coordinator only: record the row and say whether dispatch must stop."""
        index, item, _ = work
        directory, metadata, interrupted = outcome
        rows[index] = evaluation_row(
            item["evaluation_id"], metadata,
            run_path=directory.relative_to(output).as_posix(),
        )
        save("running")
        if progress:
            progress({"event": "evaluation_finished", **{k: rows[index].get(k) for k in ("evaluation_id", "status", "overall")}})
        completion = metadata.get("failure", {}).get("completion_metadata", {})
        uncertain_request = completion.get("request_state") == "uncertain"
        return interrupted or uncertain_request or (stop and metadata["status"] == "failed")

    work_items = [(index, item, pair_path) for index, (item, pair_path) in enumerate(prepared)
                  if rows[index].get("status") != "completed"]
    if concurrency > 1:
        def worker_failed(work, error):
            index, item, _ = work
            rows[index] = {"evaluation_id": item["evaluation_id"], "status": "failed",
                           "failure_category": "case_worker_failed"}
            save("running")

        if run_concurrent_cases(
            work_items, concurrency=concurrency, worker=evaluate_case,
            on_start=start_case, on_result=finish_case, on_error=worker_failed,
            on_interrupt=lambda: save("running"),
        ):
            save("interrupted")
            raise KeyboardInterrupt
    else:
        for work in work_items:
            start_case(work)
            outcome = evaluate_case(work)
            stopped = finish_case(work, outcome)
            if outcome[2]:
                save("interrupted")
                raise KeyboardInterrupt
            if stopped:
                break
    complete = all(row["status"] == "completed" for row in rows)
    save("completed" if complete else "failed")
    aggregate = json.loads((output / "evaluation_summary.json").read_text(encoding="utf-8"))
    return BatchResult(
        "completed" if complete else "failed", output, 0 if complete else 2,
        {"cases": rows, "evaluation": aggregate},
    )
