"""Select a reproducible random source study, independently of finder predictions."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import random
from datetime import datetime, timezone
from pathlib import Path
from xml.parsers.expat import ExpatError

from audit_xml import positive_integer, write_json
from reasoning_candidates import read_source

PHASE_ROOT = Path(__file__).resolve().parents[1]
REVIEW_COLUMNS = [
    "source_path",
    "source_sha256",
    "supplied_category",
    "original_xml_tags",
    "missing_expected_sections",
    "case_label",
    "reasoning_location",
    "examined_articles",
    "discussion_structure",
    "section_annotation_finding",
    "source_evidence",
    "review_status",
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument(
        "--audit-dir", type=Path,
        default=PHASE_ROOT / "outputs/01_xml_audit/20261020-baseline-v1",
    )
    parser.add_argument(
        "--exclude-manifest", type=Path,
        default=PHASE_ROOT / "config/reasoning_development.json",
    )
    parser.add_argument("--sample-size", type=positive_integer, default=30)
    parser.add_argument("--seed", default="indo-law-source-study-20261021")
    parser.add_argument(
        "--output-dir", type=Path,
        default=PHASE_ROOT / "outputs/02_reasoning_index/source_study",
    )
    args = parser.parse_args()
    source_root = args.source_dir.resolve()
    output = args.output_dir.resolve()
    try:
        audit_run = json.loads((args.audit_dir / "run.json").read_text(encoding="utf-8"))
        if audit_run["status"] != "completed":
            raise ValueError("audit-dir must contain a completed audit")
        audit_csv = args.audit_dir / "xml_quality.csv"
        with audit_csv.open(encoding="utf-8-sig", newline="") as stream:
            audit = {row["source_path"]: row for row in csv.DictReader(stream)}
        exclusion_bytes = args.exclude_manifest.read_bytes()
        exclusion_manifest = json.loads(exclusion_bytes.decode("utf-8-sig"))
        excluded = {entry["source_path"] for entry in exclusion_manifest["entries"]}
        eligible = sorted(set(audit) - excluded)
        if args.sample_size > len(eligible):
            raise ValueError("sample-size exceeds the available source population")
        # Sorting makes filesystem enumeration irrelevant; no finder output is read.
        selected = random.Random(args.seed).sample(eligible, args.sample_size)
        if not source_root.is_dir() or output == source_root or source_root in output.parents:
            raise ValueError("source must exist and study output must be outside it")
        if output.exists():
            raise ValueError("study already exists; reuse its selection.json rather than resampling it")
        rows = []
        for relative in selected:
            path = (source_root / relative).resolve()
            if Path(relative).is_absolute() or source_root not in path.parents:
                raise ValueError("audited sources must stay inside source-dir")
            raw = path.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            if digest != audit[relative]["source_sha256"]:
                raise ValueError(f"source changed since the audit: {relative}")
            row = {
                "source_path": relative,
                "source_sha256": digest,
                "supplied_category": audit[relative]["meta_sub_klasifikasi"],
                "original_xml_tags": "[]",
                "missing_expected_sections": audit[relative]["missing_expected_sections"],
                "review_status": "pending_source_review",
            }
            try:
                source = read_source(raw)
                row["original_xml_tags"] = json.dumps(list(dict.fromkeys(tag for _, _, tag in source.sections)))
            except (ValueError, UnicodeError, ExpatError) as error:
                # Keep selected failures in the sample; never substitute an easier file.
                row["review_status"] = "source_read_needs_review"
                row["source_evidence"] = f"{type(error).__name__}: {error}"
            rows.append(row)
        frozen_paths = [
            PHASE_ROOT / "scripts/reasoning_candidates.py",
            PHASE_ROOT / "scripts/index_reasoning.py",
            PHASE_ROOT / "config/reasoning.json",
        ]
        selection = {
            "selection_version": "random-source-study-v1",
            "split": "development",
            "description": "Random raw-XML source study; original annotations preserved; no filtering by offence, tag condition, or finder result.",
            "selected_at": datetime.now(timezone.utc).isoformat(),
            "sample_size": args.sample_size,
            "eligible_file_count": len(eligible),
            "audited_file_count": len(audit),
            "excluded_file_count": len(excluded),
            "seed": args.seed,
            "selection_method": "random.Random(seed).sample(sorted(audited_paths - excluded_paths), sample_size)",
            "python_version": platform.python_version(),
            "eligible_paths_sha256": hashlib.sha256(json.dumps(eligible, ensure_ascii=False).encode("utf-8")).hexdigest(),
            "audit_csv_sha256": hashlib.sha256(audit_csv.read_bytes()).hexdigest(),
            "audit_source_manifest_sha256": audit_run["source_manifest_sha256"],
            "excluded_manifest_sha256": hashlib.sha256(exclusion_bytes).hexdigest(),
            "exclusion_manifest": exclusion_manifest,
            "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "frozen_finder_files": {str(path.relative_to(PHASE_ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in frozen_paths},
            "review_method": "source-first, Codex-assisted; researcher confirmation pending",
            "reference_scope": "Locate actual reasoning, explicitly examined legal bases, source-native element divisions, conclusions and relevant continuations. Record absent detailed reasoning and ambiguous source identity without replacing files.",
            "comparison_criteria": ["correct article association", "complete relevant reasoning without wrongly assigned text", "source-faithful discussion divisions"],
            "review_status": "pending_source_review",
            "entries": [{"source_path": row["source_path"], "source_sha256": row["source_sha256"]} for row in rows],
        }
        output.mkdir(parents=True)
        write_json(output / "selection.json", selection)
        with (output / "source_review.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=REVIEW_COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    except (OSError, UnicodeError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    print(f"Selected {len(rows)} files from {len(eligible):,} eligible audited sources: {output}")
    print("No finder predictions were used for selection. Every selected file remains in the study.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
