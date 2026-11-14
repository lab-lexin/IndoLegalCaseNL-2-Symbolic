"""Archive allocation metadata and restore unchanged packets to their export layout."""

from __future__ import annotations

import argparse
import csv
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from spo_legal.storage import atomic_json, atomic_write

from .catalog import read_catalog
from .export import PROJECT_ROOT, fingerprint, json_object, project_path, relative
from .splits import load_pool


def reset(manifest_path: Path, archive_path: Path) -> dict:
    """Validate destinations first; preserve old lists and metadata before moving files."""
    manifest_path, archive_path = project_path(manifest_path), project_path(archive_path)
    base = manifest_path.parent
    rows, _ = load_pool(manifest_path, read_catalog())
    packet_root, split_root = base / "packets", base / "splits"
    if not split_root.is_dir():
        raise ValueError("This collection has no split directory to reset.")
    if archive_path.suffix != ".zip" or not archive_path.is_relative_to(PROJECT_ROOT / "deprecated"):
        raise ValueError("Keep the old allocation in a new ZIP under deprecated/.")
    if archive_path.exists():
        raise ValueError("The allocation backup already exists; do not overwrite it.")
    split_files = list(split_root.iterdir())
    if any(not path.is_file() or path.is_symlink() for path in split_files):
        raise ValueError("Unexpected directory or symbolic link in split metadata.")
    protected = [manifest_path, base / "index.csv", base / "summary.json", *split_files]
    originals = {path: path.read_bytes() for path in protected}
    manifest, summary = json_object(originals[manifest_path]), json_object(originals[base / "summary.json"])
    if not summary.get("splits_assigned"):
        raise ValueError("Collection metadata does not describe an assigned split.")
    moves, paths = [], {}
    for row in rows:
        source = project_path(row["packet_path"])
        target = project_path(packet_root / f"{row['packet_id']}.json")
        if (not source.is_relative_to(packet_root) or not target.is_relative_to(packet_root)
                or source.is_symlink() or (target != source and target.exists())):
            raise ValueError("Unsafe, duplicated or occupied packet destination.")
        paths[row["packet_id"]] = relative(target)
        if source != target:
            moves.append((source, target))
    actual = {path.resolve() for path in packet_root.rglob("*.json")}
    if actual != {project_path(row["packet_path"]) for row in rows}:
        raise ValueError("Packet directory contains missing or unlisted packet files.")
    for entry in manifest["entries"]:
        entry["packet_path"] = paths[entry["packet_id"]]
        entry.pop("split", None)
        entry.pop("holdout_subset", None)
    manifest["split"] = "unassigned"
    for key in ("packet_layout", "split_directory", "packet_layout_updated_at_utc", "manifest_sha256_before_layout"):
        summary.pop(key, None)
    summary["splits_assigned"] = False
    summary["split_reset"] = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "archive": relative(archive_path), "packets": len(rows),
        "reason": "Return to exported candidates for rule-based screening before new allocation.",
    }
    reader = csv.DictReader(io.StringIO(originals[base / "index.csv"].decode("utf-8-sig")))
    index, columns = list(reader), reader.fieldnames
    if len(index) != len(paths) or {row["packet_id"] for row in index} != set(paths):
        raise ValueError("Pool index differs from the manifest.")
    for row in index:
        row["packet_path"] = paths[row["packet_id"]]
    text = io.StringIO(newline="")
    writer = csv.DictWriter(text, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(index)
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive_path, "x", compression=ZIP_DEFLATED) as archive:
        for path, raw in originals.items():
            archive.writestr(relative(path), raw)
    with ZipFile(archive_path) as archive:
        if any(archive.read(relative(path)) != raw for path, raw in originals.items()):
            raise ValueError("Allocation archive does not match its inputs.")
    summary["split_reset"]["archive_sha256"] = fingerprint(archive_path.read_bytes())
    completed = []
    try:
        for source, target in moves:
            source.rename(target)
            completed.append((source, target))
        atomic_json(manifest_path, manifest)
        atomic_write(base / "index.csv", text.getvalue().encode("utf-8-sig"))
        atomic_json(base / "summary.json", summary)
        for path in split_files:
            path.unlink()
        split_root.rmdir()
    except Exception:
        split_root.mkdir(exist_ok=True)
        for source, target in reversed(completed):
            target.rename(source)
        for path, raw in originals.items():
            atomic_write(path, raw)
        raise
    # Remove only empty, resolved subdirectories inside this collection's packet root.
    for path in sorted(packet_root.rglob("*"), key=lambda item: len(item.parts), reverse=True):
        if path.is_dir() and not path.is_symlink() and path.resolve().is_relative_to(packet_root):
            if not any(path.iterdir()):
                path.rmdir()
    return {"status": "export_only", "packets": len(rows), "archive": relative(archive_path),
            "manifest": relative(manifest_path)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool-manifest", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = reset(args.pool_manifest, args.archive)
    except (OSError, UnicodeError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
