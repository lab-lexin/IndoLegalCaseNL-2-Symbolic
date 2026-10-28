"""Initialize compact sectionizer batches and aggregate their saved builder reports."""

from __future__ import annotations

import argparse
import csv
import json
import platform
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import build_packet as builder


RESULT_COLUMNS = [
    "case_id", "source_path", "status", "article_analyses", "element_discussions",
    "target_slices", "context_slices", "packet_path", "reason",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def worker_request(output: Path, row: dict, source: Path, guide: str, schema: str) -> str:
    """Assemble the exact assigned task once, including the full guide and schema."""
    relative = output.relative_to(builder.PROJECT_ROOT).as_posix()
    case = f"{relative}/cases/{row['case_id']}"
    command = (
        "python -B -X utf8 "
        "data_preparation/codex_luna_sectionizer/scripts/build_packet.py "
        f'--batch-dir "{relative}" --case-id "{row["case_id"]}"'
    )
    return (
        "# Sectionize this judgment\n\n"
        f"Project root: {builder.PROJECT_ROOT}\n"
        f"Assigned XML: {source}\n"
        f"Source-relative path: {row['source_path']}\n"
        f"Case ID: {row['case_id']}\n"
        f"Selection file: {case}/selection.json\n\n"
        "Read this XML and apply the instructions and schema below. Save the proposed\n"
        "line/column locations in selection.json using a JSON serializer. Calculate\n"
        "positions with Python from the original source; do not count characters\n"
        "mentally. Parse the saved file. For select decisions, inspect every span\n"
        "with the archived builder's Document.resolve/pieces helpers before building. Put\n"
        "substantive observations in the selection's notes field.\n\n"
        "Run the following command once from the project root, including for skip:\n\n"
        f"```powershell\n{command}\n```\n\n"
        "Report the case ID and saved builder status. If execution prevents a report\n"
        "from being written, report the observed error. Keep the saved attempt.\n\n"
        f"## Sectionizing instructions\n\n{guide.rstrip()}\n\n"
        f"## Selection schema\n\n```json\n{schema.rstrip()}\n```\n"
    )


def write_results(output: Path, rows: list[dict]) -> None:
    with (output / "cases.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=RESULT_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def next_output_directory(batch_name: str) -> Path:
    """Group attempts by CSV name without overwriting a previous run."""
    if not batch_name or any(
        character not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
        for character in batch_name
    ):
        raise ValueError("Batch CSV filename must contain only letters, digits, _ or -.")
    parent = builder.batch_directory(builder.EXPERIMENT_ROOT / "outputs" / batch_name)
    number = 1
    while (parent / f"run_{number:03d}").exists():
        number += 1
    return parent / f"run_{number:03d}"


def initialize(args: argparse.Namespace) -> Path:
    csv_path = args.batch_csv
    if not csv_path.is_absolute():
        csv_path = builder.EXPERIMENT_ROOT / csv_path
    if csv_path.suffix.lower() != ".csv":
        raise ValueError("--batch-csv must name a CSV file.")
    csv_raw = csv_path.read_bytes()
    rows = builder.assignment_rows(csv_raw)
    sources = [builder.source_file(args.corpus_root, row["source_path"]) for row in rows]
    if len(set(sources)) != len(sources):
        raise ValueError("Different CSV entries resolve to the same source XML.")

    guide = (builder.EXPERIMENT_ROOT / "prompts/sectionizing.md").read_text(encoding="utf-8-sig")
    schema_raw = builder.SCHEMA_PATH.read_bytes()
    prompt_raw = (builder.EXPERIMENT_ROOT / "prompts/coordinator.md").read_bytes()
    code = {
        path.relative_to(builder.PROJECT_ROOT).as_posix(): path.read_bytes()
        for path in builder.CODE_PATHS
    }
    output = builder.batch_directory(
        args.output_dir if args.output_dir else next_output_directory(csv_path.stem)
    )
    if output.exists():
        raise ValueError("Choose a new batch directory; existing outputs are preserved.")
    inputs = output / "01_inputs"
    inputs.mkdir(parents=True)
    (inputs / csv_path.name).write_bytes(csv_raw)
    (inputs / "coordinator_prompt.md").write_bytes(prompt_raw)
    (inputs / "selection.schema.json").write_bytes(schema_raw)
    with ZipFile(inputs / "code.zip", "x", compression=ZIP_DEFLATED) as archive:
        for name, raw in code.items():
            archive.writestr(name, raw)

    metadata = {
        "batch_id": csv_path.stem, "run_id": output.name, "created_at_utc": utc_now(),
        "batch_csv": (
            csv_path.resolve().relative_to(builder.EXPERIMENT_ROOT).as_posix()
            if csv_path.resolve().is_relative_to(builder.EXPERIMENT_ROOT)
            else str(csv_path.resolve())
        ),
        "input_csv": f"01_inputs/{csv_path.name}",
        "corpus_root": str(args.corpus_root.resolve()),
        "builder_version": builder.VERSION, "selection_contract": builder.SELECTION_VERSION,
        "python_version": platform.python_version(), "scope": builder.DEFAULT_SCOPE,
        "worker_settings_requested": {
            "model": "gpt-6-luna", "reasoning_effort": "high",
            "fork_turns": "none", "max_concurrent": 3,
        },
        "code_sha256": builder.digest((inputs / "code.zip").read_bytes()),
        "workers": {},
    }
    builder.write_json(output / "batch.json", metadata)
    results = []
    for row, source in zip(rows, sources):
        case = output / "cases" / row["case_id"]
        case.mkdir(parents=True)
        (case / "request.txt").write_text(
            worker_request(output, row, source, guide, schema_raw.decode("utf-8-sig")),
            encoding="utf-8", newline="\n",
        )
        results.append({**row, "status": "not_run"})
    write_results(output, results)
    return output


def execution_failure(case: Path, row: dict, worker: dict) -> dict:
    """Retain a missing builder outcome without inventing a successful selection."""
    launched = bool(worker.get("agent_id")) or (case / "selection.json").is_file()
    report = {
        "packet_id": row["case_id"], "status": "failed" if launched else "not_run",
        "mechanical_valid": False, "content_review": "not_performed",
        "errors": [{
            "code": "worker_execution_failed" if launched else "worker_not_run",
            "message": worker.get("error") or "No builder report was produced.",
        }],
    }
    builder.write_json(case / "report.json", report)
    return report


def finalize(args: argparse.Namespace) -> tuple[Path, dict]:
    output = builder.batch_directory(args.batch_dir)
    metadata, assignments = builder.read_batch(output)
    builder.verify_code_snapshot(output, metadata)
    workers = metadata.get("workers", {})
    if not isinstance(workers, dict):
        raise ValueError("batch.json workers must be an object keyed by case ID.")
    results = []
    for row in assignments:
        case = output / "cases" / row["case_id"]
        report_path = case / "report.json"
        worker = workers.get(row["case_id"], {})
        if not isinstance(worker, dict):
            raise ValueError(f"Invalid worker metadata for {row['case_id']}.")
        report = (
            builder.load_json(report_path.read_bytes()) if report_path.is_file()
            else execution_failure(case, row, worker)
        )
        if report.get("packet_id") != row["case_id"] or report.get("status") not in {
            "candidate_needs_review", "failed", "skipped", "not_run",
        }:
            raise ValueError(f"Invalid builder report for {row['case_id']}.")
        packet = case / "packet.json"
        built = report["status"] == "candidate_needs_review"
        if built and not packet.is_file():
            raise ValueError(f"Candidate packet missing for {row['case_id']}.")
        counts = report.get("counts", {})
        reason = report.get("reason") or "; ".join(
            item.get("message", item["code"]) for item in report["errors"]
        )
        results.append({
            **row, "status": report["status"],
            **{key: counts.get(key, 0) for key in RESULT_COLUMNS[3:7]},
            "packet_path": packet.relative_to(builder.PROJECT_ROOT).as_posix() if built else "",
            "reason": reason,
        })
    write_results(output, results)
    counts = dict(Counter(row["status"] for row in results))
    metadata.update(completed_at_utc=utc_now(), outcome_counts=counts)
    builder.write_json(output / "batch.json", metadata)
    return output, counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("init", help="Validate a CSV and prepare frozen worker requests.")
    setup.add_argument("--batch-csv", type=Path, required=True)
    setup.add_argument(
        "--corpus-root", type=Path,
        default=builder.PROJECT_ROOT.parent.parent / "indo-law/dataset",
    )
    setup.add_argument("--output-dir", type=Path)
    finish = commands.add_parser("finalize", help="Aggregate existing reports into cases.csv.")
    finish.add_argument("--batch-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "init":
            output, counts = initialize(args), None
        else:
            output, counts = finalize(args)
    except (OSError, UnicodeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    result = {"batch_dir": output.relative_to(builder.PROJECT_ROOT).as_posix()}
    if counts is not None:
        result["outcome_counts"] = counts
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
