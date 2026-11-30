"""Shared manifest-based batch execution and aggregate experiment records."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic
from typing import Any

from spo_legal.artifacts.recorder import write_json
from spo_legal.errors import InputError
from spo_legal.execution.reports.cases import case_summary_row, evaluation_row
from spo_legal.checks.outcome import no_candidate_report
from spo_legal.execution.reports.translation import translation_outcome_counts
from spo_legal.execution.reports.usage import combine_usage, summarize_usage
from spo_legal.execution.results import BatchResult
from spo_legal.execution.resume import (
    attempt_usage,
    attempts,
    claim,
    queue_entries,
    setup_contract,
    terminal,
    verify_contract,
)
from spo_legal.execution.runners.case import execute
from spo_legal.execution.scheduling import (
    CONCURRENT_PROVIDERS,
    run_concurrent_cases,
    validate_concurrency,
)
from spo_legal.models.contracts import (
    DEFAULT_MAX_OUTPUT_TOKENS,
    DEFAULT_REQUEST_TIMEOUT,
    DEFAULT_TEMPERATURE,
    ModelRuntime,
    validate_max_output_tokens,
    validate_temperature,
)
from spo_legal.models.generation import (
    read_generation_controls,
    validate_generation_controls,
    validate_stage_generation_controls,
)
from spo_legal.models.runtime import MODEL_PROVIDERS, create_model_runtime
from spo_legal.checks.inputs.packet import check_manifest
from spo_legal.inputs.packets import read_manifest
from spo_legal.reconstruction.prompts import VERBALIZER_PROMPT_VERSION
from spo_legal.representation.schema import read_json
from spo_legal.translation.settings import stops_batch_on_failure, validate_validation_mode
from spo_legal.translation.registry import TRANSLATION_WORKFLOWS, get_translation_workflow

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _save_summary(output: Path, summary: dict) -> None:
    summary["translation_outcome_counts"] = translation_outcome_counts(summary)
    write_json(output / "summary.json", summary)


def stage_plan_entry(system, packet_path: Path) -> dict:
    """Record per-packet stage IDs only for workflows whose stages vary (b1)."""
    plan = system.stage_plan(read_json(packet_path))
    return {} if plan is None else {"translation_stage_plan": list(plan)}


def execute_batch(*, output_dir: Path, continuable: bool = False, **options) -> BatchResult:
    """Exclusively own the batch; compatibility is checked before changing records."""
    from spo_legal.storage import storage_path

    output = storage_path(output_dir)
    with claim(output):
        return _execute_batch(output_dir=output, continuable=continuable, **options)


def _execute_batch(
    *,
    manifest_file: Path,
    output_dir: Path,
    project_root: Path | None = None,
    provider: str = "gemini",
    translation_system: str = "direct",
    validation_mode: str = "observe",
    env_file: Path | None = None,
    translator_model: str | None = None,
    verbalizer_model: str | None = None,
    translation_only: bool = False,
    temperature: float = DEFAULT_TEMPERATURE,
    max_output_tokens: int | str | None = None,
    prompt_style: str = "few-shot",
    stop_on_failure: bool | None = None,
    progress: Callable[[dict[str, Any]], None] | None = None,
    connection_file: Path | None = None,
    generation_controls: dict[str, Any] | None = None,
    stage_generation_controls: dict[str, dict[str, Any]] | None = None,
    request_timeout: float = DEFAULT_REQUEST_TIMEOUT,
    output_mode: str = "schema",
    model_runtime: ModelRuntime | None = None,
    experiment_record: dict[str, Any] | None = None,
    concurrency: int = 1,
    judge_configuration=None,
    continuable: bool = False,
) -> BatchResult:
    """Run a checked selection without CLI parsing or implicit console output.

    Preflight/I/O errors propagate to the caller. Individual case failures are retained
    and follow stop_on_failure. Staged observation can consume usable failed checks;
    malformed/dependency failures still block the dependent stages.
    """
    started = monotonic()
    project_root = PROJECT_ROOT if project_root is None else project_root
    validate_concurrency(concurrency)
    if judge_configuration is not None and translation_only:
        raise InputError("reconstruction_required_for_evaluation")
    if (
        concurrency > 1
        and judge_configuration is not None
        and judge_configuration.runtime.provider not in CONCURRENT_PROVIDERS
    ):
        raise InputError("concurrent_cases_require_supported_judge_provider")
    if concurrency > 1 and provider not in CONCURRENT_PROVIDERS:
        raise InputError("concurrent_cases_require_supported_provider")
    system = get_translation_workflow(translation_system)
    if max_output_tokens is None:
        max_output_tokens = getattr(
            system, "default_max_output_tokens", DEFAULT_MAX_OUTPUT_TOKENS
        )
    validate_max_output_tokens(max_output_tokens, allow_remaining_context=provider == "chat_endpoint")
    validate_validation_mode(validation_mode, translation_system)
    stop_on_failure = (
        stops_batch_on_failure(translation_system) if stop_on_failure is None else stop_on_failure
    )
    validate_temperature(temperature)
    generation_controls = validate_generation_controls(generation_controls or {})
    stage_generation_controls = validate_stage_generation_controls(stage_generation_controls or {})
    if output_mode not in {"schema", "json"}:
        raise InputError("invalid_output_mode")
    if connection_file is not None and provider not in {"chat_endpoint", "openrouter"}:
        raise InputError("connection_config_requires_chat_endpoint")
    if model_runtime is not None and (
        model_runtime.provider != provider or connection_file is not None
    ):
        raise InputError("incompatible_model_runtime")
    runtime = model_runtime or (
        create_model_runtime(
            provider,
            connection_file=connection_file,
            env_file=env_file,
            translator_model=translator_model,
            verbalizer_model=verbalizer_model,
            verbalizer_enabled=not translation_only,
            request_timeout=request_timeout,
        )
        if provider in {"chat_endpoint", "openrouter"}
        else None
    )
    manifest = read_manifest(manifest_file, project_root)
    provenance = check_manifest(manifest, project_root)
    packet_ids = [entry["packet_id"] for entry in manifest["entries"]]
    if len(packet_ids) != len(set(packet_ids)):
        raise InputError("duplicate_batch_packet_id")
    if experiment_record is not None and any(
        not isinstance(entry, dict)
        or not isinstance(entry.get("packet_id"), str)
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", entry["packet_id"])
        for entry in manifest["entries"]
    ):
        raise InputError("invalid_experiment_packet_id")
    from spo_legal.storage import preflight_storage, storage_path

    output = storage_path(output_dir)
    resuming = output.exists()
    contract = None
    if continuable:
        if experiment_record is None or not translation_only:
            raise InputError("continuable_requires_configured_translation_only")
        if not provenance["valid"]:
            raise InputError("resume_packet_selection_invalid")
        contract = setup_contract(project_root, experiment_record, manifest,
                                  runtime.request_policy if runtime is not None else {})
    if resuming:
        if not continuable:
            raise InputError("experiment_output_exists")
        verify_contract(output / "resume_contract.json", contract)
    else:
        output.mkdir(parents=True, exist_ok=False)
    storage_report = preflight_storage(output)
    case_root = output / "cases" if experiment_record is not None else output
    case_names = {identifier: f"c{index:04d}" for index, identifier in enumerate(packet_ids, 1)}
    if experiment_record is not None and not resuming:
        if contract is not None:
            write_json(output / "resume_contract.json", contract)
        write_json(output / "experiment.json", experiment_record)
        write_json(
            output / "packets.json",
            {
                "selection_input": {
                    "path": str(manifest_file),
                    "sha256": hashlib.sha256(manifest_file.read_bytes()).hexdigest(),
                },
                "split": manifest.get("split", "unspecified"),
                "selection_name": manifest.get("selection_name"),
                "entries": [
                    {
                        **entry,
                        "case_directory": case_names[entry["packet_id"]],
                        **stage_plan_entry(system, project_root / entry["packet_path"]),
                        "packet_sha256": hashlib.sha256(
                            (project_root / entry["packet_path"]).read_bytes()
                        ).hexdigest(),
                    }
                    for entry in manifest["entries"]
                ]
                if provenance["valid"]
                else manifest["entries"],
            },
        )
    write_json(output / "packet_validation.json", provenance)
    if not provenance["valid"]:
        if experiment_record is not None:
            write_json(
                output / "summary.json",
                {
                    "status": "invalid_input",
                    "cases": [],
                    "not_run_packet_ids": [
                        entry.get("packet_id") for entry in manifest["entries"]
                    ],
                    "usage": combine_usage([]),
                },
            )
        return BatchResult("invalid_input", output, 2, None)

    summary = {
        "status": "running",
        "storage_preflight": storage_report,
        "case_directories": case_names,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "split": manifest.get("split", "unspecified"),
        "selection_name": manifest.get("selection_name"),
        "selection_input": {
            "path": str(manifest_file),
            "sha256": hashlib.sha256(manifest_file.read_bytes()).hexdigest(),
        },
        "independent_semantic_evaluation": False,
        "settings": {
            "provider": provider,
            "translation_system": translation_system,
            "validation_mode": validation_mode,
            "mode": "translate_only"
            if translation_only
            else "translate_then_verbalize",
            "translator_model_override": translator_model,
            "verbalizer_model_override": None if translation_only else verbalizer_model,
            "temperature": temperature,
            "generation_controls": generation_controls,
            "stage_generation_controls": stage_generation_controls,
            "request_timeout_seconds": request_timeout,
            "max_output_tokens": max_output_tokens,
            "translator_prompt": system.prompt_versions.get("translator"),
            "translation_prompt_versions": system.prompt_versions,
            "verbalizer_prompt": None
            if translation_only
            else VERBALIZER_PROMPT_VERSION,
            "prompt_style": prompt_style,
            "output_mode": output_mode,
            "connection": runtime.request_policy if runtime is not None else None,
            "stop_on_failure": stop_on_failure,
            "concurrency": concurrency,
        },
        "cases": [],
        "usage": combine_usage([]),
        "not_run_packet_ids": [entry["packet_id"] for entry in manifest["entries"]],
        "active_packet_ids": [],
    }
    entries = manifest["entries"]
    resume_sources = {}
    prior_elapsed = 0.0
    if resuming:
        previous = read_json(output / "summary.json") if (output / "summary.json").exists() else {}
        done, entries, resume_sources = queue_entries(entries, case_root, case_names)
        from spo_legal.execution.results import RunResult

        for entry, directory, run in done:
            result = RunResult(run["status"], directory, 0 if run["status"] == "completed" else 2,
                               run.get("failure", {}).get("category"), None,
                               (run.get("translation_report") or {}).get("outcome"),
                               run.get("usage"))
            row = case_summary_row(entry, result, run, directory.relative_to(output).as_posix())
            row["usage"] = attempt_usage(directory.parent)
            row["resume_terminal"] = True
            summary["cases"].append(row)
        summary["not_run_packet_ids"] = [e["packet_id"] for e in entries]
        prior_elapsed = previous.get("elapsed_seconds", 0) or 0
        summary["started_at"] = previous.get("started_at", summary["started_at"])
        # Preserve each coordinator session, including its queue/failure evidence.
        from uuid import uuid4
        sessions = output / "sessions"
        sessions.mkdir(parents=True, exist_ok=True)
        write_json(sessions / (uuid4().hex + ".json"), previous)
        summary["resume_count"] = previous.get("resume_count", 0) + 1
        summary["resumed_at"] = datetime.now(timezone.utc).isoformat()
    summary["continuable"] = continuable
    summary["session_started_at"] = datetime.now(timezone.utc).isoformat()
    summary["elapsed_before_session"] = prior_elapsed
    summary["usage"] = (combine_usage(attempt_usage(case_root / case_names[key]) for key in packet_ids)
                        if continuable else combine_usage(case["usage"] for case in summary["cases"]))
    _save_summary(output, summary)

    order = {identifier: index for index, identifier in enumerate(packet_ids)}
    evaluation_rows = [{"evaluation_id": key, "status": "not_run"} for key in packet_ids]

    def save_evaluations():
        if judge_configuration is not None:
            from spo_legal.evaluation.aggregation import save_evaluation_reports

            save_evaluation_reports(output, evaluation_rows, protocol=judge_configuration.record)
            summary["evaluation_summary"] = "evaluation_summary.json"
            summary["evaluation_cases"] = "evaluation_cases.csv"

    save_evaluations()
    _save_summary(output, summary)

    if progress is not None:
        progress({"event": "batch_started", "output_dir": str(output)})

    def run_entry(entry):
        return execute(
            provider=provider,
            translation_system=translation_system,
            validation_mode=validation_mode,
            packet_file=project_root / entry["packet_path"],
            output_dir=case_root / case_names[entry["packet_id"]],
            env_file=env_file,
            translator_model=translator_model,
            verbalizer_model=verbalizer_model,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            prompt_style=prompt_style,
            translation_only=translation_only,
            connection_file=None if runtime is not None else connection_file,
            model_runtime=runtime,
            judge_configuration=judge_configuration,
            generation_controls=generation_controls,
            stage_generation_controls=stage_generation_controls,
            request_timeout=request_timeout,
            output_mode=output_mode,
            resume_source=resume_sources.get(entry["packet_id"]),
        )

    def start_entry(entry):
        summary["not_run_packet_ids"].remove(entry["packet_id"])
        summary["active_packet_ids"].append(entry["packet_id"])
        _save_summary(output, summary)
        if progress is not None:
            progress({"event": "case_started", "packet_id": entry["packet_id"]})

    def finish_entry(entry, result):
        run = read_json(result.output_dir / "run.json")
        if judge_configuration is not None:
            evaluation_rows[order[entry["packet_id"]]] = evaluation_row(
                entry["packet_id"], run, run_path=result.output_dir.relative_to(output).as_posix()
            )
            save_evaluations()
        row = case_summary_row(entry, result, run, result.output_dir.relative_to(output).as_posix())
        row["resume_terminal"] = terminal(run)
        if continuable:
            row["usage"] = attempt_usage(result.output_dir.parent)
            row["attempt_paths"] = [p.relative_to(output).as_posix()
                                    for p, _ in attempts(result.output_dir.parent)]
        summary["cases"].append(row)
        summary["active_packet_ids"].remove(entry["packet_id"])
        summary["cases"].sort(key=lambda item: order[item["packet_id"]])
        summary["usage"] = combine_usage(case["usage"] for case in summary["cases"])
        summary["elapsed_seconds"] = round(prior_elapsed + monotonic() - started, 3)
        if continuable:
            summary["usage"] = combine_usage(attempt_usage(case_root / case_names[key])
                                             for key in packet_ids)
        completion = run.get("failure", {}).get("completion_metadata", {})
        uncertain = completion.get("request_state") == "uncertain"
        stopped = uncertain or (stop_on_failure and result.exit_code != 0)
        if stopped and "stop_reason" not in summary:
            summary["stopped_after_packet_id"] = entry["packet_id"]
            summary["stop_reason"] = (
                "unconfirmed_request_termination" if uncertain else "case_failed"
            )
            summary["status"] = "draining"
        _save_summary(output, summary)
        if progress is not None:
            progress({
                "event": "case_finished", "case": row,
                "translation_outcome_counts": summary["translation_outcome_counts"],
            })
        return stopped

    def interrupt_batch():
        summary.update(status="draining", stop_reason="interrupted")
        _save_summary(output, summary)

    def failed_worker(entry, error):
        if judge_configuration is not None:
            evaluation_rows[order[entry["packet_id"]]] = {
                "evaluation_id": entry["packet_id"], "status": "failed",
                "failure_category": "case_worker_failed",
            }
            save_evaluations()
        # Keep unexpected worker failures auditable without leaking exception text.
        saved = list((case_root / case_names[entry["packet_id"]]).glob("*/run.json"))
        saved = sorted(saved, key=lambda p: p.stat().st_mtime_ns)
        run = read_json(saved[-1]) if saved else {}
        row = {
            "packet_id": entry["packet_id"],
            "status": "failed",
            "failure_category": "case_worker_failed",
            "translation_report": run.get("translation_report") or no_candidate_report(
                run.get("stage", "case_worker"), "case_worker_failed",
            ),
            "exception_type": type(error).__name__,
            "run_path": saved[-1].parent.relative_to(output).as_posix()
            if saved
            else None,
            "usage": attempt_usage(case_root / case_names[entry["packet_id"]])
            if continuable else run.get("usage") or summarize_usage(run.get("stages", {})),
            "resume_terminal": False,
        }
        from spo_legal.storage import ArtifactIOError
        if isinstance(error, ArtifactIOError):
            row["storage"] = error.details
        summary["cases"].append(row)
        summary["cases"].sort(key=lambda item: order[item["packet_id"]])
        summary["active_packet_ids"].remove(entry["packet_id"])
        summary["usage"] = combine_usage(case["usage"] for case in summary["cases"])
        summary["status"] = "draining"
        summary.setdefault("stop_reason", "case_worker_failed")
        _save_summary(output, summary)
        if progress is not None:
            progress({
                "event": "case_finished", "case": row,
                "translation_outcome_counts": summary["translation_outcome_counts"],
            })

    interrupted = False
    if concurrency > 1:
        interrupted = run_concurrent_cases(
            entries,
            concurrency=concurrency,
            worker=run_entry,
            on_start=start_entry,
            on_result=finish_entry,
            on_error=failed_worker,
            on_interrupt=interrupt_batch,
        )
    else:
        for entry in entries:
            start_entry(entry)
            try:
                result = run_entry(entry)
            except KeyboardInterrupt:
                summary.update(
                    status="interrupted", interrupted_packet_id=entry["packet_id"]
                )
                saved = list((case_root / case_names[entry["packet_id"]]).glob("*/run.json"))
                saved = sorted(saved, key=lambda p: p.stat().st_mtime_ns)
                if saved:
                    interrupted_run = read_json(saved[-1])
                    if judge_configuration is not None:
                        evaluation_rows[order[entry["packet_id"]]] = evaluation_row(
                            entry["packet_id"], interrupted_run,
                            run_path=saved[-1].parent.relative_to(output).as_posix(),
                        )
                        save_evaluations()
                    summary["interrupted_case"] = {
                        "packet_id": entry["packet_id"],
                        "run_path": saved[-1].parent.relative_to(output).as_posix(),
                        "status": interrupted_run["status"],
                        "translation_report": interrupted_run.get("translation_report"),
                        "usage": attempt_usage(saved[-1].parent.parent),
                    }
                    summary["active_packet_ids"].remove(entry["packet_id"])
                    summary["usage"] = combine_usage(
                        [
                            *[row["usage"] for row in summary["cases"]],
                            attempt_usage(saved[-1].parent.parent),
                        ]
                    )
                summary["finished_at"] = datetime.now(timezone.utc).isoformat()
                _save_summary(output, summary)
                raise
            except (OSError, InputError, ValueError, TypeError, RecursionError) as error:
                failed_worker(entry, error)
                break
            if finish_entry(entry, result):
                break

    summary["finished_at"] = datetime.now(timezone.utc).isoformat()
    complete = (
        not summary["active_packet_ids"]
        and not summary["not_run_packet_ids"]
        and all(row["status"] == "completed" for row in summary["cases"])
    )
    summary["elapsed_seconds"] = round(prior_elapsed + monotonic() - started, 3)
    if continuable:
        summary["unfinished_packet_ids"] = [identifier for identifier in packet_ids
            if not (rows := attempts(case_root / case_names[identifier]))
            or not terminal(rows[-1][1])]
        summary["usage"] = combine_usage(attempt_usage(case_root / case_names[key])
                                         for key in packet_ids)
    summary["status"] = (
        "interrupted" if interrupted else "completed" if complete else "failed"
    )
    _save_summary(output, summary)
    if interrupted:
        raise KeyboardInterrupt
    return BatchResult(
        "completed" if complete else "failed", output, 0 if complete else 2, summary
    )


def _print_progress(event: dict[str, Any]) -> None:
    if event["event"] == "case_started":
        print("\nSTART " + event["packet_id"], flush=True)
    elif event["event"] == "case_finished":
        print(json.dumps(event["case"], ensure_ascii=False), flush=True)


def main(argv: list[str] | None = None) -> int:
    """Parse batch CLI options and call the reusable executor."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--env-file", type=Path)
    parser.add_argument("--provider", choices=MODEL_PROVIDERS, default="gemini")
    parser.add_argument(
        "--translation-system", choices=TRANSLATION_WORKFLOWS, default="direct"
    )
    parser.add_argument("--translator-model")
    parser.add_argument("--verbalizer-model")
    parser.add_argument("--connection-config", type=Path)
    parser.add_argument("--generation-config", type=Path)
    parser.add_argument("--output-mode", choices=("schema", "json"), default="schema")
    parser.add_argument("--validation-mode", choices=("strict", "observe"), default="observe")
    parser.add_argument(
        "--request-timeout", type=float, default=DEFAULT_REQUEST_TIMEOUT
    )
    parser.add_argument(
        "--translation-only",
        action="store_true",
        help="Save validated SRs without reconstruction or a verbalizer model",
    )
    parser.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE)
    parser.add_argument(
        "--max-output-tokens",
        type=int,
        default=None,
        help="Output ceiling per call; defaults: staged 24576, direct 8192",
    )
    parser.add_argument(
        "--prompt-style", choices=("zero-shot", "few-shot"), default="few-shot"
    )
    parser.add_argument(
        "--stop-on-failure",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Stop the batch after a failed case; defaults: staged yes, direct no",
    )
    args = parser.parse_args(argv)

    try:
        result = execute_batch(
            manifest_file=args.manifest,
            output_dir=args.output_dir,
            provider=args.provider,
            translation_system=args.translation_system,
            validation_mode=args.validation_mode,
            env_file=args.env_file,
            translator_model=args.translator_model,
            verbalizer_model=args.verbalizer_model,
            translation_only=args.translation_only,
            temperature=args.temperature,
            max_output_tokens=args.max_output_tokens,
            prompt_style=args.prompt_style,
            stop_on_failure=args.stop_on_failure,
            progress=_print_progress,
            connection_file=args.connection_config,
            generation_controls=read_generation_controls(args.generation_config),
            request_timeout=args.request_timeout,
            output_mode=args.output_mode,
            concurrency=args.concurrency,
        )
        if result.status == "invalid_input":
            print("Packet verification failed; inspect packet_validation.json.")
        return result.exit_code
    except (InputError, OSError) as error:
        category = str(error) if isinstance(error, InputError) else "batch_io_failure"
        print(json.dumps({"status": "failed", "category": category}))
        return 2
