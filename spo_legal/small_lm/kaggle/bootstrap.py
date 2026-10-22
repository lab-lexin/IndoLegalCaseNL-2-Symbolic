"""Kaggle code_file: unpack the private snapshot and launch its experiment."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path


def checksum(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def main() -> int:
    scratch = Path("/tmp/spo_legal/small_lm/kaggle/work")
    results = Path("/kaggle/working/spo_legal/small_lm/kaggle/work")
    results.mkdir(parents=True, exist_ok=True)
    failure = results / "bootstrap_failure.json"
    try:
        project = scratch / "project"
        project.mkdir(parents=True, exist_ok=False)
        inputs = Path("/kaggle/input")
        bundles = list(inputs.rglob("spo-small-lm-bundle.zip"))
        if len(bundles) == 1:
            bundle = bundles[0]
            expected = bundle.with_suffix(".sha256").read_text(encoding="ascii").strip()
            if checksum(bundle) != expected:
                raise RuntimeError("bundle_hash_mismatch")
            with zipfile.ZipFile(bundle) as archive:
                snapshot = json.loads(archive.read("bundle-manifest.json"))
                names = archive.namelist()
                if len(names) != len(set(names)) or set(names) != set(
                    snapshot["files"]
                ) | {"bundle-manifest.json"}:
                    raise RuntimeError("unexpected_bundle_members")
                for name, expected_hash in snapshot["files"].items():
                    target = (project / name).resolve()
                    if not target.is_relative_to(project.resolve()):
                        raise RuntimeError("unsafe_bundle_path")
                    raw = archive.read(name)
                    if hashlib.sha256(raw).hexdigest() != expected_hash:
                        raise RuntimeError("bundle_member_hash_mismatch")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(raw)
        elif not bundles:
            # Some dataset ingestion paths expose the archive's expanded contents.
            manifests = list(inputs.rglob("bundle-manifest.json"))
            if len(manifests) != 1:
                raise RuntimeError("attach_exactly_one_experiment_bundle")
            mounted = manifests[0].parent
            snapshot = json.loads(manifests[0].read_text(encoding="utf-8"))
            for name, expected_hash in snapshot["files"].items():
                source, target = (mounted / name).resolve(), (project / name).resolve()
                if not source.is_relative_to(
                    mounted.resolve()
                ) or not target.is_relative_to(project.resolve()):
                    raise RuntimeError("unsafe_bundle_path")
                if checksum(source) != expected_hash:
                    raise RuntimeError("bundle_member_hash_mismatch")
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
        else:
            raise RuntimeError("attach_exactly_one_experiment_bundle")
        (results / "bundle-manifest.json").write_text(
            json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        command = [
            sys.executable,
            "-B",
            "-X",
            "utf8",
            str(project / "spo_legal/small_lm/kaggle/run.py"),
            "--work-dir",
            str(results),
            "--cache-dir",
            str(scratch / "cache"),
        ]
        return subprocess.run(command, cwd=project, check=False).returncode
    except Exception as error:
        failure.write_text(
            json.dumps(
                {
                    "category": type(error).__name__,
                    "detail": str(error)
                    if isinstance(error, RuntimeError)
                    else "bootstrap_failed",
                }
            )
            + "\n",
            encoding="utf-8",
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
