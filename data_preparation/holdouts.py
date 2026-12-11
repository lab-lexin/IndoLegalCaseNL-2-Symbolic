"""Select fixed active holdouts and move their packets without changing split roles."""

from __future__ import annotations

import argparse
import csv
import io
import json
from datetime import datetime, timezone
from pathlib import Path

from spo_legal.storage import atomic_json, atomic_write

from .catalog import read_catalog
from .export import fingerprint, json_object, project_path, relative
from .sampling import shuffled
from .splits import LIST_COLUMNS, MEMBERSHIP_COLUMNS, load_pool, organize_packets, write_list

VERSION = "1.2.0"


def select_holdouts(config_path: Path) -> dict:
    """Keep original roles; make selected/remainder folders and selected-case CSVs.

    Full validation/test lists still contain all held-out cases. A matching repeated
    recipe checks recorded file integrity and returns without selecting again.
    """
    config_path = project_path(config_path)
    raw = config_path.read_bytes()
    config = json_object(raw)
    if set(config) != {"format_version", "pool_manifest", "seed", "counts"}:
        raise ValueError("Invalid holdout configuration fields.")
    if type(config["format_version"]) is not int or config["format_version"] != 1:
        raise ValueError("Unsupported holdout configuration version.")
    if type(config["seed"]) is not int or not isinstance(config["pool_manifest"], str):
        raise ValueError("Holdout seed must be an integer and pool_manifest a path.")
    counts = config["counts"]
    if (not isinstance(counts, dict) or set(counts) != {"validation", "test"}
            or any(type(value) is not int or value < 1 for value in counts.values())):
        raise ValueError("counts needs positive validation and test sizes.")
    manifest_path = project_path(config["pool_manifest"])
    base = manifest_path.parent
    output = project_path(base / "splits")
    summary_path = output / "summary.json"
    summary = json_object(summary_path.read_bytes())
    if summary.get("status") != "complete":
        raise ValueError("Allocate the full dataset successfully before selecting holdouts.")
    # Check all recorded lists before either reusing or changing this dataset.
    records = {}
    for name, entry in summary["files"].items():
        path = project_path(entry["path"])
        if path.parent != output or fingerprint(path.read_bytes()) != entry["sha256"]:
            raise ValueError("A recorded split list changed or escaped its collection.")
        records[name] = list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8-sig"))))
    rows, pool_record = load_pool(manifest_path, read_catalog())
    previous = summary.get("holdout_selection")
    if previous is not None:
        if previous["configuration"]["sha256"] != fingerprint(raw):
            raise ValueError("Holdout selection is already fixed with a different recipe.")
        return {"status": "already_complete", "output_dir": relative(output), **previous["counts"]}
    by_id = {row["packet_id"]: row for row in rows}
    roles = {}
    for role in ("train", "validation", "test"):
        for row in records[role]:
            identifier = row["packet_id"]
            if identifier in roles or identifier not in by_id:
                raise ValueError("Existing split roles overlap or contain an unknown packet.")
            if row["packet_sha256"] != by_id[identifier]["packet_sha256"]:
                raise ValueError("An existing split refers to changed packet content.")
            roles[identifier] = role
    membership = records["membership"]
    if (len(membership) != len(by_id)
            or {row["packet_id"] for row in membership} != set(by_id)):
        raise ValueError("Membership must account for the complete packet collection.")
    assigned = {row["packet_id"]: row["split"] for row in membership
                if row["split"] in {"train", "validation", "test"}}
    if roles != assigned:
        raise ValueError("Split lists must match allocated membership; excluded packets stay unassigned.")
    subsets, selected, remainders = {}, {}, {}
    for role, count in counts.items():
        ordered = shuffled(records[role], config["seed"], "holdouts:" + role)
        if count > len(ordered):
            raise ValueError(f"Requested {count} {role} cases; available: {len(ordered)}.")
        selected[role], remainders[role] = ordered[:count], ordered[count:]
        for row in ordered:
            subsets[row["packet_id"]] = "remainder"
        for row in selected[role]:
            subsets[row["packet_id"]] = "selected"
    new_lists = {}
    for role, values in selected.items():
        new_lists[f"{role}_{len(values)}"] = values
        new_lists[f"{role}_remainder"] = remainders[role]
    if any((output / f"{name}.csv").exists() for name in new_lists):
        raise ValueError("A holdout output list already exists without completed selection metadata.")
    protected = [manifest_path, base / "index.csv", base / "summary.json", summary_path]
    protected.extend(output / f"{name}.csv" for name in records)
    originals = {path: path.read_bytes() for path in protected}
    source_paths = {row["packet_id"]: project_path(row["packet_path"]) for row in rows}
    paths = None
    try:
        paths = organize_packets(
            manifest_path, rows, roles, holdout_subsets=subsets, allow_assigned=True,
            screening_excluded={row["packet_id"] for row in membership
                                if row["reason"] == "packet_screening_excluded"},
        )
        for name, values in {**records, **new_lists}.items():
            for row in values:
                row["packet_path"] = paths[row["packet_id"]]
            columns = MEMBERSHIP_COLUMNS if name == "membership" else LIST_COLUMNS
            summary["files"][name] = write_list(output / f"{name}.csv", values, columns)
        summary["pool"] = {
            **pool_record, "sha256": fingerprint(manifest_path.read_bytes()),
            "summary_sha256": fingerprint((base / "summary.json").read_bytes()),
        }
        result_counts = {
            role: {"total": len(records[role]), "selected": len(selected[role]),
                   "remainder": len(remainders[role])} for role in counts
        }
        summary["holdout_selection"] = {
            "version": VERSION, "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "configuration": {"path": relative(config_path), "sha256": fingerprint(raw), "effective": config},
            "code_sha256": fingerprint(Path(__file__).read_bytes()),
            "seed": config["seed"], "sampling": "seeded shuffle within each frozen role",
            "counts": result_counts, "remainder_destination": "original held-out role",
            "input_pool": pool_record,
            "input_lists": {relative(path): fingerprint(content) for path, content in originals.items()
                            if path.suffix == ".csv"},
        }
        atomic_json(summary_path, summary)
    except Exception:
        # Only paths prevalidated by organize_packets can be moved back.
        if paths is not None:
            for identifier, old_path in source_paths.items():
                current = project_path(paths[identifier])
                if current != old_path:
                    current.rename(old_path)
        for path, content in originals.items():
            atomic_write(path, content)
        for name in new_lists:
            (output / f"{name}.csv").unlink(missing_ok=True)
        raise
    return {"status": "complete", "output_dir": relative(output), **result_counts}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = select_holdouts(args.config)
    except (OSError, UnicodeError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
