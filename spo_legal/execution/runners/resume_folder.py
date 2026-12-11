"""Resume an interrupted reconstruct or evaluate run in its own folder.

Running the same config again continues the run: completed cases are kept as they
are; every attempt folder of an unfinished case is moved to
abandoned_attempts/<UTC time>/<case folder>/ (never deleted), its recorded usage is
kept in summary["resumes"] so cost stays complete, and only the remaining cases run.
A different config or manifest never resumes into an existing folder. An attempt
that was cut off mid-request may still have been billed by the provider; that is
why its usage (as far as recorded) is kept, and why the request is sent again only
as a new attempt.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

from spo_legal.errors import InputError
from spo_legal.execution.reports.usage import combine_usage, summarize_usage
from spo_legal.representation.schema import read_json


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require_same_experiment(output: Path, *, config_path: Path, manifest_path: Path, operation: str) -> None:
    """Refuse to resume unless the folder was started from byte-identical config and manifest."""
    try:
        experiment = read_json(output / "experiment.json")
    except (OSError, ValueError):
        raise InputError("experiment_output_exists") from None
    if operation == "reconstruct":
        recorded = ((experiment.get("configuration") or {}).get("sha256"),
                    (experiment.get("manifest") or {}).get("sha256"))
    else:
        recorded = (experiment.get("configuration_sha256"), experiment.get("manifest_sha256"))
    if experiment.get("operation") != operation or recorded != (_sha(config_path), _sha(manifest_path)):
        raise InputError("experiment_output_exists")


def set_aside(output: Path, case_folders: list[str]) -> tuple[list[str], dict]:
    """Move every attempt folder of these cases out of cases/; return paths and their usage."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    moved, usages = [], []
    for name in case_folders:
        folder = output / "cases" / name
        for attempt in sorted(p for p in folder.glob("*") if p.is_dir()):
            run_file = attempt / "run.json"
            if run_file.is_file():
                try:
                    run = read_json(run_file)
                    usages.append(run.get("usage") or summarize_usage(run.get("stages") or {}))
                except (OSError, ValueError, KeyError, TypeError):
                    pass  # unreadable record: moved anyway, usage unknown
            target = output / "abandoned_attempts" / stamp / name / attempt.name
            target.parent.mkdir(parents=True, exist_ok=True)
            attempt.rename(target)
            moved.append(target.relative_to(output).as_posix())
    return moved, combine_usage(usages)


def resume_state(output: Path, keys: list[str], *, config_path: Path, manifest_path: Path,
                 operation: str) -> tuple[dict, list[dict] | None]:
    """Reconstruct runs: summary ready to continue, plus saved judge rows when present."""
    require_same_experiment(output, config_path=config_path, manifest_path=manifest_path, operation=operation)
    summary = read_json(output / "summary.json")
    if summary.get("status") == "completed":
        return summary, None
    if list(summary["case_directories"]) != keys:
        raise InputError("resume_manifest_mismatch")
    done = {row["packet_id"]: row for row in summary["cases"] if row.get("status") == "completed"}
    moved, usage = set_aside(output, [summary["case_directories"][k] for k in keys if k not in done])
    summary["cases"] = [done[k] for k in keys if k in done]
    summary.update(status="running", active_packet_ids=[],
                   not_run_packet_ids=[k for k in keys if k not in done])
    for field in ("stop_reason", "finished_at", "stopped_after_packet_id", "interrupted_packet_id"):
        summary.pop(field, None)
    summary.setdefault("resumes", []).append({
        "at": datetime.now(timezone.utc).isoformat(), "completed_before": len(done),
        "abandoned_attempts": moved, "abandoned_usage": usage,
    })
    rows = None
    records = output / "evaluation_records.json"
    if records.is_file():
        saved = {row["evaluation_id"]: row for row in read_json(records).get("cases", [])}
        rows = [saved[k] if k in done and k in saved else {"evaluation_id": k, "status": "not_run"}
                for k in keys]
    return summary, rows
