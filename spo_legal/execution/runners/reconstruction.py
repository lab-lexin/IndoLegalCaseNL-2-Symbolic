"""Reconstruct saved cores and optionally judge them without rerunning translation."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic

from spo_legal.errors import InputError
from spo_legal.evaluation.aggregation import save_evaluation_reports
from spo_legal.models.contracts import (
    validate_max_output_tokens, validate_request_timeout, validate_temperature,
)
from spo_legal.models.generation import read_generation_controls
from spo_legal.models.runtime import MODEL_PROVIDERS, create_model_runtime
from spo_legal.representation.schema import read_json
from spo_legal.storage import preflight_storage, storage_path
from spo_legal.execution.results import BatchResult
from spo_legal.execution.runners.case import execute
from spo_legal.config_values import (
    boolean,
    choose,
    fingerprint,
    require_fields,
    project_path,
)
from spo_legal.execution.runners.evaluation import evaluation_row
from spo_legal.evaluation.configuration import resolve_judge
from spo_legal.artifacts.recorder import write_json
from spo_legal.execution.reports.usage import combine_usage


def _identifier(value) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", value):
        raise InputError("invalid_reconstruction_id")
    return value


def execute_reconstruction_experiment(
    config_file: Path, *, project_root: Path, env_file: Path | None = None, progress=None,
) -> BatchResult:
    """Use existing case recording, source-free reconstruction and independent judging."""
    root = project_root.resolve()
    config_path = (root / config_file).resolve()
    config = require_fields(read_json(config_path), required={
        "format_version", "operation", "experiment_id", "manifest", "model",
    }, optional={"purpose", "output_root", "evaluation", "execution", "target_run"})
    if type(config["format_version"]) is not int or config["format_version"] != 1:
        raise InputError("unsupported_experiment_config_version")
    choose(config["operation"], ("reconstruct",))
    identifier = _identifier(config["experiment_id"])
    purpose = choose(config.get("purpose", "development"), ("development", "evaluation"))
    execution = require_fields(config.get("execution", {}), required=set(), optional={"stop_on_failure"})
    stop = boolean(execution.get("stop_on_failure", False))
    environment = (root / env_file).resolve() if env_file is not None else None
    if environment is not None and not environment.is_file():
        raise InputError("experiment_env_file_unavailable")

    model = require_fields(config["model"], required={"provider", "name"}, optional={
        "connection_config", "generation_config", "temperature", "max_output_tokens",
        "request_timeout_seconds",
    })
    provider = choose(model["provider"], MODEL_PROVIDERS)
    name = model["name"]
    if not isinstance(name, str) or not name.strip():
        raise InputError("invalid_model_name")
    temperature = model.get("temperature", 0.0)
    allowance = model.get("max_output_tokens", 65536)
    timeout = model.get("request_timeout_seconds", 600 if provider != "gemini" else 120)
    validate_temperature(temperature)
    validate_max_output_tokens(allowance)
    validate_request_timeout(timeout, maximum=120 if provider == "gemini" else 86400)
    connection = project_path(model["connection_config"], root) if "connection_config" in model else None
    generation = project_path(model["generation_config"], root) if "generation_config" in model else None
    controls = read_generation_controls(generation)
    if provider == "gemini":
        from spo_legal.models.adapters.gemini.settings import validate_controls
        validate_controls(controls)
    elif provider == "openrouter":
        from spo_legal.models.adapters.openrouter.settings import validate_controls
        validate_controls(controls)
    runtime = create_model_runtime(
        provider, translator_enabled=False, verbalizer_model=name,
        connection_file=connection, env_file=environment, request_timeout=timeout,
    )
    if provider == "chat_endpoint":
        capabilities = runtime.request_policy["capabilities"]
        if ("text" not in capabilities["output_modes"]
                or controls.keys() - set(capabilities["generation_controls"])):
            raise InputError("unsupported_generation_controls")
    judge = resolve_judge(config["evaluation"], root=root, env_file=environment) if "evaluation" in config else None

    manifest_path = project_path(config["manifest"], root)
    manifest = require_fields(read_json(manifest_path), required={"entries"}, optional=set())
    if not isinstance(manifest["entries"], list) or not manifest["entries"]:
        raise InputError("empty_reconstruction_manifest")
    entries, seen = [], set()
    for value in manifest["entries"]:
        entry = require_fields(value, required={"packet_id", "representation_file"},
                        optional={"packet_file", "case_label", "origin_run", "translation_directory"})
        key = _identifier(entry["packet_id"])
        if key in seen:
            raise InputError("duplicate_reconstruction_id")
        seen.add(key)
        paths = {field: project_path(entry[field], root) for field in ("representation_file", "packet_file") if field in entry}
        if judge is not None and "packet_file" not in paths:
            raise InputError("evaluation_requires_source_packet")
        if any(not path.is_file() for path in paths.values()):
            raise InputError("reconstruction_input_unavailable")
        if "translation_directory" in entry:
            origin = project_path(entry["translation_directory"], root)
            if not origin.is_dir():
                raise InputError("saved_translation_unavailable")
            recorded_core = origin / "representation.json"
            if (not recorded_core.is_file()
                    or recorded_core.read_bytes() != paths["representation_file"].read_bytes()):
                raise InputError("saved_translation_representation_mismatch")
            paths["translation_directory"] = origin
        entries.append((entry, paths))

    if "target_run" in config:
        from spo_legal.execution.runners.continuation import continue_reconstruction

        return continue_reconstruction(
            output=storage_path(project_path(config["target_run"], root)),
            identifier=identifier, entries=entries, runtime=runtime, judge=judge,
            temperature=temperature, allowance=allowance, controls=controls,
            stop_on_failure=stop, config_path=config_path, manifest_path=manifest_path,
            model=model, progress=progress,
        )

    output = storage_path(project_path(config.get("output_root", "runs"), root) / purpose / identifier)
    if output.exists():
        raise InputError("experiment_output_exists")
    output.mkdir(parents=True, exist_ok=False)
    started = monotonic()
    settings = {"mode": "verbalize", "provider": provider, "verbalizer_model": name,
                "temperature": temperature, "max_output_tokens": allowance,
                "generation_controls": controls, "concurrency": 1, "enable_correction": False}
    write_json(output / "experiment.json", {
        "operation": "reconstruct", "project_root": str(root),
        "configuration": fingerprint(config_path), "manifest": fingerprint(manifest_path),
        "storage_preflight": preflight_storage(output), "model": model,
        "generation_config": fingerprint(generation) if generation else None,
        "request_policy": runtime.request_policy,
        "semantic_evaluation": judge.record if judge else "not_requested",
        "translation_model_calls": 0,
    })
    write_json(output / "packets.json", {"entries": [
        {**entry, "packet_path": entry.get("packet_file")} for entry, _ in entries
    ]})
    summary = {
        "status": "running", "started_at": datetime.now(timezone.utc).isoformat(),
        "settings": settings, "case_directories": {
            entry["packet_id"]: f"c{i:04d}" for i, (entry, _) in enumerate(entries, 1)
        }, "active_packet_ids": [], "not_run_packet_ids": [e["packet_id"] for e, _ in entries],
        "cases": [], "usage": combine_usage([]),
    }
    evaluation_rows = [{"evaluation_id": e["packet_id"], "status": "not_run"} for e, _ in entries]

    def save():
        summary["elapsed_seconds"] = round(monotonic() - started, 3)
        summary["usage"] = combine_usage(row["usage"] for row in summary["cases"])
        write_json(output / "summary.json", summary)
        if judge:
            save_evaluation_reports(output, evaluation_rows, protocol=judge.record)

    save()
    try:
        if progress:
            progress({"event": "batch_started", "output_dir": str(output)})
        for index, (entry, paths) in enumerate(entries):
            key = entry["packet_id"]
            summary["not_run_packet_ids"].remove(key)
            summary["active_packet_ids"] = [key]
            save()
            if progress:
                progress({"event": "case_started", "packet_id": key})
            result = execute(
                provider=provider, model_runtime=runtime, verbalize_only=True,
                representation_file=paths["representation_file"], packet_file=paths.get("packet_file"),
                output_dir=output / "cases" / summary["case_directories"][key],
                verbalizer_model=name, temperature=temperature, max_output_tokens=allowance,
                request_timeout=timeout, generation_controls=controls, enable_correction=False,
                judge_configuration=judge,
                origin_translation_dir=paths.get("translation_directory"),
            )
            run = read_json(result.output_dir / "run.json")
            relative = result.output_dir.relative_to(output).as_posix()
            row = {"packet_id": key, "case_label": entry.get("case_label", key),
                   "run_path": relative, "status": result.status, "usage": result.usage,
                   "failure_category": result.failure_category,
                   "reconstruction_outcome": run["reconstruction_outcome"],
                   "requested_models": run.get("requested_models"),
                   "origin_run": entry.get("origin_run")}
            summary["cases"].append(row)
            summary["active_packet_ids"] = []
            if judge:
                evaluation_rows[index] = evaluation_row(key, run, run_path=relative)
            save()
            if progress:
                progress({"event": "case_finished", "case": row})
            uncertain = run.get("failure", {}).get("completion_metadata", {}).get("request_state") == "uncertain"
            if uncertain or (stop and result.exit_code):
                summary["stop_reason"] = "unconfirmed_request_termination" if uncertain else "case_failed"
                break
    except BaseException as error:
        # Preserve any interrupted case's usage and judge record; never re-submit it.
        active = summary["active_packet_ids"]
        if active:
            key = active[0]
            saved = list((output / "cases" / summary["case_directories"][key]).glob("*/run.json"))
            if len(saved) == 1:
                run = read_json(saved[0])
                summary["cases"].append({
                    "packet_id": key, "status": run["status"], "usage": run.get("usage") or combine_usage([]),
                    "run_path": saved[0].parent.relative_to(output).as_posix(),
                })
                if judge:
                    evaluation_rows[index] = evaluation_row(key, run, run_path=summary["cases"][-1]["run_path"])
        summary.update(status="interrupted" if isinstance(error, KeyboardInterrupt) else "failed", active_packet_ids=[])
        save()
        raise
    complete = len(summary["cases"]) == len(entries) and all(row["status"] == "completed" for row in summary["cases"])
    summary["status"] = "completed" if complete else "failed"
    summary["finished_at"] = datetime.now(timezone.utc).isoformat()
    save()
    return BatchResult(summary["status"], output, 0 if complete else 2, summary)
