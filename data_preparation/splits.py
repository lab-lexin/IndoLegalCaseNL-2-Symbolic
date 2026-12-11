"""Assign whole-case splits and move each packet into its one split folder."""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import platform
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

from spo_legal.storage import atomic_json, atomic_write

from .catalog import DEFAULT_AUDIT, THEFT_CATEGORY, UNKNOWN_CATEGORY, read_catalog
from .export import POOL_ROOT, fingerprint, json_object, project_path, relative, write_json
from .sampling import allocate, available_allocation, bounded_allocation, shuffled, stratified_order

VERSION = "1.3.0"
DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "configs/data/splits.json"
ROLES = ("train", "validation", "test")
LIST_COLUMNS = [
    "packet_id", "case_id", "packet_path", "packet_sha256", "source_sha256",
    "category", "category_group",
]
MEMBERSHIP_COLUMNS = LIST_COLUMNS + ["selected", "split", "reason"]
MODES = {"theft_only", "theft_plus_other", "all", "proportional"}


def read_config(path: Path, args: argparse.Namespace) -> tuple[dict, dict]:
    raw = path.read_bytes()
    config = json_object(raw)
    expected = {"version", "seed", "selection", "ratios", "train_subset_sizes", "exclude_source_csvs"}
    if set(config) != expected or config["version"] != "nl-splits-v1":
        raise ValueError("Use the nl-splits-v1 configuration fields exactly.")
    selection = config["selection"]
    fields = {"mode", "include_unknown", "base_count", "other_count", "total_count", "shortage"}
    if not isinstance(selection, dict) or set(selection) != fields:
        raise ValueError(f"selection needs fields {sorted(fields)}.")
    for key in fields:
        override = getattr(args, key, None)
        if override is not None:
            selection[key] = override
    if args.seed is not None:
        config["seed"] = args.seed
    if args.train_size is not None:
        config["train_subset_sizes"] = args.train_size
    if type(config["seed"]) is not int:
        raise ValueError("seed must be an integer.")
    if selection["mode"] not in MODES or selection["shortage"] not in {"error", "shrink"}:
        raise ValueError("Invalid selection mode or shortage policy.")
    if type(selection["include_unknown"]) is not bool:
        raise ValueError("include_unknown must be true or false.")
    for key in ("base_count", "other_count", "total_count"):
        value = selection[key]
        if value is not None and (type(value) is not int or value < (0 if key == "other_count" else 1)):
            raise ValueError(f"{key} must be a positive integer, or null where permitted.")
    mode = selection["mode"]
    if selection["other_count"] is None:
        raise ValueError("other_count must be an integer.")
    if mode != "theft_plus_other" and selection["other_count"] != 0:
        raise ValueError("other_count applies only to theft_plus_other.")
    if mode == "theft_plus_other" and selection["other_count"] == 0:
        raise ValueError("theft_plus_other needs a positive other_count.")
    if mode not in {"theft_only", "theft_plus_other"} and selection["base_count"] is not None:
        raise ValueError("base_count applies only to theft-based modes.")
    if mode != "proportional" and selection["total_count"] is not None:
        raise ValueError("total_count applies only to proportional selection.")
    if mode == "theft_only" and selection["include_unknown"]:
        raise ValueError("theft_only cannot include unknown categories.")
    ratios = config["ratios"]
    if not isinstance(ratios, dict) or set(ratios) != set(ROLES):
        raise ValueError("ratios must specify train, validation and test.")
    if any(type(value) not in (int, float) or not math.isfinite(value) or not 0 < value < 1
           for value in ratios.values()):
        raise ValueError("Each split ratio must be between zero and one.")
    if not math.isclose(sum(ratios.values()), 1, abs_tol=1e-9, rel_tol=0):
        raise ValueError("Split ratios must sum to one.")
    if not isinstance(config["train_subset_sizes"], list):
        raise ValueError("train_subset_sizes must be a list of counts or percentage strings.")
    if not isinstance(config["exclude_source_csvs"], list) or any(
        not isinstance(item, str) or not item.strip() for item in config["exclude_source_csvs"]
    ):
        raise ValueError("exclude_source_csvs must contain project-relative CSV paths.")
    return config, {"path": relative(path), "sha256": fingerprint(raw), "effective": config}


def read_exclusions(paths: list[str]) -> tuple[set[str], list[dict]]:
    excluded, records = set(), []
    for value in paths:
        path = project_path(value)
        raw = path.read_bytes()
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        if reader.fieldnames != ["source_path"]:
            raise ValueError("Exclusion CSVs need exactly one source_path column.")
        rows = list(reader)
        if any(not isinstance(row.get("source_path"), str) or not row["source_path"].strip() for row in rows):
            raise ValueError("Exclusion CSV contains an empty source path.")
        excluded.update(row["source_path"].replace("\\", "/").casefold() for row in rows)
        records.append({"path": relative(path), "sha256": fingerprint(raw), "rows": len(rows)})
    return excluded, records


def load_pool(path: Path, catalog) -> tuple[list[dict], dict]:
    """Read one canonical packet per judgment, rejecting ambiguous duplicate identities."""
    if path.name != "manifest.json" or not path.parent.is_relative_to(POOL_ROOT.resolve()):
        raise ValueError("Choose an exported manifest under data/nl_packets/<dataset_id>/.")
    raw = path.read_bytes()
    manifest = json_object(raw)
    if manifest.get("version") not in {"nl-packet-pool-v1", "nl-packet-pool-v2"}:
        raise ValueError("Input must be an exported NL packet pool.")
    summary_raw = (path.parent / "summary.json").read_bytes()
    summary = json_object(summary_raw)
    if summary.get("status") != "complete" or summary.get("dataset_id") != manifest.get("dataset_id"):
        raise ValueError("Pool export is incomplete or inconsistent.")
    pinned = manifest.get("reference_audit", {}).get("sha256")
    if pinned is not None and pinned != catalog.provenance["sha256"]:
        raise ValueError("Use the same reference audit snapshot as the export.")
    entries = manifest.get("entries")
    if not isinstance(entries, list) or not entries:
        raise ValueError("Pool contains no exported packets.")
    result, ids, cases, sources = [], set(), set(), set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Invalid pool manifest entry.")
        identifier, case_id = entry.get("packet_id"), entry.get("case_id")
        if not isinstance(identifier, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", identifier):
            raise ValueError("Invalid packet ID in pool.")
        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError(f"Missing whole-case identity: {identifier}")
        packet_path = project_path(entry["packet_path"])
        if not packet_path.is_relative_to(path.parent / "packets"):
            raise ValueError("Pool packet must remain inside its own packets/ directory.")
        packet_raw = packet_path.read_bytes()
        packet = json_object(packet_raw)
        digest = fingerprint(packet_raw)
        pinned_packet = entry.get("preparation", {}).get("packet_sha256")
        if pinned_packet is not None and pinned_packet != digest:
            raise ValueError(f"Exported packet changed: {identifier}")
        source = packet.get("source", {})
        comparisons = (
            (identifier, packet.get("packet_id")), (case_id, packet.get("case_id")),
            (entry.get("source_path"), source.get("path")),
            (entry.get("source_sha256"), source.get("sha256")),
        )
        if any(left != right for left, right in comparisons):
            raise ValueError(f"Packet differs from its pool manifest: {identifier}")
        source_hash = entry["source_sha256"]
        if identifier.casefold() in ids or case_id.strip().casefold() in cases or source_hash in sources:
            raise ValueError("Pool repeats a packet, judgment or identical source; select one canonical record.")
        ids.add(identifier.casefold())
        cases.add(case_id.strip().casefold())
        sources.add(source_hash)
        corpus_source = entry.get("corpus_source_path", f"{identifier}.xml")
        info = catalog.describe(corpus_source, source_hash)
        for key in ("category", "category_group"):
            if key in entry and entry[key] != info[key]:
                raise ValueError(f"Category metadata differs from the pinned audit: {identifier}")
        result.append({
            "packet_id": identifier, "case_id": case_id, "packet_path": relative(packet_path),
            "packet_sha256": digest, "source_sha256": source_hash, **info,
        })
    return sorted(result, key=lambda row: row["packet_id"]), {
        "path": relative(path), "sha256": fingerprint(raw),
        "summary_sha256": fingerprint(summary_raw), "dataset_id": manifest["dataset_id"],
        "packets": len(result),
    }


def pools_by_category(rows: list[dict]) -> dict[str, list[dict]]:
    result = defaultdict(list)
    for row in rows:
        result[row["category"]].append(row)
    return dict(sorted(result.items()))


def pick_dataset(rows: list[dict], reference: dict[str, int], settings: dict, seed: int) -> tuple[list[dict], dict]:
    mode = settings["mode"]
    allowed = [row for row in rows if settings["include_unknown"] or row["category"] != UNKNOWN_CATEGORY]
    pools = pools_by_category(allowed)
    weights = {key: value for key, value in reference.items()
               if settings["include_unknown"] or key != UNKNOWN_CATEGORY}
    available = {key: len(value) for key, value in pools.items()}
    selected, targets = [], {}
    details = {"mode": mode, "available_by_category": available}
    if mode in {"theft_only", "theft_plus_other"}:
        base = pools.get(THEFT_CATEGORY, [])
        count = len(base) if settings["base_count"] is None else settings["base_count"]
        if count > len(base) or count == 0:
            raise ValueError("The chosen theft base is empty or exceeds available cases.")
        selected.extend(shuffled(base, seed, "selection:theft-base")[:count])
        targets[THEFT_CATEGORY] = {"share": None, "selected": count}
        details["base_count"] = count
        if mode == "theft_plus_other":
            extra_weights = {key: value for key, value in weights.items() if key != THEFT_CATEGORY}
            actual, quotas = available_allocation(
                settings["other_count"], extra_weights, available, settings["shortage"] == "shrink",
            )
            if actual == 0:
                raise ValueError("No proportional extra cases can be supplied.")
            details.update(requested_other_count=settings["other_count"], actual_other_count=actual)
            denominator = sum(extra_weights.values())
            for key, quota in quotas.items():
                selected.extend(shuffled(pools.get(key, []), seed, "selection:" + key)[:quota])
                targets[key] = {"share": extra_weights[key] / denominator, "selected": quota}
    elif mode == "all":
        selected = allowed
    else:
        requested = settings["total_count"]
        actual, quotas = available_allocation(
            sum(available.values()) if requested is None else requested,
            weights, available, requested is None or settings["shortage"] == "shrink",
        )
        details.update(requested_total=requested, actual_total=actual,
                       automatic_size="largest_feasible_rounded_allocation" if requested is None else None)
        denominator = sum(weights.values())
        for key, quota in quotas.items():
            selected.extend(shuffled(pools.get(key, []), seed, "selection:" + key)[:quota])
            targets[key] = {"share": weights[key] / denominator, "selected": quota}
    if not selected:
        raise ValueError("Selection contains no cases.")
    details.update(targets=targets, selected_by_category=dict(sorted(Counter(row["category"] for row in selected).items())),
                   selected_cases=len(selected))
    return selected, details


def partition(rows: list[dict], ratios: dict, seed: int) -> dict[str, list[dict]]:
    """Stratify the selected population, with exact rounded overall split sizes."""
    pools = pools_by_category(rows)
    counts = {key: len(value) for key, value in pools.items()}
    targets = allocate(len(rows), {key: Fraction(str(value)) for key, value in ratios.items()})
    if any(targets[key] == 0 for key in ROLES):
        raise ValueError("Selection is too small to produce three nonempty splits at these ratios.")
    test = bounded_allocation(targets["test"], counts, counts)
    remaining = {key: counts[key] - test[key] for key in counts}
    validation = bounded_allocation(targets["validation"], counts, remaining)
    result = {key: [] for key in ROLES}
    for category, values in pools.items():
        ordered = shuffled(values, seed, "split:" + category)
        first, second = test[category], test[category] + validation[category]
        result["test"].extend(ordered[:first])
        result["validation"].extend(ordered[first:second])
        result["train"].extend(ordered[second:])
    return {key: stratified_order(pools_by_category(values), seed, "order:" + key)
            for key, values in result.items()}


def subset_sizes(values: list, train_count: int) -> tuple[list[int], list[dict]]:
    sizes, requests = set(), []
    for value in values:
        if type(value) is int:
            size = value
        elif isinstance(value, str) and re.fullmatch(r"\d+(?:\.\d+)?%", value):
            percentage = Fraction(value[:-1])
            if not 0 < percentage <= 100:
                raise ValueError("Training subset percentages must be above zero and at most 100%.")
            size = int(train_count * percentage / 100)
        elif isinstance(value, str) and value.isdigit():
            size = int(value)
        else:
            raise ValueError("Training subsets need integer counts or strings such as 25%.")
        if not 1 <= size <= train_count:
            raise ValueError(f"Training subset {value} resolves to {size}; available train cases: {train_count}.")
        sizes.add(size)
        requests.append({"requested": value, "cases": size, "file": f"train_{size}.csv"})
    return sorted(sizes), requests


def write_list(path: Path, rows: list[dict], columns: list[str] = LIST_COLUMNS) -> dict:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return {"path": relative(path), "sha256": fingerprint(path.read_bytes()), "cases": len(rows),
            "category_counts": dict(sorted(Counter(row["category"] for row in rows).items()))}


def organize_packets(
    manifest_path: Path, rows: list[dict], roles: dict[str, str], *,
    holdout_subsets: dict[str, str] | None = None, allow_assigned: bool = False,
    screening_excluded: set[str] | None = None,
) -> dict[str, str]:
    """Organize packet paths and pool references without copies or byte changes.

    Validate every source/destination before moving. An ordinary operation failure
    restores the old pool metadata and rolls back moves; original batch evidence is
    never changed. Unselected packets stay in an explicit unassigned folder.
    Refining assigned holdout folders must preserve each packet's existing role.
    """
    base = project_path(manifest_path.parent)
    packet_root = project_path(base / "packets")
    metadata_files = [manifest_path, base / "index.csv", base / "summary.json"]
    originals = {path: path.read_bytes() for path in metadata_files}
    manifest = json_object(originals[manifest_path])
    pool_summary = json_object(originals[base / "summary.json"])
    if pool_summary.get("splits_assigned") and not allow_assigned:
        raise ValueError("This collection already has assigned packet folders; preserve its membership.")
    if set(roles) - {row["packet_id"] for row in rows} or any(role not in ROLES for role in roles.values()):
        raise ValueError("Split membership refers to an unknown packet or role.")
    subsets = holdout_subsets or {}
    rejected = screening_excluded or set()
    if rejected - {row["packet_id"] for row in rows} or rejected.intersection(roles):
        raise ValueError("Screening exclusions must be known packets outside assigned roles.")
    if (set(subsets) - set(roles) or any(
        value not in {"selected", "remainder"} or roles[key] not in {"validation", "test"}
        for key, value in subsets.items()
    )):
        raise ValueError("Holdout folders need known validation/test packets and selected/remainder labels.")
    if pool_summary.get("splits_assigned") and any(
        entry.get("split") != roles.get(entry["packet_id"], "unassigned")
        for entry in manifest["entries"]
    ):
        raise ValueError("Folder organization cannot change existing split membership.")
    moves, paths = [], {}
    for row in rows:
        source = project_path(row["packet_path"])
        role = roles.get(row["packet_id"], "unassigned")
        parent = packet_root / ("excluded" if row["packet_id"] in rejected else role)
        if row["packet_id"] in subsets:
            parent /= subsets[row["packet_id"]]
        target = project_path(parent / f"{row['packet_id']}.json")
        if not source.is_relative_to(packet_root) or not target.is_relative_to(packet_root):
            raise ValueError("Packet relocation escapes its collection.")
        if not source.is_file() or (target != source and target.exists()):
            raise ValueError("Packet source is missing or its split destination already exists.")
        if target != source:
            moves.append((source, target))
        paths[row["packet_id"]] = relative(target)
    if {entry["packet_id"] for entry in manifest["entries"]} != set(paths):
        raise ValueError("Packet membership differs from its pool manifest.")
    reader = csv.DictReader(io.StringIO(originals[base / "index.csv"].decode("utf-8-sig")))
    columns, index = reader.fieldnames, list(reader)
    if not columns or {row["packet_id"] for row in index} != set(paths):
        raise ValueError("Packet index differs from its pool manifest.")
    for entry in manifest["entries"]:
        entry["packet_path"] = paths[entry["packet_id"]]
        entry["split"] = roles.get(entry["packet_id"], "unassigned")
        if entry["packet_id"] in subsets:
            entry["holdout_subset"] = subsets[entry["packet_id"]]
    manifest["split"] = "assigned"
    for row in index:
        row["packet_path"] = paths[row["packet_id"]]
    text = io.StringIO(newline="")
    writer = csv.DictWriter(text, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(index)
    pool_summary.update(
        splits_assigned=True, packet_layout="split_folders",
        split_directory=relative(base / "splits"),
        packet_layout_updated_at_utc=datetime.now(timezone.utc).isoformat(),
        manifest_sha256_before_layout=fingerprint(originals[manifest_path]),
    )
    completed = []
    try:
        for source, target in moves:
            target.parent.mkdir(parents=True, exist_ok=True)
            source.rename(target)
            completed.append((source, target))
        atomic_json(manifest_path, manifest)
        atomic_write(base / "index.csv", text.getvalue().encode("utf-8-sig"))
        atomic_json(base / "summary.json", pool_summary)
    except Exception:
        for path, raw in originals.items():
            atomic_write(path, raw)
        for source, target in reversed(completed):
            target.rename(source)
        raise
    for row in rows:
        row["packet_path"] = paths[row["packet_id"]]
    return paths


def make_splits(args: argparse.Namespace) -> dict:
    config, config_record = read_config(project_path(args.config), args)
    catalog = read_catalog(project_path(args.audit))
    manifest_path = project_path(args.pool_manifest)
    rows, pool_record = load_pool(manifest_path, catalog)
    from .screening import eligible_ids

    screened_ids, screening_record = eligible_ids(manifest_path, rows)
    output = project_path(manifest_path.parent / "splits")
    if not output.is_relative_to(manifest_path.parent) or output.exists():
        raise ValueError("Split output must be a new directory inside its packet collection.")
    excluded, exclusion_records = read_exclusions(config["exclude_source_csvs"])
    eligible = [row for row in rows if row["corpus_source_path"].casefold() not in excluded
                and row["packet_id"] in screened_ids]
    picked, selection_record = pick_dataset(eligible, catalog.counts, config["selection"], config["seed"])
    splits = partition(picked, config["ratios"], config["seed"])
    sizes, size_record = subset_sizes(config["train_subset_sizes"], len(splits["train"]))
    roles = {row["packet_id"]: role for role, values in splits.items() for row in values}
    if len(roles) != len(picked) or sum(map(len, splits.values())) != len(picked):
        raise ValueError("Split allocation lost or repeated cases.")
    membership = []
    for row in rows:
        role = roles.get(row["packet_id"], "")
        reason = "selected" if role else "not_selected"
        if row["corpus_source_path"].casefold() in excluded:
            reason = "development_excluded"
        elif row["packet_id"] not in screened_ids:
            reason = "packet_screening_excluded"
        elif row["category"] == UNKNOWN_CATEGORY and not config["selection"]["include_unknown"]:
            reason = "unknown_excluded"
        elif config["selection"]["mode"] == "theft_only" and row["category"] != THEFT_CATEGORY:
            reason = "outside_scope"
        membership.append({**row, "selected": bool(role), "split": role, "reason": reason})
    summary = {
        "version": VERSION, "status": "building", "packet_layout": "split_folders",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "code_sha256": {
            relative(Path(__file__).with_name(name)): fingerprint(Path(__file__).with_name(name).read_bytes())
            for name in ("splits.py", "sampling.py", "catalog.py")
        },
        "python_version": platform.python_version(), "pool": pool_record,
        "config": config_record, "reference_audit": catalog.provenance,
        "exclusions": exclusion_records, "selection": selection_record,
        "split_ratios": config["ratios"], "stratified_by": "supplied audit category",
        "unit": "whole judgment", "duplicates": "rejected case IDs and identical source bytes",
        "seed": config["seed"], "sampling": "without replacement; sorted inputs; named SHA-256 random streams",
        "subset_order": "seeded category-deficit interleaving; nested prefixes of train.csv",
        "train_subsets": size_record,
        "rare_categories": {key: len(value) for key, value in pools_by_category(picked).items() if len(value) < 3},
        "files": {}, "content_quality_assessed": False,
        "packet_screening": screening_record,
    }
    if fingerprint(manifest_path.read_bytes()) != pool_record["sha256"]:
        raise ValueError("Pool manifest changed during split preparation.")
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "summary.json", summary)
    try:
        paths = organize_packets(
            manifest_path, rows, roles,
            screening_excluded={row["packet_id"] for row in rows} - screened_ids,
        )
        for row in membership:
            row["packet_path"] = paths[row["packet_id"]]
        summary["input_pool"] = pool_record
        summary["pool"] = {
            **pool_record, "sha256": fingerprint(manifest_path.read_bytes()),
            "summary_sha256": fingerprint((manifest_path.parent / "summary.json").read_bytes()),
        }
        summary["files"]["membership"] = write_list(output / "membership.csv", membership, MEMBERSHIP_COLUMNS)
        for role, values in splits.items():
            summary["files"][role] = write_list(output / f"{role}.csv", values)
        for size in sizes:
            summary["files"][f"train_{size}"] = write_list(output / f"train_{size}.csv", splits["train"][:size])
        if sizes:
            last = sizes[-1]
            summary["files"]["train_remaining"] = write_list(
                output / f"remaining_after_{last}.csv", splits["train"][last:],
            )
        summary["status"] = "complete"
    except Exception as error:
        summary.update(status="failed", error=f"{type(error).__name__}: {error}")
        raise
    finally:
        write_json(output / "summary.json", summary)
    return {"output_dir": relative(output), "selected": len(picked),
            "splits": {key: len(value) for key, value in splits.items()}, "status": summary["status"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool-manifest", type=Path, required=True, help="Exported NL pool manifest.json.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--audit", type=Path, default=DEFAULT_AUDIT)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--mode", choices=sorted(MODES))
    parser.add_argument("--base-count", type=int)
    parser.add_argument("--other-count", type=int)
    parser.add_argument("--total-count", type=int)
    parser.add_argument("--include-unknown", action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument("--shortage", choices=("error", "shrink"))
    parser.add_argument("--train-size", action="append", help="Count or percentage; repeat to replace configured sizes.")
    args = parser.parse_args(argv)
    try:
        result = make_splits(args)
    except (OSError, UnicodeError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
