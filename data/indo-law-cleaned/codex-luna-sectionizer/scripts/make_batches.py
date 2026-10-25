"""Plan nonoverlapping sectionizer CSVs from the XML audit, without running workers."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import platform
import random
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath


VERSION = "1.0.0"
EXPERIMENT_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = EXPERIMENT_ROOT.parents[2]
DEFAULT_AUDIT = (
    EXPERIMENT_ROOT.parent / "outputs/01_xml_audit/20261020-baseline-v1/xml_quality.csv"
)
UNKNOWN_LABELS = {
    "", "tidak-diketahui", "tidak-dapat-diklasifikasi",
    "tidak-dapat-diklasifikasikan", "unknown", "_unk_",
}


@dataclass(frozen=True)
class Case:
    source_path: str
    category: str


def fingerprint(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def display_path(path: Path) -> str:
    path = path.resolve()
    return path.relative_to(PROJECT_ROOT).as_posix() if path.is_relative_to(PROJECT_ROOT) else str(path)


def source_key(value: str) -> str:
    """Check corpus-relative XML names without reading or filtering document text."""
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError("Every source_path must be a nonempty relative XML path.")
    path = PurePosixPath(value.replace("\\", "/"))
    if (
        path.is_absolute() or PureWindowsPath(value).drive or ".." in path.parts
        or path.suffix.casefold() != ".xml"
    ):
        raise ValueError(f"Invalid corpus-relative XML path: {value}")
    return path.as_posix()


def read_audit(path: Path, category_column: str) -> tuple[list[Case], dict, set[str]]:
    raw = path.read_bytes()
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    required = {"source_path", "audit_status", category_column}
    if not required.issubset(reader.fieldnames or []):
        raise ValueError(f"Audit CSV needs columns {sorted(required)}.")
    cases, seen, statuses = [], set(), Counter()
    for number, row in enumerate(reader, 1):
        name = source_key(row["source_path"])
        if name in seen:
            raise ValueError(f"Duplicate source_path in audit row {number}: {name}")
        seen.add(name)
        statuses[row["audit_status"]] += 1
        if row["audit_status"] == "parsed":
            cases.append(Case(name, (row.get(category_column) or "").strip().casefold()))
    return sorted(cases, key=lambda item: item.source_path), {
        "path": display_path(path), "sha256": fingerprint(raw),
        "row_count": len(seen), "status_counts": dict(sorted(statuses.items())),
    }, seen


def read_exclusions(paths: list[Path], audit_names: set[str]) -> tuple[set[str], list[dict]]:
    excluded, inputs = set(), []
    for path in paths:
        if not path.is_absolute():
            path = EXPERIMENT_ROOT / path
        raw = path.read_bytes()
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        if reader.fieldnames != ["source_path"]:
            raise ValueError(f"Exclusion list must have only a source_path column: {path}")
        names = [source_key(row["source_path"]) for row in reader]
        if len(names) != len(set(names)):
            raise ValueError(f"Duplicate paths in exclusion list: {path}")
        missing = set(names) - audit_names
        if missing:
            raise ValueError(f"Excluded paths absent from audit: {sorted(missing)[:5]}")
        excluded.update(names)
        inputs.append({"path": display_path(path), "sha256": fingerprint(raw), "rows": len(names)})
    return excluded, inputs


def chunks(cases: list[Case], size: int) -> list[list[Case]]:
    return [cases[start:start + size] for start in range(0, len(cases), size)]


def proportional_batches(cases: list[Case], size: int, rng: random.Random) -> list[list[Case]]:
    """Allocate each batch proportionally from remaining strata, without replacement."""
    pools = defaultdict(list)
    for case in cases:
        pools[case.category].append(case)
    for category in sorted(pools):
        rng.shuffle(pools[category])
    batches = []
    remaining = len(cases)
    while remaining:
        count = min(size, remaining)
        counts = {category: len(pool) for category, pool in pools.items() if pool}
        allocation = {
            category: count * available // remaining
            for category, available in counts.items()
        }
        # Largest remainders fill rounding gaps; alphabetical labels break ties.
        priority = sorted(
            counts, key=lambda category: (-(count * counts[category] % remaining), category),
        )
        for category in priority[:count - sum(allocation.values())]:
            allocation[category] += 1
        batch = [
            pools[category].pop()
            for category in sorted(allocation) for _ in range(allocation[category])
        ]
        rng.shuffle(batch)
        batches.append(batch)
        remaining -= len(batch)
    return batches


def write_csv(path: Path, cases: list[Case]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["source_path"])
        writer.writerows([case.source_path] for case in cases)


def generate(args: argparse.Namespace) -> dict:
    if args.batch_size < 1 or (args.theft_first_size is not None and args.theft_first_size < 1):
        raise ValueError("Batch sizes must be positive.")
    first_size = args.theft_first_size or args.batch_size
    cases, audit, audit_names = read_audit(args.audit, args.category_column)
    excluded, exclusion_inputs = read_exclusions(args.exclude_csv, audit_names)
    eligible = [case for case in cases if case.source_path not in excluded]
    unknown = UNKNOWN_LABELS | {value.strip().casefold() for value in args.unclassified_label}
    theft_label = args.theft_label.strip().casefold()
    if not theft_label or theft_label in unknown:
        raise ValueError("The theft label must be a nonempty known category.")
    theft = [case for case in eligible if case.category == theft_label]
    other = [case for case in eligible if case.category != theft_label and case.category not in unknown]
    unclassified = [case for case in eligible if case.category in unknown]

    rng = random.Random(args.seed)
    rng.shuffle(theft)
    theft_batches = [batch for batch in (theft[:first_size], theft[first_size:]) if batch]
    other_batches = proportional_batches(other, args.batch_size, rng)
    rng.shuffle(unclassified)
    stages = [
        ("01_theft", "theft", theft_batches),
        ("02_other_known", "other", other_batches),
        ("03_unclassified", "unclassified", chunks(unclassified, args.batch_size)),
    ]
    planned = [case.source_path for _, _, batches in stages for batch in batches for case in batch]
    if len(planned) != len(set(planned)) or set(planned) != {case.source_path for case in eligible}:
        raise ValueError("Planned CSVs must cover every eligible source exactly once.")

    output = args.output_dir.resolve()
    root = (EXPERIMENT_ROOT / "batches").resolve()
    if (
        not root.is_relative_to(EXPERIMENT_ROOT.resolve())
        or output == root or not output.is_relative_to(root)
    ):
        raise ValueError("Output must be a child directory under this experiment's batches/.")
    if output.exists():
        raise ValueError("Batch plan already exists; keep frozen plans unchanged or choose a new directory.")
    manifest = {
        "generator_version": VERSION, "generator_sha256": fingerprint(Path(__file__).read_bytes()),
        "python_version": platform.python_version(), "audit": audit,
        "seed": args.seed, "category_column": args.category_column,
        "category_interpretation": "Supplied audit metadata, not reviewed offence labels.",
        "batch_size": args.batch_size, "theft_first_size": first_size,
        "rules": {
            "theft": f"Shuffle {theft_label}, take the first group, then all remaining theft in a second group.",
            "other_known": "Shuffle within categories; allocate each batch from remaining counts using largest remainders, alphabetical ties; shuffle batch rows.",
            "unclassified": "Shuffle deferred categories, then chunk after all known categories.",
            "unclassified_labels": sorted(unknown),
            "eligibility": "audit_status == parsed; no section, article, text-quality or model-success filter.",
        },
        "exclusions": {
            "lists": exclusion_inputs, "listed_unique_sources": len(excluded),
            "parsed_sources_excluded": len(cases) - len(eligible),
            "unparsed_sources": audit["row_count"] - len(cases),
        },
        "planned_source_count": len(eligible), "stages": [],
    }
    output.mkdir(parents=True)
    for directory, prefix, batches in stages:
        entry = {"stage": directory, "source_count": sum(map(len, batches)), "batches": []}
        if batches:
            (output / directory).mkdir()
        for number, batch in enumerate(batches, 1):
            relative = f"{directory}/{prefix}_{number:03d}.csv"
            write_csv(output / relative, batch)
            entry["batches"].append({
                "csv": relative, "source_count": len(batch),
                "category_counts": dict(sorted(Counter(case.category for case in batch).items())),
            })
        manifest["stages"].append(entry)
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n",
    )
    return {
        "output_dir": display_path(output), "planned_sources": len(eligible),
        "stages": [{"stage": item["stage"], "sources": item["source_count"],
                    "batches": len(item["batches"])} for item in manifest["stages"]],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, default=DEFAULT_AUDIT)
    parser.add_argument("--output-dir", type=Path, default=EXPERIMENT_ROOT / "batches/corpus")
    parser.add_argument("--seed", type=int, default=20261025)
    parser.add_argument("--batch-size", type=int, default=1000)
    parser.add_argument("--theft-first-size", type=int)
    parser.add_argument("--category-column", default="meta_sub_klasifikasi")
    parser.add_argument("--theft-label", default="pencurian")
    parser.add_argument("--unclassified-label", action="append", default=[])
    parser.add_argument("--exclude-csv", type=Path, action="append", default=[])
    args = parser.parse_args()
    try:
        result = generate(args)
    except (OSError, UnicodeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
