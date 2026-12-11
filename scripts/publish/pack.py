"""Pack the hosted data for upload (for us, the authors; readers use scripts/fetch_data.py).

  python scripts/publish/pack.py [group ...] [--rebuild]

Reads configs/publish/hosting.json. Each folder becomes work/publish/<folder>.tar.gz,
each file is copied to work/publish/<file>. Paths inside an archive are relative to
the project root. Archives are built the same way every time (sorted entries, owner
and gzip time cleared), and an existing archive is kept unless --rebuild (its manifest row is rebuilt from it if missing).
Writes configs/publish/manifest.csv (one row per hosted file, with its sha256) and a
copy as work/publish/MANIFEST.csv, plus work/publish/README.md from
configs/publish/dataset_card.md. Upload with:

  hf upload nano1410/NL2SPO-indo-criminal-theft work/publish . --repo-type dataset

Run it in tmux; if it stops, the same command uploads only what is missing.

A folder is refused when it is incomplete: a manifest.json that lists files must have
them all, and a training run must hold the adapters of its four exported checkpoints.
Of a training run's checkpoints only those adapters are packed (adapter_model.safetensors,
adapter_config.json, trainer_state.json), not the optimizer states.
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

if not sys.flags.utf8_mode:
    raise SystemExit(subprocess.call([sys.executable, "-X", "utf8", *sys.argv]))

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = ROOT / "configs/publish"
STAGING = ROOT / "work/publish"
MANIFEST = SETTINGS / "manifest.csv"
FIELDS = ("group", "path", "kind", "files", "bytes", "size", "sha256")
ADAPTER_FILES = ("adapter_model.safetensors", "adapter_config.json", "trainer_state.json")


def long_path(path: Path) -> str:
    """Windows refuses paths over 260 characters unless they start with \\\\?\\; some runs go deeper."""
    text = str(Path(path).resolve())
    return "\\\\?\\" + text if os.name == "nt" and not text.startswith("\\\\?\\") else text


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def training_files(folder: Path) -> list[Path]:
    """The run's records, and the adapters of the checkpoints step 4 exports."""
    steps = read_json(folder / "milestones.json")["epochs_by_update"]
    files = [p for p in folder.iterdir() if p.is_file()]
    for step in steps:
        checkpoint = folder / "checkpoints" / f"checkpoint-{step}"
        missing = [name for name in ADAPTER_FILES if not (checkpoint / name).is_file()]
        if missing:
            raise SystemExit(f"{checkpoint.relative_to(ROOT).as_posix()}: missing {', '.join(missing)} "
                             "(copy the adapters from the training machine first)")
        files += [checkpoint / name for name in ADAPTER_FILES]
    return files


def folder_files(folder: Path) -> list[Path]:
    if not folder.is_dir():
        raise SystemExit(f"missing folder: {folder.relative_to(ROOT).as_posix()}")
    if folder.parent == ROOT / "runs/training":
        files = training_files(folder)
    else:
        files = []
        base = long_path(folder)
        for current, dirs, names in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            relative = os.path.relpath(current, base)
            files += [folder / relative / name if relative != "." else folder / name for name in names]
    listed = folder / "manifest.json"
    if listed.is_file():
        names = (read_json(listed) or {}).get("files")
        if isinstance(names, dict):
            missing = [name for name in names if not (folder / name).is_file()]
            if missing:
                raise SystemExit(f"{folder.relative_to(ROOT).as_posix()}: its manifest.json lists "
                                 f"{len(missing)} missing files, e.g. {missing[0]}")
    return sorted(files, key=lambda p: p.relative_to(ROOT).as_posix())


def pack(folder: Path, archive: Path) -> tuple[int, int]:
    files = folder_files(folder)
    archive.parent.mkdir(parents=True, exist_ok=True)
    partial = archive.with_name(archive.name + ".partial")
    total = 0
    with open(partial, "wb") as raw, \
            gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0, compresslevel=6) as zipped, \
            tarfile.open(fileobj=zipped, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for path in files:
            info = tar.gettarinfo(long_path(path), arcname=path.relative_to(ROOT).as_posix())
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            info.mode = 0o644
            total += info.size
            with open(long_path(path), "rb") as handle:
                tar.addfile(info, handle)
    partial.replace(archive)
    return len(files), total


def load_rows() -> dict[str, dict]:
    if not MANIFEST.is_file():
        return {}
    with open(MANIFEST, encoding="utf-8", newline="") as handle:
        return {row["path"]: row for row in csv.DictReader(handle)}


def row_from_archive(group: str, hosted: str, archive: Path) -> dict:
    """The manifest row of an archive already built (after an interrupted run)."""
    count = total = 0
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar:
            count += 1
            total += member.size
    return {"group": group, "path": hosted, "kind": "folder", "files": count,
            "bytes": total, "size": archive.stat().st_size, "sha256": sha256(archive)}


def save(rows: dict, order: dict) -> list[dict]:
    known = sorted((r for r in rows.values() if r["path"] in order), key=lambda r: order[r["path"]])
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(known)
    return known


def main(argv: list[str]) -> int:
    rebuild = "--rebuild" in argv
    names = [a for a in argv if not a.startswith("--")]
    hosting = read_json(SETTINGS / "hosting.json")
    unknown = sorted(set(names) - set(hosting["groups"]))
    if unknown:
        raise SystemExit(f"unknown group: {', '.join(unknown)}; groups: {', '.join(hosting['groups'])}")
    order = {path: i for i, path in enumerate(
        p + ".tar.gz" if kind == "folders" else p
        for items in hosting["groups"].values() for kind in ("folders", "files") for p in items[kind])}
    rows = load_rows()
    for group, items in hosting["groups"].items():
        if names and group not in names:
            continue
        for folder in items["folders"]:
            hosted = folder + ".tar.gz"
            archive = STAGING / hosted
            if archive.is_file() and not rebuild:
                if hosted not in rows:
                    rows[hosted] = row_from_archive(group, hosted, archive)
                    save(rows, order)
                print(f"[{group}] kept   {hosted}")
                continue
            try:
                count, total = pack(ROOT / folder, archive)
            except (SystemExit, OSError) as refused:   # report it, pack the rest
                print(f"[{group}] REFUSED {folder}: {refused}", flush=True)
                continue
            rows[hosted] = {"group": group, "path": hosted, "kind": "folder", "files": count,
                            "bytes": total, "size": archive.stat().st_size, "sha256": sha256(archive)}
            save(rows, order)
            print(f"[{group}] packed {hosted}: {count} files, {total / 1e6:.1f} MB -> "
                  f"{archive.stat().st_size / 1e6:.1f} MB", flush=True)
        for name in items["files"]:
            source, target = ROOT / name, STAGING / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            rows[name] = {"group": group, "path": name, "kind": "file", "files": 1,
                          "bytes": source.stat().st_size, "size": source.stat().st_size, "sha256": sha256(target)}
            save(rows, order)
            print(f"[{group}] copied {name}")
    known = save(rows, order)
    STAGING.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(MANIFEST, STAGING / "MANIFEST.csv")
    card = SETTINGS / "dataset_card.md"
    if card.is_file():
        shutil.copyfile(card, STAGING / "README.md")
    missing = [p for p in order if p not in rows]
    print(f"manifest: {len(known)} of {len(order)} hosted files"
          + (f"; not packed yet: {len(missing)}, e.g. {missing[0]}" if missing else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
