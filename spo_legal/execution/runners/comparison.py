"""Run configured translation conditions from one shared experiment template."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from spo_legal.errors import InputError
from spo_legal.representation.schema import read_json
from spo_legal.storage import atomic_json, storage_path
from spo_legal.execution.results import BatchResult
from spo_legal.execution.configuration import PROJECT_ROOT, resolve_experiment
from spo_legal.execution.experiment import execute_experiment
from spo_legal.translation.registry import TRANSLATION_WORKFLOWS

SYSTEMS = TRANSLATION_WORKFLOWS


def execute_comparison(
    config_file: Path,
    *,
    run_id: str,
    system: str | None = None,
    project_root: Path = PROJECT_ROOT,
    env_file: Path | None = None,
    progress=None,
) -> BatchResult:
    """Snapshot selected conditions, preflight all of them, then run sequentially.

    Each condition uses the existing experiment runner. Serving, prompt compilation,
    case concurrency and per-case recording remain with their existing owners.
    """
    root = project_root.resolve()
    path = (root / config_file).resolve()
    raw = path.read_bytes()
    config = json.loads(raw.decode("utf-8-sig"))
    required = {"format_version", "name", "experiment_config", "systems"}
    if not isinstance(config, dict) or set(config) != required:
        raise InputError("invalid_comparison_config_fields")
    if type(config["format_version"]) is not int or config["format_version"] != 1:
        raise InputError("unsupported_comparison_config_version")
    if not isinstance(config["name"], str) or not config["name"].strip():
        raise InputError("invalid_comparison_name")
    if not isinstance(run_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", run_id):
        raise InputError("invalid_comparison_run_id")
    systems = config["systems"]
    if (not isinstance(systems, list) or not systems
            or any(not isinstance(item, str) or item not in SYSTEMS for item in systems)
            or len(set(systems)) != len(systems)):
        raise InputError("invalid_comparison_systems")
    if system is not None:
        if system not in (*SYSTEMS, "both"):
            raise InputError("invalid_comparison_system")
        # Keep the historical alias stable; three-method comparisons use the
        # explicit configured systems rather than expanding the meaning of both.
        selected = ["direct", "staged"] if system == "both" else [system]
        if any(item not in systems for item in selected):
            raise InputError("comparison_system_not_configured")
        systems = selected
    template_name = config["experiment_config"]
    if not isinstance(template_name, str) or not template_name.strip():
        raise InputError("invalid_comparison_template")
    template_path = (root / template_name).resolve()
    template_raw = template_path.read_bytes()
    template = read_json(template_path)
    if (not isinstance(template, dict) or not isinstance(template.get("translation"), dict)
            or "operation" in template):
        raise InputError("comparison_requires_translation_template")
    # Reject unsupported fields before copying a template into saved artifacts.
    resolve_experiment(template_path, project_root=root, env_file=env_file)
    output_root = template.get("output_root", "runs")
    if not isinstance(output_root, str) or not output_root.strip():
        raise InputError("invalid_comparison_output_root")
    output = storage_path((root / output_root).resolve() / "comparisons" / run_id)
    output.mkdir(parents=True, exist_ok=False)
    summary = {
        "format_version": 1, "name": config["name"], "run_id": run_id,
        "status": "preparing", "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "configuration": {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest()},
        "template": {"path": str(template_path), "sha256": hashlib.sha256(template_raw).hexdigest()},
        "conditions": [{"system": item, "status": "not_run"} for item in systems],
    }

    def save() -> None:
        atomic_json(output / "summary.json", summary)

    save()
    try:
        atomic_json(output / "comparison.json", config)
        atomic_json(output / "template.json", template)
        (output / "configs").mkdir()
        prepared = []
        for row in summary["conditions"]:
            condition = copy.deepcopy(template)
            condition["experiment_id"] = row["system"]
            condition["output_root"] = str(output)
            condition["translation"]["system"] = row["system"]
            filename = output / "configs" / f"{row['system']}.json"
            atomic_json(filename, condition)
            resolved = resolve_experiment(filename, project_root=root, env_file=env_file)
            row.update(config=str(filename), output_dir=str(resolved.output_dir))
            prepared.append(filename)
        summary["status"] = "running"
        save()
        for row, filename in zip(summary["conditions"], prepared):
            row["status"] = "running"
            save()
            result = execute_experiment(
                filename, project_root=root, env_file=env_file, progress=progress,
            )
            row.update(status=result.status, exit_code=result.exit_code)
            save()
            # A failed or uncertain condition never silently starts more model calls.
            if result.exit_code:
                summary["stop_reason"] = "condition_failed"
                break
        complete = all(row["status"] == "completed" for row in summary["conditions"])
        summary["status"] = "completed" if complete else "failed"
        return BatchResult(summary["status"], output, 0 if complete else 2, summary)
    except KeyboardInterrupt:
        summary["status"] = "interrupted"
        for row in summary["conditions"]:
            if row["status"] == "running":
                row["status"] = "interrupted"
        raise
    except (InputError, OSError, ValueError, TypeError) as error:
        summary.update(status="failed", failure={
            "category": str(error) if isinstance(error, InputError) else "comparison_setup_or_execution_failure",
            "exception_type": type(error).__name__,
        })
        for row in summary["conditions"]:
            if row["status"] == "running":
                row["status"] = "failed"
        raise
    finally:
        summary["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        save()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--run-id", required=True, help="New comparison directory name; existing runs are preserved.")
    parser.add_argument("--system", choices=(*SYSTEMS, "both"), help="Omit to use the configured systems.")
    parser.add_argument("--project-root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--env-file", type=Path)
    args = parser.parse_args(argv)
    try:
        result = execute_comparison(
            args.config, run_id=args.run_id, system=args.system,
            project_root=args.project_root, env_file=args.env_file,
            progress=lambda event: print(json.dumps(event, ensure_ascii=True), flush=True),
        )
        print(json.dumps({"status": result.status, "output_dir": str(result.output_dir)}))
        return result.exit_code
    except KeyboardInterrupt:
        return 130
    except (InputError, OSError, ValueError, TypeError) as error:
        category = str(error) if isinstance(error, InputError) else "comparison_input_or_io_failure"
        print(json.dumps({"status": "failed", "category": category}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
