"""Prepare or continue one batch and maintain its resumable cases.csv status table."""

from __future__ import annotations

import argparse
import csv
import json
import re
import tempfile
from collections import Counter
from pathlib import Path
from types import ModuleType
from zipfile import BadZipFile

import frozen_runtime
from data_preparation.corpus import corpus_root  # path set up by frozen_runtime


VERSION = "1.3"
builder: ModuleType
coordinator: ModuleType
REPORT_STATUSES = {
    "candidate_needs_review": "succeeded",
    "failed": "failed",
    "skipped": "skipped",
}


def activate_batch(output: Path) -> None:
    """Use the same archived builder and dependencies for progress and packet builds."""
    global builder, coordinator
    builder, coordinator = frozen_runtime.load_batch(output)


def write_results(output: Path, rows: list[dict]) -> None:
    """Replace the status table atomically; only the coordinator writes it."""
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8-sig", newline="", dir=output,
            prefix=".cases-", suffix=".tmp", delete=False,
        ) as stream:
            temporary = Path(stream.name)
            writer = csv.DictWriter(
                stream, fieldnames=coordinator.RESULT_COLUMNS, lineterminator="\n",
            )
            writer.writeheader()
            writer.writerows(rows)
        temporary.replace(output / "cases.csv")
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def failed_execution(case: Path, row: dict, worker: dict) -> dict:
    """Record a started worker that ended without producing a builder report."""
    report = {
        "packet_id": row["case_id"], "status": "failed", "mechanical_valid": False,
        "content_review": "not_performed", "errors": [{
            "code": "worker_execution_failed",
            "message": worker.get("error") or
            "The case was interrupted without producing a builder report.",
        }],
    }
    builder.write_json(case / "report.json", report)
    return report


def case_result(output: Path, row: dict, worker: dict) -> tuple[dict, Path | None]:
    """Read durable evidence; never turn an attempted case back into not_run."""
    case = (output / "cases" / row["case_id"]).resolve()
    if not case.is_relative_to(output) or not case.is_dir():
        raise ValueError(f"Missing or escaping case directory: {row['case_id']}")
    report_path, packet_path = case / "report.json", case / "packet.json"
    if report_path.is_symlink():
        raise ValueError(f"Report must not be a symbolic link: {row['case_id']}")
    report = builder.load_json(report_path.read_bytes()) if report_path.is_file() else None
    placeholder = None
    if report is not None:
        if not isinstance(report, dict) or report.get("packet_id") != row["case_id"]:
            raise ValueError(f"Invalid builder report for {row['case_id']}.")
        if report.get("status") == "not_run":
            # Older finalization wrote reports even when no worker was ever started.
            errors = report.get("errors", [])
            if (
                worker.get("agent_id") or (case / "selection.json").exists()
                or packet_path.exists() or not errors
                or any(item.get("code") != "worker_not_run" for item in errors)
            ):
                raise ValueError(f"not_run report contains attempt evidence: {row['case_id']}")
            placeholder, report = report_path, None

    if report is None:
        attempted = (
            worker.get("agent_id") or packet_path.exists() or (case / "selection.json").exists()
        )
        if attempted:
            if worker.get("finished_at_utc"):
                report = failed_execution(case, row, worker)
                status = "failed"
            else:
                status = "running"
        else:
            status = "not_run"
    else:
        status = REPORT_STATUSES.get(report.get("status"))
        if status is None:
            raise ValueError(f"Unrecognized builder status for {row['case_id']}.")

    if status == "succeeded":
        if report.get("mechanical_valid") is not True or not packet_path.is_file():
            raise ValueError(f"Candidate packet or mechanical validity missing for {row['case_id']}.")
    counts = (report or {}).get("counts", {})
    reason = (report or {}).get("reason") or "; ".join(
        item.get("message") or item.get("code", "")
        for item in (report or {}).get("errors", [])
    )
    if status == "not_run":
        reason = worker.get("error", "")
    return {
        **row, "status": status,
        **{key: counts.get(key, 0) for key in coordinator.RESULT_COLUMNS[3:7]},
        "packet_path": (
            packet_path.relative_to(builder.PROJECT_ROOT).as_posix()
            if status == "succeeded" else ""
        ),
        "reason": reason,
    }, placeholder


def refresh(output: Path) -> dict:
    """Refresh outcomes without closing unstarted work or retrying any worker."""
    activate_batch(output)
    metadata, assignments = builder.read_batch(output)
    builder.verify_code_snapshot(output, metadata)
    workers = metadata.get("workers", {})
    if not isinstance(workers, dict):
        raise ValueError("batch.json workers must be an object keyed by case ID.")
    rows, placeholders = [], []
    for row in assignments:
        worker = workers.get(row["case_id"], {})
        if not isinstance(worker, dict):
            raise ValueError(f"Invalid worker metadata for {row['case_id']}.")
        result, placeholder = case_result(output, row, worker)
        rows.append(result)
        if placeholder is not None:
            placeholders.append(placeholder)

    for path in placeholders:
        path.unlink()
    if placeholders:
        metadata["cleared_not_run_reports"] = (
            metadata.get("cleared_not_run_reports", 0) + len(placeholders)
        )
    counts = dict(Counter(row["status"] for row in rows))
    pending = counts.get("not_run", 0) + counts.get("running", 0)
    metadata.update(
        progress_version=VERSION, outcome_counts=counts,
        builder_execution="frozen_archive", snapshot_runtime_version=frozen_runtime.VERSION,
        status="in_progress" if pending else "complete",
        updated_at_utc=coordinator.utc_now(),
    )
    if pending:
        metadata.pop("completed_at_utc", None)
    else:
        metadata.setdefault("completed_at_utc", coordinator.utc_now())
    write_results(output, rows)
    builder.write_json(output / "batch.json", metadata)
    return {
        "batch_dir": output.relative_to(builder.PROJECT_ROOT).as_posix(),
        "status": metadata["status"], "outcome_counts": counts,
        "remaining_not_run": counts.get("not_run", 0),
    }


def batch_output(csv_path: Path, explicit: Path | None) -> Path:
    """Use one folder per CSV, also reusing a single existing run_001 layout."""
    if explicit is not None:
        return frozen_runtime.batch_directory(explicit)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", csv_path.stem):
        raise ValueError("Batch CSV filename must contain only letters, digits, _ or -.")
    output = frozen_runtime.batch_directory(frozen_runtime.EXPERIMENT_ROOT / "outputs" / csv_path.stem)
    if output.exists() and not (output / "batch.json").is_file():
        previous = list(output.glob("run_*/batch.json"))
        if len(previous) != 1:
            raise ValueError("Existing batch is ambiguous; select its --output-dir explicitly.")
        output = frozen_runtime.batch_directory(previous[0].parent)
    return output


def prepare(args: argparse.Namespace) -> dict:
    csv_path = args.batch_csv
    if not csv_path.is_absolute():
        csv_path = frozen_runtime.EXPERIMENT_ROOT / csv_path
    if csv_path.suffix.lower() != ".csv":
        raise ValueError("--batch-csv must name a CSV file.")
    output = batch_output(csv_path, args.output_dir)
    if output.exists():
        activate_batch(output)
        rows = builder.assignment_rows(csv_path.read_bytes())
        metadata, frozen_rows = builder.read_batch(output)
        builder.verify_code_snapshot(output, metadata)
        if rows != frozen_rows:
            raise ValueError("CSV membership/order changed; keep the existing batch's list.")
        if args.corpus_root and args.corpus_root.resolve() != Path(metadata["corpus_root"]).resolve():
            raise ValueError("Corpus root differs from the initialized batch.")
    else:
        # Only new batches need the current workspace's initialization dependencies.
        import batch as live_coordinator

        live_coordinator.initialize(argparse.Namespace(
            batch_csv=csv_path, output_dir=output,
            corpus_root=args.corpus_root or corpus_root(),
        ))
    return refresh(output)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("prepare", help="Initialize once or reopen the same batch.")
    setup.add_argument("--batch-csv", type=Path, required=True)
    setup.add_argument("--corpus-root", type=Path)
    setup.add_argument("--output-dir", type=Path)
    update = commands.add_parser(
        "refresh", help="Update statuses while leaving unstarted cases resumable.",
    )
    update.add_argument("--batch-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            result = prepare(args)
        else:
            result = refresh(frozen_runtime.batch_directory(args.batch_dir))
    except (OSError, UnicodeError, ValueError, ImportError, BadZipFile) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
