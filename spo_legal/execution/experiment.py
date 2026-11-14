"""Launch a configured translation experiment against an existing model service."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from spo_legal.diagnostics import failure_hint
from spo_legal.errors import InputError
from spo_legal.storage import ArtifactIOError, atomic_json, storage_path
from spo_legal.execution.results import BatchResult
from spo_legal.execution.runners.batch import execute_batch
from spo_legal.execution.configuration import PROJECT_ROOT, resolve_experiment
from spo_legal.execution.progress.display import LiveProgress, watch


def execute_experiment(
    config_file: Path,
    *,
    project_root: Path = PROJECT_ROOT,
    env_file: Path | None = None,
    progress: Callable[[dict[str, Any]], None] | None = None,
) -> BatchResult:
    """Resolve settings once and reuse batch/case execution and artifact recording."""
    from spo_legal.representation.schema import read_json

    config = read_json((project_root / config_file).resolve())
    if isinstance(config, dict) and config.get("operation") == "evaluate":
        from spo_legal.execution.runners.evaluation import execute_evaluation_experiment

        return execute_evaluation_experiment(
            config_file, project_root=project_root, env_file=env_file, progress=progress
        )
    if isinstance(config, dict) and config.get("operation") == "reconstruct":
        from spo_legal.execution.runners.reconstruction import execute_reconstruction_experiment

        return execute_reconstruction_experiment(
            config_file, project_root=project_root, env_file=env_file, progress=progress
        )
    experiment = resolve_experiment(
        config_file, project_root=project_root, env_file=env_file
    )
    output = storage_path(experiment.output_dir)
    existing = output.exists()
    if existing and not experiment.batch_options["continuable"]:
        raise InputError("experiment_output_exists")
    try:
        return execute_batch(
            **experiment.batch_options,
            output_dir=output,
            model_runtime=experiment.runtime,
            experiment_record=experiment.record,
            progress=progress,
        )
    except (OSError, InputError) as error:
        if isinstance(error, InputError) and (
            str(error) in {"experiment_already_running", "experiment_output_exists"}
            or str(error).startswith("resume_")
        ):
            # A refused claim/setup check must not finalize another coordinator's
            # live output, including a directory created after our initial check.
            raise
        if isinstance(error, FileExistsError) and error.filename == str(output):
            # A competing launcher may have created this root after our check.
            raise
        # Finalize a newly-created experiment even if initialization never reached
        # a case. A permanently inaccessible disk may also prevent this report.
        if output.exists() and not existing:
            try:
                summary_file = output / "summary.json"
                summary = read_json(summary_file) if summary_file.exists() else {"cases": []}
                summary.update(status="failed",
                               finished_at=datetime.now(timezone.utc).isoformat(), failure={
                    "category": str(error) if isinstance(error, InputError) else "artifact_io_failure",
                    **(error.details if isinstance(error, ArtifactIOError) else {
                        "exception_type": type(error).__name__,
                        "errno": getattr(error, "errno", None),
                        "winerror": getattr(error, "winerror", None),
                        "input_error": str(error) if isinstance(error, InputError) else None,
                    }),
                })
                atomic_json(summary_file, summary)
            except (OSError, InputError):
                pass
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--config", type=Path)
    source.add_argument("--watch", type=Path, help="Observe a saved experiment without submitting requests.")
    parser.add_argument("--project-root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--env-file", type=Path)
    parser.add_argument("--progress", choices=("auto", "plain", "json"), default="auto",
                        help="Live terminal display, periodic plain text, or original JSON events.")
    args = parser.parse_args(argv)
    monitor = LiveProgress(args.progress)
    try:
        if args.watch is not None:
            if args.progress == "json":
                parser.error("--watch supports --progress auto or plain")
            return watch(storage_path(args.project_root / args.watch), mode=args.progress)
        if args.progress != "json":
            print(f"Preparing experiment: {args.config}", file=sys.stderr, flush=True)
        try:
            result = execute_experiment(
                args.config,
                project_root=args.project_root,
                env_file=args.env_file,
                progress=monitor,
            )
        finally:
            monitor.close()
        print(
            json.dumps({"status": result.status, "output_dir": str(result.output_dir)})
        )
        return result.exit_code
    except KeyboardInterrupt:
        print(json.dumps({"status": "interrupted"}))
        return 130
    except (InputError, OSError) as error:
        category = str(error) if isinstance(error, InputError) else "experiment_io_failure"
        print(
            json.dumps(
                {"status": "failed", "category": category, "hint": failure_hint(category)}
            )
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
