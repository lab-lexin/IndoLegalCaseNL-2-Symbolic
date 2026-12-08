"""Export selected Luna candidates without changing their packets or batch evidence."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from spo_legal.checks.inputs.packet import check_packet

from .catalog import DEFAULT_AUDIT, INDEX_COLUMNS, index_row, read_catalog
from .paths import resolve_project_path

VERSION = "1.2.0"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SECTIONIZER_OUTPUTS = PROJECT_ROOT / "data_preparation/codex_luna_sectionizer/outputs"
POOL_ROOT = PROJECT_ROOT / "data/nl_packets"
DEFAULT_POLICY = PROJECT_ROOT / "configs/data/export.json"
STATUSES = {"succeeded", "failed", "skipped", "running", "not_run"}
DECISION_COLUMNS = [
    "packet_id", "source_path", "batch_dir", "status", "mechanical_valid",
    "review_status", "review_notes", "included", "reason", "packet_path", "report_path",
    "packet_sha256", "report_sha256",
]


def fingerprint(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def project_path(value: str | Path) -> Path:
    """Resolve recorded project-relative paths without following an escaping link."""
    path = resolve_project_path(value, PROJECT_ROOT)
    if not path.is_relative_to(PROJECT_ROOT):
        raise ValueError(f"Path is outside the project: {value}")
    return path


def relative(path: Path) -> str:
    return path.relative_to(PROJECT_ROOT).as_posix()


def json_object(raw: bytes) -> dict[str, Any]:
    value = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object.")
    return value


def csv_records(raw: bytes) -> list[dict[str, str]]:
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
        raise ValueError("CSV needs unique named columns.")
    rows = list(reader)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError("CSV contains an incomplete or extra field.")
    return rows


def normalized_label(value: str) -> str:
    return " ".join(value.split()).casefold()


def configured_arguments(args: argparse.Namespace) -> argparse.Namespace:
    """Resolve one saved export recipe or the existing explicit CLI arguments."""
    fields = {
        "dataset_id", "collection", "categories_any", "batch_dir", "policy",
        "audit", "review_csv", "review_policy",
    }
    args.configuration = None
    if args.config is not None:
        if any(getattr(args, field) is not None for field in fields):
            raise ValueError("Choose --config or explicit export arguments, not both.")
        path = project_path(args.config)
        raw = path.read_bytes()
        config = json_object(raw)
        required = {"format_version", "dataset_id", "collection", "categories_any", "batch_dirs"}
        optional = {"policy", "audit", "review_csv", "review_policy"}
        if not required <= config.keys() or config.keys() - required - optional:
            raise ValueError("Invalid export configuration fields.")
        if type(config["format_version"]) is not int or config["format_version"] != 1:
            raise ValueError("Unsupported export configuration version.")
        values = {key: value for key, value in config.items() if key != "format_version"}
        values["batch_dir"] = values.pop("batch_dirs")
        for key, value in values.items():
            setattr(args, key, value)
        args.configuration = {"path": relative(path), "sha256": fingerprint(raw), "effective": config}
    if not isinstance(args.dataset_id, str) or not args.dataset_id:
        raise ValueError("Supply a dataset ID through --config or --dataset-id.")
    if not isinstance(args.batch_dir, list) or not args.batch_dir:
        raise ValueError("Supply at least one batch directory.")
    for value in args.batch_dir:
        if not isinstance(value, (str, Path)) or not str(value).strip():
            raise ValueError("Batch directories must be nonempty paths.")
    args.policy = DEFAULT_POLICY if args.policy is None else args.policy
    args.audit = DEFAULT_AUDIT if args.audit is None else args.audit
    for key in ("policy", "audit", "review_csv"):
        value = getattr(args, key)
        if value is not None and (not isinstance(value, (str, Path)) or not str(value).strip()):
            raise ValueError(f"{key} must be a nonempty path.")
    if args.review_policy not in (None, "require_accepted", "allow_pending"):
        raise ValueError("Unrecognized review policy.")
    return args


def read_policy(path: Path, override: str | None) -> tuple[dict, set[str], dict]:
    raw = path.read_bytes()
    policy = json_object(raw)
    expected = {"version", "review_policy", "exclude_source_csvs", "article_labels_any"}
    if set(policy) != expected or policy["version"] != "nl-export-v1":
        raise ValueError("Use the nl-export-v1 policy fields exactly.")
    if override is not None:
        policy["review_policy"] = override
    if policy["review_policy"] not in {"require_accepted", "allow_pending"}:
        raise ValueError("Unrecognized review policy.")
    for key in ("exclude_source_csvs", "article_labels_any"):
        if not isinstance(policy[key], list) or any(
            not isinstance(item, str) or not item.strip() for item in policy[key]
        ):
            raise ValueError(f"{key} must contain nonempty strings.")
    excluded, inputs = set(), []
    for filename in policy["exclude_source_csvs"]:
        source = project_path(filename)
        data = source.read_bytes()
        rows = csv_records(data)
        if any(set(row) != {"source_path"} or not row["source_path"] for row in rows):
            raise ValueError(f"Exclusions need one source_path column: {filename}")
        excluded.update(row["source_path"].replace("\\", "/").casefold() for row in rows)
        inputs.append({"path": relative(source), "sha256": fingerprint(data), "rows": len(rows)})
    return policy, excluded, {
        "path": relative(path), "sha256": fingerprint(raw), "effective": policy,
        "exclusion_inputs": inputs, "excluded_source_count": len(excluded),
    }


def read_reviews(path: Path | None) -> tuple[dict[str, dict], dict | None]:
    if path is None:
        return {}, None
    raw = path.read_bytes()
    result = {}
    for row in csv_records(raw):
        if set(row) != {"packet_id", "decision", "notes"}:
            raise ValueError("Review CSV columns must be packet_id,decision,notes.")
        identifier = row["packet_id"]
        if not identifier or identifier in result:
            raise ValueError("Review packet IDs must be nonempty and unique.")
        if row["decision"] not in {"accepted", "rejected", "pending"}:
            raise ValueError(f"Invalid review decision for {identifier}.")
        result[identifier] = row
    return result, {"path": relative(path), "sha256": fingerprint(raw), "rows": len(result)}


def batch_rows(batch: Path) -> tuple[list[dict[str, str]], dict, dict]:
    if batch == SECTIONIZER_OUTPUTS or not batch.is_relative_to(SECTIONIZER_OUTPUTS.resolve()):
        raise ValueError("Choose an existing batch under the sectionizer outputs/.")
    metadata_raw = (batch / "batch.json").read_bytes()
    metadata = json_object(metadata_raw)
    raw = (batch / "cases.csv").read_bytes()
    rows = csv_records(raw)
    required = {"case_id", "source_path", "status", "packet_path"}
    if not rows or any(not required.issubset(row) or row["status"] not in STATUSES for row in rows):
        raise ValueError(f"Invalid or empty progress table: {relative(batch)}")
    frozen_path = project_path(batch / metadata["input_csv"])
    if not frozen_path.is_relative_to(batch):
        raise ValueError("Frozen assignment list must belong to its batch.")
    frozen_raw = frozen_path.read_bytes()
    frozen = csv_records(frozen_raw)
    if not frozen or any(set(row) != {"source_path"} for row in frozen):
        raise ValueError("Frozen assignment list needs one source_path column.")
    if [row["source_path"] for row in rows] != [row["source_path"] for row in frozen]:
        raise ValueError("Progress membership/order differs from the frozen assignment list.")
    if any(Path(row["source_path"]).stem != row["case_id"] for row in rows):
        raise ValueError("Progress case IDs differ from their assigned XML filenames.")
    archive = project_path(batch / "01_inputs/code.zip")
    if fingerprint(archive.read_bytes()) != metadata.get("code_sha256"):
        raise ValueError("Batch code fingerprint does not match its archive.")
    return rows, metadata, {
        "batch_dir": relative(batch), "progress_sha256": fingerprint(raw),
        "metadata_sha256": fingerprint(metadata_raw),
        "assignment_sha256": fingerprint(frozen_raw), "code_sha256": metadata["code_sha256"],
        "builder_version": metadata.get("builder_version"), "rows": len(rows),
    }


def inspect_candidate(
    batch: Path, row: dict, workers: dict, reviews: dict, policy: dict, excluded: set[str],
) -> tuple[dict, dict | None]:
    """Keep execution, source-copy validity, content review and scope separate."""
    identifier = row["case_id"]
    if not isinstance(identifier, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", identifier):
        raise ValueError("Unsafe case ID in progress table.")
    case = project_path(batch / "cases" / identifier)
    if not case.is_relative_to(batch):
        raise ValueError("Case directory escapes its batch.")
    report_path = project_path(case / "report.json")
    decision = dict.fromkeys(DECISION_COLUMNS, "")
    review = reviews.get(identifier, {"decision": "pending", "notes": ""})
    decision.update(
        packet_id=identifier, source_path=row["source_path"], batch_dir=relative(batch),
        status=row["status"], review_status=review["decision"], review_notes=review["notes"],
        included=False, reason=row["status"],
    )
    if report_path.is_file():
        raw = report_path.read_bytes()
        report = json_object(raw)
        decision.update(
            report_path=relative(report_path), report_sha256=fingerprint(raw),
            mechanical_valid=report.get("mechanical_valid", ""),
        )
    else:
        report = {}
    if row["status"] != "succeeded":
        return decision, None
    if report.get("packet_id") != identifier or report.get("status") != "candidate_needs_review":
        decision["reason"] = "missing_or_inconsistent_report"
        return decision, None
    decision["mechanical_valid"] = report.get("mechanical_valid") is True
    if not decision["mechanical_valid"]:
        decision["reason"] = "mechanical_failure"
        return decision, None
    worker = workers.get(identifier, {})
    if not isinstance(worker, dict):
        raise ValueError(f"Invalid worker metadata for {identifier}.")
    if worker.get("agent_id") and not worker.get("finished_at_utc"):
        decision["reason"] = "worker_not_finished"
        return decision, None
    packet_path = project_path(case / "packet.json")
    if not packet_path.is_file() or project_path(row["packet_path"]) != packet_path:
        decision["reason"] = "missing_or_inconsistent_packet_path"
        return decision, None
    raw = packet_path.read_bytes()
    packet = json_object(raw)
    decision.update(packet_path=relative(packet_path), packet_sha256=fingerprint(raw))
    if packet.get("packet_id") != identifier:
        decision["reason"] = "packet_id_mismatch"
        return decision, None
    checked = check_packet(packet, PROJECT_ROOT)
    if not checked["valid"]:
        decision["reason"] = "source_validation_failed:" + ";".join(
            item["code"] for item in checked["errors"]
        )
        return decision, None
    if row["source_path"].replace("\\", "/").casefold() in excluded:
        decision["reason"] = "development_or_explicit_exclusion"
        return decision, None
    if review["decision"] == "rejected":
        decision["reason"] = "review_rejected"
        return decision, None
    if policy["review_policy"] == "require_accepted" and review["decision"] != "accepted":
        decision["reason"] = "review_pending"
        return decision, None
    desired = {normalized_label(label) for label in policy["article_labels_any"]}
    if desired:
        labels = {
            normalized_label(label)
            for analysis in packet.get("analyses", [])
            for label in analysis.get("articles", [])
        }
        if not desired.intersection(labels):
            decision["reason"] = "outside_article_scope"
            return decision, None
    source, selection = packet["source"], packet["selection"]
    entry = {
        "packet_id": identifier, "case_id": packet.get("case_id"),
        "case_label": packet.get("case_label"),
        "source_path": source["path"], "source_sha256": source["sha256"],
        "start_line": selection["start_line"], "end_line": selection["end_line"],
        "preparation": {
            "batch_dir": relative(batch), "packet_path": relative(packet_path),
            "packet_sha256": decision["packet_sha256"],
            "report_path": relative(report_path), "report_sha256": decision["report_sha256"],
            "review_status": review["decision"],
        },
    }
    decision.update(included=True, reason="included")
    return decision, entry


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def export(args: argparse.Namespace) -> dict:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", args.dataset_id):
        raise ValueError("dataset-id must contain only letters, digits, _ or -.")
    collection = getattr(args, "collection", None)
    if collection is not None and (
        not isinstance(collection, str)
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", collection)
    ):
        raise ValueError("Collection must contain only letters, digits, _ or -.")
    categories = getattr(args, "categories_any", None) or []
    if not isinstance(categories, list) or any(
        not isinstance(value, str) or not value.strip() for value in categories
    ):
        raise ValueError("categories_any must be a list of nonempty category labels.")
    if collection is not None and not categories:
        raise ValueError("A named collection needs an explicit category filter.")
    desired_categories = {normalized_label(value) for value in categories}
    parent = POOL_ROOT / collection if collection is not None else POOL_ROOT
    output = project_path(parent / args.dataset_id)
    if output.exists():
        raise ValueError("Dataset already exists; choose a new ID instead of overwriting it.")
    policy, excluded, policy_record = read_policy(project_path(args.policy), args.review_policy)
    reviews, review_record = read_reviews(project_path(args.review_csv) if args.review_csv else None)
    catalog = read_catalog(project_path(args.audit))
    batches = [project_path(path) for path in args.batch_dir]
    if len(set(batches)) != len(batches):
        raise ValueError("A batch was supplied more than once.")
    decisions, entries, inputs, seen, source_names = [], [], [], set(), set()
    for batch in batches:
        rows, metadata, record = batch_rows(batch)
        if any(row["status"] in {"running", "not_run"} for row in rows):
            raise ValueError(f"Batch is unfinished: {relative(batch)}")
        inputs.append(record)
        workers = metadata.get("workers", {})
        if not isinstance(workers, dict):
            raise ValueError("Batch workers must be keyed by case ID.")
        for row in rows:
            source_name = row["source_path"].replace("\\", "/").casefold()
            if row["case_id"].casefold() in seen or source_name in source_names:
                raise ValueError("Repeated case/source across batches; choose one attempt explicitly.")
            seen.add(row["case_id"].casefold())
            source_names.add(source_name)
            decision, entry = inspect_candidate(batch, row, workers, reviews, policy, excluded)
            decisions.append(decision)
            if entry is not None:
                entry.update(catalog.describe(row["source_path"], entry["source_sha256"]))
                if desired_categories and normalized_label(entry["category"]) not in desired_categories:
                    decision.update(included=False, reason="outside_category_scope")
                    continue
                entry["packet_path"] = relative(output / "packets" / f"{entry['packet_id']}.json")
                entries.append(entry)
        if (
            fingerprint((batch / "cases.csv").read_bytes()) != record["progress_sha256"]
            or fingerprint((batch / "batch.json").read_bytes()) != record["metadata_sha256"]
        ):
            raise ValueError("Batch progress/metadata changed during export; retry after it settles.")
    summary = {
        "version": VERSION, "dataset_id": args.dataset_id, "status": "building",
        "collection": collection, "categories_any": categories,
        "configuration": getattr(args, "configuration", None),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "export_code_sha256": fingerprint(Path(__file__).read_bytes()),
        "policy": policy_record, "reviews": review_record, "batches": inputs,
        "reference_audit": catalog.provenance,
        "considered": len(decisions), "included": len(entries),
        "excluded": len(decisions) - len(entries),
        "decision_counts": dict(Counter(row["reason"] for row in decisions)),
        "content_review_performed_by_exporter": False, "splits_assigned": False,
    }
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "summary.json", summary)
    try:
        if entries:
            (output / "packets").mkdir()
        for entry in entries:
            original = project_path(entry["preparation"]["packet_path"])
            raw = original.read_bytes()
            if fingerprint(raw) != entry["preparation"]["packet_sha256"]:
                raise ValueError("A selected packet changed after inspection.")
            project_path(entry["packet_path"]).write_bytes(raw)
        with (output / "selection.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=DECISION_COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(decisions)
        with (output / "index.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=INDEX_COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(index_row(entry) for entry in entries)
        write_json(output / "manifest.json", {
            "version": "nl-packet-pool-v2", "dataset_id": args.dataset_id,
            "collection": collection, "categories_any": categories,
            "reference_audit": catalog.provenance,
            "split": "unassigned", "entries": entries,
        })
        summary["status"] = "complete"
    except Exception as error:
        summary.update(status="failed", error=f"{type(error).__name__}: {error}")
        raise
    finally:
        write_json(output / "summary.json", summary)
    return {"output_dir": relative(output), **{key: summary[key] for key in (
        "status", "considered", "included", "excluded",
    )}}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="Saved export recipe; replaces explicit input options.")
    parser.add_argument(
        "--batch-dir", type=Path, action="append",
        help="Existing named batch directory; repeat for multiple batches, in order.",
    )
    parser.add_argument("--dataset-id", help="New immutable export name under data/nl_packets/.")
    parser.add_argument("--collection", help="Category folder, such as theft; requires --category.")
    parser.add_argument("--category", dest="categories_any", action="append", help="Allowed audit category; repeat for several.")
    parser.add_argument("--policy", type=Path, help="Project-relative policy JSON.")
    parser.add_argument("--audit", type=Path, help="Reference XML audit CSV.")
    parser.add_argument("--review-csv", type=Path, help="Supplied packet_id,decision,notes review table.")
    parser.add_argument(
        "--review-policy", choices=("require_accepted", "allow_pending"),
        help="Explicitly override the policy's review requirement; preserve review status.",
    )
    args = parser.parse_args(argv)
    try:
        result = export(configured_arguments(args))
    except (OSError, UnicodeError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
