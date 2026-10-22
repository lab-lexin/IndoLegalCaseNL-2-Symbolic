"""Index reasoning/article candidates in selected or all audited XMLs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import time
from collections import Counter
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.parsers.expat import ExpatError

from audit_xml import csv_row, source_fingerprint, write_json
from reasoning_candidates import (
    build_index,
    case_flags,
    compile_patterns,
    read_source,
    validate_index,
)

SCRIPT_VERSION = "1.3.0"
PHASE_ROOT = Path(__file__).resolve().parents[1]
SOURCE_COLUMNS = ["source_path", "source_sha256", "case_id", "case_label"]
CASE_COLUMNS = SOURCE_COLUMNS + [
    "supplied_category",
    "status",
    "source_matches_audit",
    "analysis_block_count",
    "element_span_count",
    "article_mention_count",
    "flags",
    "error_type",
    "error_message",
]
POSITION_COLUMNS = [
    "start_offset",
    "end_offset",
    "start_line",
    "start_column",
    "end_line",
    "end_column",
]
BLOCK_COLUMNS = (
    SOURCE_COLUMNS
    + [
        "analysis_id",
        "charge_branch_candidate",
        "basis_articles",
        "basis_mention_ids",
        "original_xml_tags",
        "element_heading_count",
        "source_element_numbers",
        "introduction_quotes",
        "end_method",
        "end_evidence_quote",
        "flags",
        "review_status",
    ]
    + POSITION_COLUMNS
)
ELEMENT_COLUMNS = (
    SOURCE_COLUMNS
    + [
        "analysis_id",
        "element_id",
        "source_element_number",
        "heading_quote",
        "original_xml_tags",
        "flags",
        "review_status",
    ]
    + POSITION_COLUMNS
)
ARTICLE_COLUMNS = (
    SOURCE_COLUMNS
    + [
        "mention_id",
        "article_number",
        "qualifiers_text",
        "statute",
        "statute_resolution",
        "citation_text",
        "context_quote",
        "analysis_ids",
        "role_candidate",
        "original_xml_tags",
        "review_status",
    ]
    + POSITION_COLUMNS
)


def csv_writer(stack: ExitStack, path: Path, columns: list[str]) -> csv.DictWriter:
    """Stream rows per source rather than retaining the corpus in memory."""
    stream = stack.enter_context(path.open("w", encoding="utf-8-sig", newline=""))
    writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    return writer


def index_source(
    entry: dict[str, str],
    source_root: Path,
    baseline: dict[str, dict[str, str]],
    config: dict[str, Any],
) -> tuple[dict[str, Any], list, list, list]:
    """Keep failures and no-candidate files visible in the per-source inventory."""
    relative = entry["source_path"]
    audited = baseline.get(relative, {})
    case = {
        "source_path": relative,
        "case_label": entry.get("case_label", relative),
        "case_id": audited.get("meta_id"),
        "supplied_category": audited.get("meta_sub_klasifikasi"),
        "source_matches_audit": False,
        "flags": [],
    }
    try:
        raw = (source_root / relative).read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        case["source_sha256"] = digest
        if digest != audited.get("source_sha256"):
            raise ValueError("source bytes do not match the baseline audit")
        case["source_matches_audit"] = True
        source = read_source(raw)
        blocks, elements, articles = build_index(source, config)
        validate_index(source, blocks, elements, articles)
        common = {key: case.get(key) for key in SOURCE_COLUMNS}
        case.update(
            status="indexed",
            analysis_block_count=len(blocks),
            element_span_count=len(elements),
            article_mention_count=len(articles),
            flags=case_flags(source, blocks),
        )
        return (
            case,
            [{**common, **row} for row in blocks],
            [{**common, **row} for row in elements],
            [{**common, **row} for row in articles],
        )
    except (OSError, UnicodeError, ValueError, ExpatError) as error:
        case.update(
            status="failed",
            error_type=type(error).__name__,
            error_message=str(error),
        )
        return case, [], [], []


def corpus_review_text(summary: dict[str, Any]) -> str:
    """Keep the full-corpus overview small; individual sources live in cases.csv."""
    return (
        "# Corpus reasoning-index discovery\n\n"
        "Rule-generated candidates; semantic accuracy and recall are not measured. "
        "No training/evaluation split has been assigned.\n\n"
        f"- Selected files: {summary['selected_file_count']:,}\n"
        f"- Indexed files: {summary['indexed_file_count']:,}\n"
        f"- Failed files: {summary['failed_file_count']:,}\n"
        f"- Files with candidate analyses: {summary['files_with_analysis_candidates']:,}\n"
        f"- Indexed files without candidates: {summary['files_without_analysis_candidates']:,}\n"
        f"- Candidate analysis blocks: {summary['candidate_analysis_block_count']:,}\n"
        f"- Candidate element spans: {summary['candidate_element_span_count']:,}\n"
        f"- Article occurrences: {summary['article_mention_count']:,}\n\n"
        "Use `cases.csv` for all sources, including no-candidate and failed files. "
        "Join `reasoning_spans.csv`, `element_spans.csv`, and `article_mentions.csv` "
        "by source_path and their local IDs. Counts and category coverage are in "
        "`summary.json`; configuration and source/code fingerprints are in `run.json`.\n\n"
        "Review fresh detected passages and no-candidate documents before selecting "
        "translation inputs. A no-candidate result is not evidence that the court "
        "did not examine an article. Content inspected for rule development must "
        "remain outside a later held-out evaluation.\n"
    )


def review_text(
    cases: list[dict[str, Any]],
    blocks: list[dict[str, Any]],
    elements: list[dict[str, Any]],
) -> str:
    lines = [
        "# Reasoning-index development review",
        "",
        "These are rule-generated candidates, not reviewed labels or a benchmark. "
        "All candidates still need semantic and boundary review. Source-coordinate "
        "checks only establish traceability.",
        "",
        "| Case | Candidate legal basis | Source lines | Element numbers | Flags |",
        "| --- | --- | --- | --- | --- |",
    ]
    for block in blocks:
        basis = "; ".join(
            f"{item['statute'] or '?'}: {item['article_number']} {item['qualifiers_text']}".strip()
            for item in block["basis_articles"]
        )
        numbers = ", ".join(
            "unnumbered" if number is None else str(number)
            for number in block["source_element_numbers"]
        )
        flags = ", ".join(block["flags"]) or "none detected"
        lines.append(
            f"| {block['case_label']} / {block['analysis_id']} | {basis} | {block['start_line']}–{block['end_line']} | {numbers} | {flags} |"
        )
    lines.extend(["", "## Inspect the element boundaries", ""])
    for case in cases:
        lines.extend(
            [
                f"### {case['case_label']}",
                "",
                f"Source: `{case['source_path']}`. Status: `{case['status']}`.",
                "",
            ]
        )
        for element in elements:
            if element["source_path"] != case["source_path"]:
                continue
            lines.append(
                f"- `{element['element_id']}`: lines {element['start_line']}:{element['start_column']}–{element['end_line']}:{element['end_column']}; {element['heading_quote']}"
            )
            if element["flags"]:
                lines.append(f"  Flags: {', '.join(element['flags'])}.")
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument(
        "--audit-dir",
        type=Path,
        default=PHASE_ROOT / "outputs/01_xml_audit/20261020-baseline-v1",
    )
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--manifest", type=Path)
    selection.add_argument(
        "--all-audited", action="store_true", help="index every source in audit-dir"
    )
    parser.add_argument(
        "--config", type=Path, default=PHASE_ROOT / "config/reasoning.json"
    )
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    source_root = args.source_dir.resolve()
    output_path = (
        args.output_dir
        or PHASE_ROOT
        / "outputs/02_reasoning_index"
        / ("corpus" if args.all_audited else "development")
    )
    output = output_path.resolve()
    try:
        config_bytes = args.config.read_bytes()
        config = json.loads(config_bytes.decode("utf-8-sig"))
        compile_patterns(config)
        audit_run = json.loads(
            (args.audit_dir / "run.json").read_text(encoding="utf-8")
        )
        if audit_run.get("status") != "completed":
            raise ValueError("audit-dir must identify a completed audit")
        audit_csv = args.audit_dir / "xml_quality.csv"
        with audit_csv.open(encoding="utf-8-sig", newline="") as stream:
            baseline = {row["source_path"]: row for row in csv.DictReader(stream)}
        manifest_bytes = None
        if args.all_audited:
            entries = [{"source_path": path} for path in sorted(baseline)]
            manifest = {
                "selection_version": "all-audited-v1",
                "mode": "all_audited",
                "split": "unassigned",
                "file_count": len(entries),
            }
        else:
            manifest_path = (
                args.manifest or PHASE_ROOT / "config/reasoning_development.json"
            )
            manifest_bytes = manifest_path.read_bytes()
            manifest = json.loads(manifest_bytes.decode("utf-8-sig"))
            entries = manifest["entries"]
            if manifest.get("split") != "development":
                raise ValueError("a selected-source manifest must be development-only")
        if not entries:
            raise ValueError("selection must contain sources")
        relative_paths = [item["source_path"] for item in entries]
        if len(set(relative_paths)) != len(relative_paths):
            raise ValueError("selected source paths must be unique")
        for relative in relative_paths:
            path = (source_root / relative).resolve()
            if Path(relative).is_absolute() or source_root not in path.parents:
                raise ValueError("selected sources must stay inside source-dir")
        if (
            not source_root.is_dir()
            or output == source_root
            or source_root in output.parents
        ):
            raise ValueError("source must exist and output must be outside it")
        if output_path.is_symlink():
            raise ValueError("output must not be a directory symlink")
        if output.exists():
            generated_files = (
                "run.json", "summary.json", "review.md", "cases.csv",
                "reasoning_spans.csv", "element_spans.csv", "article_mentions.csv",
            )
            if any((output / name).is_symlink() for name in generated_files):
                raise ValueError("generated output files must not be symlinks")
            previous = json.loads((output / "run.json").read_text(encoding="utf-8"))
            if previous.get("stage") != "02_reasoning_index":
                raise ValueError("existing output must belong to this reasoning stage")
        # Reuse the current output folder; only this stage's generated files are written.
        output.mkdir(parents=True, exist_ok=True)
    except (OSError, UnicodeError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    started = time.perf_counter()
    script_files = [
        Path(__file__),
        Path(__file__).with_name("reasoning_candidates.py"),
        Path(__file__).with_name("audit_xml.py"),
    ]
    run = {
        "stage": "02_reasoning_index",
        "status": "running",
        "split": manifest["split"],
        "script_version": SCRIPT_VERSION,
        "python_version": platform.python_version(),
        "started_at": datetime.now(timezone.utc).isoformat(),
        "configuration": config,
        "configuration_sha256": hashlib.sha256(config_bytes).hexdigest(),
        "selection": manifest,
        "selection_sha256": hashlib.sha256(manifest_bytes).hexdigest()
        if manifest_bytes is not None
        else None,
        "code_sha256": {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in script_files
        },
        "audit_csv_sha256": hashlib.sha256(audit_csv.read_bytes()).hexdigest(),
        "audit_source_manifest_sha256": audit_run["source_manifest_sha256"],
        "source_directory": str(source_root),
        "source_anchor_validation": "pending",
        "semantic_validation": "not_performed",
    }
    write_json(output / "run.json", run)
    cases, review_blocks, review_elements = [], [], []
    totals: Counter[str] = Counter()
    analysis_flags: Counter[str] = Counter()
    element_flags: Counter[str] = Counter()
    article_roles: Counter[str] = Counter()
    basis_counts: Counter[str] = Counter()
    category_coverage: dict[str, Counter[str]] = {}
    try:
        with ExitStack() as stack:
            case_writer = csv_writer(stack, output / "cases.csv", CASE_COLUMNS)
            block_writer = csv_writer(
                stack, output / "reasoning_spans.csv", BLOCK_COLUMNS
            )
            element_writer = csv_writer(
                stack, output / "element_spans.csv", ELEMENT_COLUMNS
            )
            article_writer = csv_writer(
                stack, output / "article_mentions.csv", ARTICLE_COLUMNS
            )
            for number, entry in enumerate(entries, 1):
                case, blocks, elements, articles = index_source(
                    entry, source_root, baseline, config
                )
                cases.append(case)
                case_writer.writerow(csv_row(case, CASE_COLUMNS))
                for writer, rows, columns in (
                    (block_writer, blocks, BLOCK_COLUMNS),
                    (element_writer, elements, ELEMENT_COLUMNS),
                    (article_writer, articles, ARTICLE_COLUMNS),
                ):
                    writer.writerows(csv_row(row, columns) for row in rows)
                totals[case["status"]] += 1
                totals["with_candidates"] += bool(blocks)
                totals["without_candidates"] += (
                    case["status"] == "indexed" and not blocks
                )
                totals["blocks"] += len(blocks)
                totals["elements"] += len(elements)
                totals["articles"] += len(articles)
                totals["hash_matches"] += case["source_matches_audit"]
                analysis_flags.update(flag for row in blocks for flag in row["flags"])
                element_flags.update(flag for row in elements for flag in row["flags"])
                article_roles.update(row["role_candidate"] for row in articles)
                for block in blocks:
                    basis_counts.update(
                        {
                            f"{item['statute'] or '?'}:{item['article_number']}"
                            for item in block["basis_articles"]
                        }
                    )
                category = case.get("supplied_category") or "<unavailable>"
                coverage = category_coverage.setdefault(category, Counter())
                coverage["files"] += 1
                coverage["with_candidates"] += bool(blocks)
                coverage["without_candidates"] += (
                    case["status"] == "indexed" and not blocks
                )
                coverage["failed"] += case["status"] == "failed"
                if not args.all_audited:
                    review_blocks.extend(blocks)
                    review_elements.extend(elements)
                    print(
                        f"{case['case_label']}: {case['status']}, {len(blocks)} blocks",
                        flush=True,
                    )
                elif number % 1000 == 0 or number == len(entries):
                    print(
                        f"{number:,}/{len(entries):,}: {totals['with_candidates']:,} with candidates, "
                        f"{totals['without_candidates']:,} without, {totals['failed']:,} failed",
                        flush=True,
                    )
        summary = {
            "protocol_version": config["protocol_version"],
            "split": manifest["split"],
            "selected_file_count": len(entries),
            "indexed_file_count": totals["indexed"],
            "failed_file_count": totals["failed"],
            "files_with_analysis_candidates": totals["with_candidates"],
            "files_without_analysis_candidates": totals["without_candidates"],
            "source_hash_match_count": totals["hash_matches"],
            "candidate_analysis_block_count": totals["blocks"],
            "candidate_element_span_count": totals["elements"],
            "article_mention_count": totals["articles"],
            "analysis_flag_counts": dict(analysis_flags),
            "element_flag_counts": dict(element_flags),
            "article_role_candidate_counts": dict(article_roles),
            "basis_article_block_counts": dict(sorted(basis_counts.items())),
            "supplied_category_coverage": {
                category: dict(counts)
                for category, counts in sorted(category_coverage.items())
            },
            "source_subset_manifest_sha256": source_fingerprint(cases),
            "semantic_validation": "not_performed",
            "case_index_path": "cases.csv",
        }
        if not args.all_audited:
            summary["cases"] = cases
        write_json(output / "summary.json", summary)
        (output / "review.md").write_text(
            corpus_review_text(summary)
            if args.all_audited
            else review_text(cases, review_blocks, review_elements),
            encoding="utf-8",
        )
        run.update(
            status="completed_with_errors" if totals["failed"] else "completed",
            source_anchor_validation="passed_for_indexed_files"
            if totals["indexed"]
            else "not_performed",
            source_subset_manifest_sha256=summary["source_subset_manifest_sha256"],
        )
    except KeyboardInterrupt:
        run.update(status="interrupted", processed_file_count=len(cases))
    except Exception as error:
        run.update(
            status="failed", error_type=type(error).__name__, error_message=str(error)
        )
    run.update(
        finished_at=datetime.now(timezone.utc).isoformat(),
        elapsed_seconds=round(time.perf_counter() - started, 3),
    )
    write_json(output / "run.json", run)
    print(f"{run['status']}: {output}", flush=True)
    return 0 if run["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
