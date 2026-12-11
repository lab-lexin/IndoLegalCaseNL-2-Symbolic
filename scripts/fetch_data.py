"""Download our data from Hugging Face and put it in place.

  python scripts/fetch_data.py [group ...] [--keep-archives] [--from FOLDER]

Groups (configs/publish/hosting.json):
  data         Luna outputs, XML audit, packets and splits       (scripts/data)
  sft          teacher runs, prepared pairs, token profiles       (scripts/sft, scripts/rq3)
  rq3          training records and the 16 LoRA adapters          (scripts/rq3)
  translation  the 29 translation runs of RQ1, RQ2 and RQ3        (replay of scripts/rq, scripts/rq3)
  eval         the 13 reconstruction and 13 SubQ judge runs       (scripts/eval)
No group means all of them (about 4 GB to download).

Every file is checked against the sha256 in configs/publish/manifest.csv. Each archive
holds one folder, with paths relative to the project root; it is unpacked next to
its place as <folder>.partial and then renamed. A folder that already exists is left
alone. Standard library only. While the repository is private, set HF_TOKEN.
--from reads a local copy of the dataset instead of Hugging Face.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request
from pathlib import Path, PurePosixPath

if not sys.flags.utf8_mode:
    raise SystemExit(subprocess.call([sys.executable, "-X", "utf8", *sys.argv]))

ROOT = Path(__file__).resolve().parents[1]
HOSTING = json.loads((ROOT / "configs/publish/hosting.json").read_text(encoding="utf-8"))
MANIFEST = ROOT / "configs/publish/manifest.csv"
DOWNLOADS = ROOT / "work/downloads"
URL = f"https://huggingface.co/datasets/{HOSTING['repository']}/resolve/main/"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def download(path: str, target: Path, expected: str, base: str) -> None:
    if target.is_file() and sha256(target) == expected:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(base + path)
    if os.environ.get("HF_TOKEN"):
        request.add_header("Authorization", "Bearer " + os.environ["HF_TOKEN"])
    partial = target.with_name(target.name + ".partial")
    with urllib.request.urlopen(request, timeout=600) as response, open(partial, "wb") as handle:
        shutil.copyfileobj(response, handle, 1 << 20)
    if sha256(partial) != expected:
        partial.unlink()
        raise SystemExit(f"{path}: the download does not match its sha256 in the manifest")
    rename(partial, target)


def rename(source: Path, target: Path) -> None:
    """Rename, retrying for a minute: on Windows a virus scanner can hold new files briefly."""
    for wait in (1, 2, 4, 8, 15, 30):
        try:
            source.replace(target)
            return
        except PermissionError:
            time.sleep(wait)
    source.replace(target)


def long_path(path: Path) -> str:
    """Windows refuses paths over 260 characters unless they start with \\\\?\\; some runs go deeper."""
    text = str(Path(path).resolve())
    return "\\\\?\\" + text if os.name == "nt" and not text.startswith("\\\\?\\") else text


def unpack(archive: Path, folder: str) -> None:
    """Unpack next to its place (<folder>.partial), check every member is inside `folder`, then rename."""
    target = ROOT / folder
    partial = target.with_name(target.name + ".partial")
    if partial.exists():
        shutil.rmtree(long_path(partial))
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar:
            name = PurePosixPath(member.name)
            if not member.isfile() or name.is_absolute() or ".." in name.parts \
                    or not member.name.startswith(folder + "/"):
                raise SystemExit(f"{archive.name}: unexpected member {member.name}")
            out = long_path(partial / name.relative_to(folder))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with tar.extractfile(member) as source, open(out, "wb") as handle:
                shutil.copyfileobj(source, handle, 1 << 20)
            os.utime(out, (member.mtime, member.mtime))
    rename(partial, target)


def main(argv: list[str]) -> int:
    keep = "--keep-archives" in argv
    base = URL
    if "--from" in argv:
        index = argv.index("--from")
        base = Path(argv[index + 1]).resolve().as_uri() + "/"
        argv = argv[:index] + argv[index + 2:]
    names = [a for a in argv if not a.startswith("--")]
    unknown = sorted(set(names) - set(HOSTING["groups"]))
    if unknown:
        raise SystemExit(f"unknown group: {', '.join(unknown)}; groups: {', '.join(HOSTING['groups'])}")
    with open(MANIFEST, encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if not names or row["group"] in names]
    total = sum(int(row["size"]) for row in rows)
    print(f"{len(rows)} files, {total / 1e9:.1f} GB to check or download from {base}", flush=True)
    for row in rows:
        path = row["path"]
        if row["kind"] == "file":
            target = ROOT / path
            if target.is_file():
                note = "present" if sha256(target) == row["sha256"] else "present, differs from ours (kept)"
                print(f"[{row['group']}] {note}: {path}")
                continue
            download(path, target, row["sha256"], base)
            print(f"[{row['group']}] downloaded {path}")
            continue
        folder = path.removesuffix(".tar.gz")
        if (ROOT / folder).exists():
            print(f"[{row['group']}] present: {folder}")
            continue
        archive = DOWNLOADS / path
        download(path, archive, row["sha256"], base)
        unpack(archive, folder)
        if not keep:
            archive.unlink()
        print(f"[{row['group']}] in place: {folder} ({row['files']} files)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
