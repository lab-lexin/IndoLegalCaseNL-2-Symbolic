"""Shared manifest-based batch execution and aggregate experiment records."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..correction.prompts import REFERENCE_CORRECTION_PROMPT_VERSION
from ..errors import InputError
from ..models.contracts import (
    DEFAULT_MAX_OUTPUT_TOKENS,
    DEFAULT_REQUEST_TIMEOUT,
    DEFAULT_TEMPERATURE,
    validate_max_output_tokens,
    validate_temperature,
)
from ..models.generation import read_generation_controls, validate_generation_controls
from ..models.runtime import MODEL_PROVIDERS, create_model_runtime
from ..packets import check_manifest, read_manifest
from ..reconstruction.prompts import VERBALIZER_PROMPT_VERSION
from ..representation.schema import read_json
from ..translation.contracts import correction_limit
from ..translation.registry import TRANSLATION_SYSTEMS, get_translation_system
from .case import execute
from .recording import write_json
from .usage import combine_usage, summarize_usage

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class BatchResult:
    """A saved batch record and its execution outcome."""

    status: str
    output_dir: Path
    exit_code: int
    summary: dict[str, Any] | None


def execute_batch(
    *,
    manifest_file: Path,
    output_dir: Path,
    project_root: Path | None = None,
    provider: str = "gemini",
    translation_system: str = "direct",
    env_file: Path | None = None,
    translator_model: str | None = None,
    verbalizer_model: str | None = None,
    translation_only: bool = False,
    temperature: float = DEFAULT_TEMPERATURE,
    max_output_tokens: int | None = None,
    prompt_style: str = "few-shot",
    reference_corrections: int | None = None,
    enable_correction: bool | None = None,
    stop_on_failure: bool | None = None,
    progress: Callable[[dict[str, Any]], None] | None = None,
    connection_file: Path | None = None,
    generation_controls: dict[str, Any] | None = None,
    request_timeout: float = DEFAULT_REQUEST_TIMEOUT,
    output_mode: str = "schema",
) -> BatchResult:
    """Run a checked selection without CLI parsing or implicit console output.

    Preflight/I/O errors propagate to the caller. Individual case failures are retained
    and follow stop_on_failure; dependent stages never continue through invalid input.
    """
    project_root = PROJECT_ROOT if project_root is None else project_root
    system = get_translation_system(translation_system)
    if max_output_tokens is None:
        max_output_tokens = getattr(
            system, "default_max_output_tokens", DEFAULT_MAX_OUTPUT_TOKENS
        )
    validate_max_output_tokens(max_output_tokens)
    repairs = correction_limit(
        translation_system, reference_corrections, enable_correction
    )
    stop_on_failure = (
        translation_system == "staged" if stop_on_failure is None else stop_on_failure
    )
    validate_temperature(temperature)
    generation_controls = validate_generation_controls(generation_controls or {})
    if output_mode not in {"schema", "json"}:
        raise InputError("invalid_output_mode")
    if connection_file is not None and provider != "chat_endpoint":
        raise InputError("connection_config_requires_chat_endpoint")
    endpoint_runtime = (
        create_model_runtime(
            provider,
            connection_file=connection_file,
            env_file=env_file,
            translator_model=translator_model,
            verbalizer_model=verbalizer_model,
            verbalizer_enabled=not translation_only,
            request_timeout=request_timeout,
        )
        if provider == "chat_endpoint"
        else None
    )
    manifest = read_manifest(manifest_file, project_root)
    provenance = check_manifest(manifest, project_root)
    output = output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "packet_validation.json", provenance)
    if not provenance["valid"]:
        return BatchResult("invalid_input", output, 2, None)

    summary = {
        "status": "running",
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
            "mode": "translate_only"
            if translation_only
            else "translate_then_verbalize",
            "translator_model_override": translator_model,
            "verbalizer_model_override": None if translation_only else verbalizer_model,
            "temperature": temperature,
            "generation_controls": generation_controls,
            "request_timeout_seconds": request_timeout,
            "max_output_tokens": max_output_tokens,
            "translator_prompt": system.prompt_versions.get("translator"),
            "translation_prompt_versions": system.prompt_versions,
            "reference_correction_prompt": REFERENCE_CORRECTION_PROMPT_VERSION,
            "verbalizer_prompt": None
            if translation_only
            else VERBALIZER_PROMPT_VERSION,
            "prompt_style": prompt_style,
            "output_mode": output_mode,
            "connection": endpoint_runtime.request_policy
            if endpoint_runtime is not None
            else None,
            "reference_corrections": repairs,
            "enable_correction": repairs > 0,
            "stop_on_failure": stop_on_failure,
        },
        "cases": [],
        "usage": combine_usage([]),
        "not_run_packet_ids": [entry["packet_id"] for entry in manifest["entries"]],
    }
    write_json(output / "summary.json", summary)

    for entry in manifest["entries"]:
        if progress is not None:
            progress({"event": "case_started", "packet_id": entry["packet_id"]})
        try:
            result = execute(
                provider=provider,
                translation_system=translation_system,
                packet_file=project_root / entry["packet_path"],
                output_dir=output / entry["packet_id"],
                env_file=env_file,
                translator_model=translator_model,
                verbalizer_model=verbalizer_model,
                temperature=temperature,
                max_output_tokens=max_output_tokens,
                prompt_style=prompt_style,
                reference_corrections=repairs,
                translation_only=translation_only,
                connection_file=None
                if endpoint_runtime is not None
                else connection_file,
                model_runtime=endpoint_runtime,
                generation_controls=generation_controls,
                request_timeout=request_timeout,
                output_mode=output_mode,
            )
        except KeyboardInterrupt:
            summary.update(
                status="interrupted", interrupted_packet_id=entry["packet_id"]
            )
            saved = list((output / entry["packet_id"]).glob("*/run.json"))
            if len(saved) == 1:
                interrupted = read_json(saved[0])
                summary["interrupted_case"] = {
                    "packet_id": entry["packet_id"],
                    "run_path": saved[0].parent.relative_to(output).as_posix(),
                    "status": interrupted["status"],
                    "usage": interrupted.get("usage"),
                }
                summary["not_run_packet_ids"].remove(entry["packet_id"])
                summary["usage"] = combine_usage(
                    [
                        *[row["usage"] for row in summary["cases"]],
                        interrupted.get("usage") or combine_usage([]),
                    ]
                )
            summary["finished_at"] = datetime.now(timezone.utc).isoformat()
            write_json(output / "summary.json", summary)
            raise
        run = read_json(result.output_dir / "run.json")
        row = {
            "packet_id": entry["packet_id"],
            "case_label": entry["case_label"],
            "run_path": result.output_dir.relative_to(output).as_posix(),
            "status": result.status,
            "mode": run.get("mode"),
            "translation_system": run.get("translation_system"),
            "schema_version": run.get("schema_version"),
            "translation_outcome": result.translation_outcome,
            "reconstruction_outcome": run.get("reconstruction_outcome"),
            "requested_models": run.get("requested_models"),
            "failure_category": result.failure_category,
            "corrections": run["corrections"],
            "accepted_representation": run["validation"]["accepted_representation"],
            "artifacts": run.get("artifacts", {}),
            "usage": run.get("usage") or summarize_usage(run.get("stages", {})),
        }
        summary["cases"].append(row)
        summary["not_run_packet_ids"].remove(entry["packet_id"])
        summary["usage"] = combine_usage(case["usage"] for case in summary["cases"])
        write_json(output / "summary.json", summary)
        if progress is not None:
            progress({"event": "case_finished", "case": row})
        completion = run.get("failure", {}).get("completion_metadata", {})
        uncertain = completion.get("request_state") == "uncertain"
        if uncertain or (stop_on_failure and result.exit_code != 0):
            summary["stopped_after_packet_id"] = entry["packet_id"]
            summary["stop_reason"] = (
                "unconfirmed_request_termination" if uncertain else "case_failed"
            )
            break

    summary["finished_at"] = datetime.now(timezone.utc).isoformat()
    complete = not summary["not_run_packet_ids"] and all(
        row["status"] == "completed" for row in summary["cases"]
    )
    summary["status"] = "completed" if complete else "failed"
    write_json(output / "summary.json", summary)
    return BatchResult(
        "completed" if complete else "failed", output, 0 if complete else 2, summary
    )


def _print_progress(event: dict[str, Any]) -> None:
    if event["event"] == "case_started":
        print("START " + event["packet_id"], flush=True)
    else:
        print(json.dumps(event["case"], ensure_ascii=False), flush=True)


def main(argv: list[str] | None = None) -> int:
    """Parse batch CLI options and call the reusable executor."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--env-file", type=Path)
    parser.add_argument("--provider", choices=MODEL_PROVIDERS, default="gemini")
    parser.add_argument(
        "--translation-system", choices=TRANSLATION_SYSTEMS, default="direct"
    )
    parser.add_argument("--translator-model")
    parser.add_argument("--verbalizer-model")
    parser.add_argument("--connection-config", type=Path)
    parser.add_argument("--generation-config", type=Path)
    parser.add_argument("--output-mode", choices=("schema", "json"), default="schema")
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
        "--reference-corrections", type=int, choices=(0, 1, 2), default=None
    )
    parser.add_argument(
        "--correction",
        dest="enable_correction",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Final-SR reference repair; staged defaults to disabled",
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
            env_file=args.env_file,
            translator_model=args.translator_model,
            verbalizer_model=args.verbalizer_model,
            translation_only=args.translation_only,
            temperature=args.temperature,
            max_output_tokens=args.max_output_tokens,
            prompt_style=args.prompt_style,
            reference_corrections=args.reference_corrections,
            enable_correction=args.enable_correction,
            stop_on_failure=args.stop_on_failure,
            progress=_print_progress,
            connection_file=args.connection_config,
            generation_controls=read_generation_controls(args.generation_config),
            request_timeout=args.request_timeout,
            output_mode=args.output_mode,
        )
        if result.status == "invalid_input":
            print("Packet verification failed; inspect packet_validation.json.")
        return result.exit_code
    except (InputError, OSError) as error:
        category = str(error) if isinstance(error, InputError) else "batch_io_failure"
        print(json.dumps({"status": "failed", "category": category}))
        return 2
