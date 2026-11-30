"""Append reconstruction/judgment to selected existing cases, never translation."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from time import monotonic

from spo_legal.errors import InputError
from spo_legal.evaluation.aggregation import save_evaluation_reports
from spo_legal.models.contracts import CompletionFailure
from spo_legal.reconstruction.procedure import reconstruct
from spo_legal.reconstruction.prompts import VERBALIZER_PROMPT_VERSION
from spo_legal.checks.final_sr.structure import semantic_core
from spo_legal.representation.schema import read_json
from spo_legal.storage import atomic_write, preflight_storage, storage_path
from spo_legal.execution.results import BatchResult
from spo_legal.models.calls import RecordedCalls
from spo_legal.evaluation.procedure import judge_pair
from spo_legal.execution.reports.cases import evaluation_row
from spo_legal.evaluation.units import source_elements
from spo_legal.artifacts.layout import stage_directory
from spo_legal.artifacts.recorder import RunRecorder, write_json
from spo_legal.execution.reports.usage import combine_usage, summarize_usage


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def continue_reconstruction(
    *, output: Path, identifier: str, entries: list, runtime, judge,
    temperature: float, allowance: int, controls: dict, stop_on_failure: bool,
    config_path: Path, manifest_path: Path, model: dict, progress=None,
) -> BatchResult:
    """Append once to a terminal batch; reject existing downstream work before calls.

    Original summaries/run metadata are snapshotted before changes. Translation,
    source packets and final SRs stay in their existing locations and are never copied
    or regenerated. Partial downstream attempts require explicit researcher review.
    """
    summary_path = output / "summary.json"
    if not summary_path.is_file():
        raise InputError("continuation_batch_unavailable")
    # Exclusive claim also protects the all-case preflight from another continuation.
    lock = output / ".reconstruction.lock"
    try:
        claim = lock.open("x", encoding="utf-8")
    except FileExistsError:
        raise InputError("reconstruction_continuation_locked") from None
    try:
        with claim:
            claim.write(identifier)
            claim.flush()
            return _continue_locked(
                output=output, identifier=identifier, entries=entries, runtime=runtime,
                judge=judge, temperature=temperature, allowance=allowance, controls=controls,
                stop_on_failure=stop_on_failure, config_path=config_path,
                manifest_path=manifest_path, model=model, progress=progress,
            )
    finally:
        lock.unlink()


def _continue_locked(
    *, output, identifier, entries, runtime, judge, temperature, allowance, controls,
    stop_on_failure, config_path, manifest_path, model, progress,
) -> BatchResult:
    summary = read_json(output / "summary.json")
    if summary.get("status") not in {"completed", "failed", "interrupted"}:
        raise InputError("continuation_requires_terminal_batch")
    if summary.get("active_packet_ids"):
        raise InputError("continuation_batch_has_active_cases")
    audit_dir = output / "continuations" / identifier
    if audit_dir.exists():
        raise InputError("continuation_already_started")
    rows = {row["packet_id"]: row for row in summary["cases"]}
    prepared = []
    for entry, paths in entries:
        paths = {name: storage_path(path) for name, path in paths.items()}
        key = entry["packet_id"]
        row = rows.get(key)
        if row is None or row.get("status") != "completed":
            raise InputError("continuation_requires_completed_translation")
        directory = output / row["run_path"]
        if not directory.resolve().is_relative_to((output / "cases").resolve()):
            raise InputError("continuation_case_outside_batch")
        if paths["representation_file"].resolve() != (directory / "05_final/representation.json").resolve():
            raise InputError("continuation_representation_mismatch")
        if "packet_file" not in paths or paths["packet_file"].resolve() != (directory / "01_inputs/packet.json").resolve():
            raise InputError("continuation_packet_mismatch")
        if "translation_directory" in paths and paths["translation_directory"].resolve() != (directory / "02_translation").resolve():
            raise InputError("continuation_translation_mismatch")
        recorder = RunRecorder.open_existing(directory)
        run = recorder.metadata
        if run.get("artifact_layout_version") not in {7, 8, 9}:
            raise InputError("continuation_requires_current_artifact_layout")
        if run.get("status") != "completed" or run.get("mode") != "translate_only":
            raise InputError("continuation_requires_translation_only_case")
        # Refuse to overwrite successful, failed, interrupted or partially written work.
        for stage in ("verbalizer", "evaluation_reconstruction"):
            folder = directory / stage_directory(stage, layout_version=run["artifact_layout_version"])
            if stage in run.get("stages", {}) or folder.exists():
                raise InputError("continuation_downstream_artifacts_exist")
        if (directory / "05_final/reconstruction.txt").exists():
            raise InputError("continuation_reconstruction_exists")
        core = semantic_core(read_json(paths["representation_file"]))
        source = source_elements(read_json(paths["packet_file"]), core) if judge else None
        prepared.append((key, recorder, core, source))
    if judge and any((output / name).exists() for name in (
        "evaluation_summary.json", "evaluation_records.json", "evaluation_cases.csv",
    )):
        raise InputError("continuation_evaluation_reports_exist")
    preflight_storage(output)
    audit_dir.mkdir(parents=True, exist_ok=False)
    (audit_dir / "cases").mkdir()
    # Byte snapshots preserve the exact terminal evidence before metadata is extended.
    atomic_write(audit_dir / "summary.before.json", (output / "summary.json").read_bytes())
    for key, recorder, _, _ in prepared:
        atomic_write(audit_dir / "cases" / f"{key}.json", (recorder.directory / "run.json").read_bytes())
    atomic_write(audit_dir / "config.json", config_path.read_bytes())
    atomic_write(audit_dir / "manifest.json", manifest_path.read_bytes())
    continuation = {
        "id": identifier, "status": "running", "started_at": _now(),
        "selected_packet_ids": [key for key, *_ in prepared],
        "translation_model_calls": 0, "model": model,
        "request_policy": runtime.request_policy, "generation_controls": controls,
        "verbalizer_prompt": VERBALIZER_PROMPT_VERSION,
        "evaluation_protocol": judge.record if judge else None,
        "original_metadata": audit_dir.relative_to(output).as_posix(),
    }
    summary.update(status="running", active_packet_ids=[],
                   not_run_packet_ids=list(continuation["selected_packet_ids"]),
                   continuation=continuation)
    reports = [{"evaluation_id": key, "status": "not_run"} for key, *_ in prepared]
    started = monotonic()
    prior_elapsed = summary.get("elapsed_seconds", 0)

    def save() -> None:
        continuation["elapsed_seconds"] = round(monotonic() - started, 3)
        summary["elapsed_seconds"] = round(prior_elapsed + continuation["elapsed_seconds"], 3)
        summary["usage"] = combine_usage(row["usage"] for row in summary["cases"])
        write_json(output / "summary.json", summary)
        write_json(audit_dir / "record.json", continuation)
        if judge:
            save_evaluation_reports(output, reports, protocol=judge.record)

    save()
    if progress:
        progress({"event": "batch_started", "output_dir": str(output)})
    outcomes = []
    try:
        for index, (key, recorder, core, source) in enumerate(prepared):
            summary["not_run_packet_ids"].remove(key)
            summary["active_packet_ids"] = [key]
            rows[key]["status"] = "running"
            run = recorder.metadata
            run.update(status="running", stage="input", mode="translate_then_verbalize",
                       reconstruction_outcome="not_started", reconstruction_kind="model_reconstruction",
                       evaluation={"status": "not_run" if judge else "not_requested"})
            run["continuation"] = {"id": identifier, "started_at": _now()}
            run["prompt_versions"]["verbalizer"] = VERBALIZER_PROMPT_VERSION
            recorder.save()
            save()
            if progress:
                progress({"event": "case_started", "packet_id": key})
            try:
                calls = RecordedCalls(recorder, runtime, temperature=temperature,
                                      max_output_tokens=allowance, output_mode="text",
                                      generation_controls=controls)
                candidate = reconstruct(core, recorder=recorder, calls=calls)
                if judge:
                    judge_pair(source, candidate, judge=judge, recorder=recorder)
                run.update(status="completed", stage="complete")
            except BaseException as error:
                if isinstance(error, CompletionFailure):
                    failure = error.diagnostic()
                else:
                    failure = {"category": str(error) if isinstance(error, InputError)
                               else "interrupted" if isinstance(error, KeyboardInterrupt)
                               else "continuation_processing_failure",
                               "exception_type": type(error).__name__}
                run.update(status="interrupted" if isinstance(error, KeyboardInterrupt) else "failed",
                           failure=failure)
                if judge and run["evaluation"]["status"] == "not_run":
                    run["evaluation"] = {"status": "skipped", "reason": "reconstruction_failed"}
                write_json(recorder.directory / "failure.json", {"stage": run["stage"], **failure})
                if not isinstance(error, (InputError, CompletionFailure, OSError, ValueError, TypeError, RecursionError)):
                    raise
            finally:
                run["finished_at"] = _now()
                run["continuation"].update(status=run["status"], finished_at=run["finished_at"])
                run["usage"] = summarize_usage(run["stages"])
                recorder.save()
                rows[key].update(status=run["status"], usage=run["usage"],
                                 mode=run["mode"], reconstruction_outcome=run["reconstruction_outcome"],
                                 requested_models=run.get("requested_models"),
                                 failure_category=run.get("failure", {}).get("category"),
                                 evaluation=run["evaluation"])
                if judge:
                    reports[index] = evaluation_row(key, run, run_path=rows[key]["run_path"])
                summary["active_packet_ids"] = []
                save()
            outcomes.append(run["status"])
            if progress:
                progress({"event": "case_finished", "case": rows[key]})
            uncertain = any(value.get("completion_metadata", value).get("request_state") == "uncertain"
                            for stage, value in run["stages"].items()
                            if stage == "verbalizer" or stage.startswith("evaluation_reconstruction"))
            if uncertain or (stop_on_failure and run["status"] != "completed"):
                break
    except BaseException:
        continuation["status"] = "interrupted"
        raise
    finally:
        completed = len(outcomes) == len(prepared) and all(value == "completed" for value in outcomes)
        if continuation["status"] == "running":
            continuation["status"] = "completed" if completed else "failed"
        continuation["finished_at"] = _now()
        summary["finished_at"] = continuation["finished_at"]
        # The original failed translation is still failed, even if continuation succeeds.
        summary["status"] = "completed" if (
            not summary["not_run_packet_ids"]
            and all(row["status"] == "completed" for row in summary["cases"])
        ) else "failed"
        save()
    return BatchResult(continuation["status"], output, 0 if completed else 2, summary)
