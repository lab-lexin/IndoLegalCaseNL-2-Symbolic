"""Profile a preserved XML corpus; write deterministic measurements without editing it."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import sys
import time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPT_VERSION = "1.0.2"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = PROJECT_ROOT / "data_preparation/outputs/xml_audit"
METRIC_COLUMNS = [
    "text_char_count",
    "token_count",
    "unk_count",
    "unk_per_1000_tokens",
    "replacement_char_count",
]
FILE_COLUMNS = [
    "source_path",
    "source_sha256",
    "file_size_bytes",
    "audit_status",
    "error_type",
    "error_message",
    "root_tag",
    "filename_id_match",
    "missing_metadata",
    "blank_metadata",
    "unknown_metadata",
    "extra_metadata",
    "section_count",
    "distinct_section_count",
    "expected_section_count_present",
    "missing_expected_sections",
    "empty_sections",
    "repeated_section_tags",
    "unexpected_section_tags",
    "nested_section_count",
    "unsectioned_text_char_count",
    *METRIC_COLUMNS,
    "duplicate_file_count",
    "duplicate_case_id_count",
    "flags",
]
SECTION_COLUMNS = [
    "source_path",
    "case_id",
    "section_index",
    "section_tag",
    "tag_occurrence",
    "nested_element_count",
    *METRIC_COLUMNS,
    "flags",
]


@dataclass(frozen=True)
class Rules:
    """Versioned expectations describe the supplied corpus, not legal completeness."""

    configuration: dict[str, Any]
    configuration_sha256: str
    root_tag: str
    sections: tuple[str, ...]
    metadata: tuple[str, ...]
    distributions: tuple[str, ...]
    unknown_values: frozenset[str]
    unk_token: str


def load_rules(path: Path) -> Rules:
    raw = path.read_bytes()
    config = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(config, dict):
        raise ValueError("audit configuration must be a JSON object")
    for key in ("protocol_version", "expected_root_tag", "unk_token"):
        if not isinstance(config.get(key), str) or not config[key].strip():
            raise ValueError(f"{key} must be a nonempty string")
    for key in (
        "expected_section_tags",
        "metadata_fields",
        "metadata_distribution_fields",
        "unknown_metadata_values",
    ):
        values = config.get(key)
        if not isinstance(values, list) or not all(
            isinstance(value, str) and value.strip() for value in values
        ):
            raise ValueError(f"{key} must be a list of nonempty strings")
        if len(values) != len(set(values)):
            raise ValueError(f"{key} must not contain duplicate values")
    if "id" not in config["metadata_fields"]:
        raise ValueError("metadata_fields must include id")
    if not set(config["metadata_distribution_fields"]) <= set(
        config["metadata_fields"]
    ):
        raise ValueError("metadata distributions must refer to configured fields")
    return Rules(
        configuration=config,
        configuration_sha256=hashlib.sha256(raw).hexdigest(),
        root_tag=config["expected_root_tag"],
        sections=tuple(config["expected_section_tags"]),
        metadata=tuple(config["metadata_fields"]),
        distributions=tuple(config["metadata_distribution_fields"]),
        unknown_values=frozenset(
            value.strip().casefold() for value in config["unknown_metadata_values"]
        ),
        unk_token=config["unk_token"],
    )


def discover_xml(source: Path) -> list[Path]:
    """Fail visibly on inaccessible directories instead of silently skipping them."""

    def fail(error: OSError) -> None:
        raise error

    paths = []
    for directory, _, names in os.walk(source, onerror=fail, followlinks=False):
        paths.extend(
            Path(directory) / name
            for name in names
            if Path(name).suffix.casefold() == ".xml"
        )
    return sorted(paths, key=lambda path: path.relative_to(source).as_posix())


def text_metrics(text: str, unk_token: str) -> dict[str, int | float | None]:
    """Count exact whitespace-delimited unknown tokens; zero-token rates are NA."""
    text = text.strip()
    tokens = text.split()
    unknown = tokens.count(unk_token)
    return {
        "text_char_count": len(text),
        "token_count": len(tokens),
        "unk_count": unknown,
        "unk_per_1000_tokens": round(1000 * unknown / len(tokens), 6)
        if tokens
        else None,
        "replacement_char_count": text.count("\ufffd"),
    }


def audit_xml(
    path: Path, source: Path, rules: Rules
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    row: dict[str, Any] = {
        "source_path": path.relative_to(source).as_posix(),
        "flags": [],
    }
    try:
        raw = path.read_bytes()
    except OSError as error:
        row.update(
            audit_status="read_error",
            error_type=type(error).__name__,
            error_message=str(error),
            flags=["read_error"],
        )
        return row, []
    row.update(source_sha256=hashlib.sha256(raw).hexdigest(), file_size_bytes=len(raw))
    try:
        root = ET.fromstring(raw)
    except (ET.ParseError, LookupError, UnicodeError, ValueError) as error:
        row.update(
            audit_status="parse_error",
            error_type=type(error).__name__,
            error_message=str(error),
            flags=["parse_error"],
        )
        return row, []

    row.update(audit_status="parsed", root_tag=root.tag)
    if root.tag != rules.root_tag:
        row["flags"].append("unexpected_root_tag")
    for field in rules.metadata:
        row[f"meta_{field}"] = root.get(field)
    for column, condition in (
        ("missing_metadata", lambda key: key not in root.attrib),
        (
            "blank_metadata",
            lambda key: key in root.attrib and not root.attrib[key].strip(),
        ),
        (
            "unknown_metadata",
            lambda key: root.get(key, "").strip().casefold() in rules.unknown_values,
        ),
    ):
        row[column] = [field for field in rules.metadata if condition(field)]
        if row[column]:
            row["flags"].append(column)
    row["extra_metadata"] = {
        key: value for key, value in root.attrib.items() if key not in rules.metadata
    }
    case_id = root.get("id", "").strip()
    if case_id and case_id.casefold() not in rules.unknown_values:
        row["filename_id_match"] = int(path.stem == case_id)
        if not row["filename_id_match"]:
            row["flags"].append("filename_id_mismatch")

    tags = Counter(child.tag for child in root)
    row.update(
        section_count=len(root),
        distinct_section_count=len(tags),
        expected_section_count_present=len(set(tags) & set(rules.sections)),
        missing_expected_sections=[tag for tag in rules.sections if tag not in tags],
        repeated_section_tags=sorted(tag for tag, count in tags.items() if count > 1),
        unexpected_section_tags=sorted(set(tags) - set(rules.sections)),
        empty_sections=[],
        nested_section_count=0,
    )
    sections = []
    occurrences: Counter[str] = Counter()
    text_parts = [root.text or ""]
    outside_parts = [root.text or ""]
    for index, child in enumerate(root, 1):
        text = "".join(child.itertext())
        text_parts.extend((text, child.tail or ""))
        outside_parts.append(child.tail or "")
        occurrences[child.tag] += 1
        metrics = text_metrics(text, rules.unk_token)
        nested = sum(1 for _ in child.iter()) - 1
        flags = []
        if not metrics["text_char_count"]:
            flags.append("empty_section")
            row["empty_sections"].append(f"{index}:{child.tag}")
        if child.tag not in rules.sections:
            flags.append("unexpected_section_tag")
        if nested:
            flags.append("nested_markup")
            row["nested_section_count"] += 1
        if metrics["unk_count"]:
            flags.append("unk_present")
        if metrics["replacement_char_count"]:
            flags.append("replacement_char_present")
        sections.append(
            {
                "source_path": row["source_path"],
                "case_id": root.get("id"),
                "section_index": index,
                "section_tag": child.tag,
                "tag_occurrence": occurrences[child.tag],
                "nested_element_count": nested,
                **metrics,
                "flags": flags,
            }
        )
    row["unsectioned_text_char_count"] = sum(
        len(part.strip()) for part in outside_parts
    )
    row.update(text_metrics("\n".join(text_parts), rules.unk_token))
    for column in (
        "missing_expected_sections",
        "empty_sections",
        "repeated_section_tags",
        "unexpected_section_tags",
    ):
        if row[column]:
            row["flags"].append(column)
    for column, flag in (
        ("nested_section_count", "nested_markup"),
        ("unsectioned_text_char_count", "unsectioned_text"),
        ("unk_count", "unk_present"),
        ("replacement_char_count", "replacement_char_present"),
    ):
        if row[column]:
            row["flags"].append(flag)
    if not row["text_char_count"]:
        row["flags"].append("empty_document_text")
    return row, sections


def record_duplicates(rows: list[dict[str, Any]], rules: Rules) -> None:
    """Annotate every member, retaining both identical files and repeated case IDs."""
    hashes = Counter(row["source_sha256"] for row in rows if row.get("source_sha256"))
    ids = Counter(
        row["meta_id"].strip()
        for row in rows
        if row.get("meta_id")
        and row["meta_id"].strip()
        and row["meta_id"].strip().casefold() not in rules.unknown_values
    )
    for row in rows:
        digest = row.get("source_sha256")
        if digest:
            row["duplicate_file_count"] = hashes[digest]
            if hashes[digest] > 1:
                row["flags"].append("duplicate_file")
        case_id = (row.get("meta_id") or "").strip()
        if case_id in ids:
            row["duplicate_case_id_count"] = ids[case_id]
            if ids[case_id] > 1:
                row["flags"].append("duplicate_case_id")


def source_fingerprint(rows: list[dict[str, Any]]) -> str:
    """Hash ordered relative-path / source-byte-hash pairs, including unreadable rows."""
    digest = hashlib.sha256()
    for row in rows:
        pair = [row["source_path"], row.get("source_sha256")]
        digest.update((json.dumps(pair, ensure_ascii=False) + "\n").encode("utf-8"))
    return digest.hexdigest()


def build_summary(
    rows: list[dict[str, Any]],
    section_stats: dict[str, Counter[str]],
    rules: Rules,
) -> dict[str, Any]:
    parsed = [row for row in rows if row["audit_status"] == "parsed"]
    parsed_count = len(parsed)
    flags = Counter(flag for row in rows for flag in row["flags"])
    metadata = {}
    for field in rules.metadata:
        counts: dict[str, Any] = {
            "assessed_files": parsed_count,
            **{
                column: sum(field in row[column] for row in parsed)
                for column in (
                    "missing_metadata",
                    "blank_metadata",
                    "unknown_metadata",
                )
            },
        }
        if field in rules.distributions:
            counts["supplied_value_counts"] = dict(
                Counter(
                    row[f"meta_{field}"]
                    for row in parsed
                    if row[f"meta_{field}"] is not None
                )
            )
        metadata[field] = counts
    text = {
        column: sum(row[column] for row in parsed)
        for column in METRIC_COLUMNS
        if column != "unk_per_1000_tokens"
    }
    tokens = text["token_count"]
    text["unk_per_1000_tokens"] = (
        round(1000 * text["unk_count"] / tokens, 6) if tokens else None
    )
    duplicates = {}
    for name, column, key in (
        ("identical_files", "duplicate_file_count", "source_sha256"),
        ("repeated_case_ids", "duplicate_case_id_count", "meta_id"),
    ):
        members = [row for row in rows if row.get(column, 0) > 1]
        groups = len({row[key].strip() for row in members})
        duplicates[name] = {
            "groups": groups,
            "files_in_groups": len(members),
            "excess_files": len(members) - groups,
        }
    return {
        "protocol_version": rules.configuration["protocol_version"],
        "script_version": SCRIPT_VERSION,
        "source_manifest_sha256": source_fingerprint(rows),
        "source_fingerprint_complete": all(row.get("source_sha256") for row in rows),
        "file_count": len(rows),
        "audit_status_counts": dict(Counter(row["audit_status"] for row in rows)),
        "parsed_file_count": parsed_count,
        "files_without_detected_flags": sum(not row["flags"] for row in rows),
        "flag_counts": dict(flags),
        "flag_denominator_all_files": len(rows),
        "flag_percent_all_files": {
            flag: round(100 * count / len(rows), 6) for flag, count in flags.items()
        },
        "metadata": metadata,
        "sections": {
            "assessed_files": parsed_count,
            "total_occurrences": sum(row["section_count"] for row in parsed),
            "section_count_distribution": dict(
                Counter(str(row["section_count"]) for row in parsed)
            ),
            "distinct_section_count_distribution": dict(
                Counter(str(row["distinct_section_count"]) for row in parsed)
            ),
            "missing_expected_tag_counts": dict(
                Counter(
                    tag for row in parsed for tag in row["missing_expected_sections"]
                )
            ),
            "per_tag": {tag: dict(counts) for tag, counts in section_stats.items()},
        },
        "text": {"assessed_files": parsed_count, **text},
        "duplicates": duplicates,
    }


def csv_row(row: dict[str, Any], columns: list[str]) -> dict[str, Any]:
    return {
        key: json.dumps(row[key], ensure_ascii=False, separators=(",", ":"))
        if isinstance(row.get(key), (list, dict))
        else row.get(key)
        for key in columns
    }


def write_json(path: Path, value: Any) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def positive_integer(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument(
        "--config", type=Path,
        default=PROJECT_ROOT / "configs/data/audit.json",
    )
    parser.add_argument("--workers", type=positive_integer, default=8)
    args = parser.parse_args(argv)
    source = args.source_dir.resolve()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    output = (
        args.output_dir or OUTPUT_ROOT / stamp
    ).resolve()
    try:
        if not source.is_dir():
            raise ValueError("source-dir must be an existing XML directory")
        if output == source or source in output.parents:
            raise ValueError("output-dir must be outside the source corpus")
        rules = load_rules(args.config)
        paths = discover_xml(source)
        if not paths:
            raise ValueError("source-dir contains no XML files")
        output.mkdir(parents=True, exist_ok=False)
    except (OSError, UnicodeError, ValueError) as error:
        parser.error(str(error))

    started = time.perf_counter()
    run: dict[str, Any] = {
        "stage": "01_xml_audit",
        "status": "running",
        "started_at": utc_now(),
        "script_version": SCRIPT_VERSION,
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "configuration": rules.configuration,
        "configuration_sha256": rules.configuration_sha256,
        "python_version": platform.python_version(),
        "xml_parser_version": ET.VERSION,
        "source_directory": str(source),
        "discovery": "recursive .xml extension, case-insensitive; no directory symlinks",
        "workers": args.workers,
        "discovered_files": len(paths),
        "processed_files": 0,
        "outputs": {
            "documents": "xml_quality.csv",
            "sections": "section_quality.csv",
            "summary": "summary.json",
        },
    }
    write_json(output / "run.json", run)
    print(f"Auditing {len(paths):,} XML files with {args.workers} readers.", flush=True)
    rows = []
    section_stats: dict[str, Counter[str]] = defaultdict(Counter)
    columns = FILE_COLUMNS + [f"meta_{field}" for field in rules.metadata]
    try:
        # Bounded batches limit queued files; map preserves the sorted source order.
        with (
            (output / "section_quality.csv").open(
                "w", encoding="utf-8-sig", newline=""
            ) as stream,
            ThreadPoolExecutor(max_workers=args.workers) as executor,
        ):
            writer = csv.DictWriter(
                stream, fieldnames=SECTION_COLUMNS, lineterminator="\n"
            )
            writer.writeheader()
            batch_size = args.workers * 8
            for offset in range(0, len(paths), batch_size):
                batch = paths[offset : offset + batch_size]
                results = executor.map(
                    lambda path: audit_xml(path, source, rules), batch
                )
                for row, sections in results:
                    rows.append(row)
                    for section in sections:
                        writer.writerow(csv_row(section, SECTION_COLUMNS))
                        stats = section_stats[section["section_tag"]]
                        stats["occurrences"] += 1
                        stats["empty_occurrences"] += not section["text_char_count"]
                        for metric in METRIC_COLUMNS:
                            if metric != "unk_per_1000_tokens":
                                stats[metric] += section[metric]
                    for tag in {section["section_tag"] for section in sections}:
                        section_stats[tag]["documents_with_tag"] += 1
                    if len(rows) % 1000 == 0 or len(rows) == len(paths):
                        run["processed_files"] = len(rows)
                        write_json(output / "run.json", run)
                        stream.flush()
                        print(
                            f"  {len(rows):,}/{len(paths):,} files "
                            f"({time.perf_counter() - started:.1f}s)",
                            flush=True,
                        )
        record_duplicates(rows, rules)
        with (output / "xml_quality.csv").open(
            "w", encoding="utf-8-sig", newline=""
        ) as stream:
            writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows(csv_row(row, columns) for row in rows)
        summary = build_summary(rows, section_stats, rules)
        write_json(output / "summary.json", summary)
        run.update(
            status="completed",
            source_manifest_sha256=summary["source_manifest_sha256"],
            source_fingerprint_complete=summary["source_fingerprint_complete"],
        )
    except (KeyboardInterrupt, Exception) as error:
        run.update(
            status="interrupted" if isinstance(error, KeyboardInterrupt) else "failed",
            error_type=type(error).__name__,
            error_message=str(error),
        )
    run.update(
        processed_files=len(rows),
        finished_at=utc_now(),
        elapsed_seconds=round(time.perf_counter() - started, 3),
    )
    write_json(output / "run.json", run)
    if run["status"] != "completed":
        print(f"Audit {run['status']}; partial outputs: {output}", file=sys.stderr)
        print(f"{run['error_type']}: {run['error_message']}", file=sys.stderr)
        return 130 if run["status"] == "interrupted" else 1
    print(f"Completed. Reports: {output}", flush=True)
    print(json.dumps(summary["audit_status_counts"], sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
