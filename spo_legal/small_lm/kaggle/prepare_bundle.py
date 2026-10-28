"""Prepare a private Kaggle input bundle locally; never upload or call a model."""

# ruff: noqa: E402 -- direct script execution needs the checkout on sys.path first.

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from spo_legal.packets import check_manifest
from data_preparation.paths import resolve_project_path
from spo_legal.translation.direct.prompts import (
    compile_translator,
)
from spo_legal.representation.schema import read_json
from spo_legal.small_lm.kaggle.engine import digest, write_json
from spo_legal.small_lm.kaggle.run import validate_settings

BASE_FILES = (
    "data_preparation/__init__.py",
    "data_preparation/paths.py",
    "spo_legal/__init__.py",
    "spo_legal/execution/__init__.py",
    "spo_legal/execution/layout.py",
    "spo_legal/errors.py",
    "spo_legal/packets.py",
    "spo_legal/representation/__init__.py",
    "spo_legal/representation/schema.py",
    "spo_legal/prompts/__init__.py",
    "spo_legal/prompts/common.py",
    "spo_legal/translation/__init__.py",
    "spo_legal/translation/direct/__init__.py",
    "spo_legal/translation/direct/prompts.py",
    "spo_legal/translation/direct/prompt_templates/translator.md",
    "spo_legal/translation/direct/prompt_templates/examples.json",
)
EXPERIMENT_FILES = (
    "__init__.py",
    "engine.py",
    "run.py",
    "prepare_bundle.py",
    "bootstrap.py",
    "settings.json",
    "kernel-metadata.json",
    "README.md",
    "requirements-local.txt",
    ".gitignore",
)


def project_file(relative: str) -> Path:
    """Only package resolved regular files from this checkout."""
    path = resolve_project_path(relative, PROJECT_ROOT)
    if not path.is_relative_to(PROJECT_ROOT) or not path.is_file():
        raise ValueError("bundle_path_outside_project_or_missing")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--owner", default=os.environ.get("KAGGLE_USERNAME", "nano1410")
    )
    parser.add_argument("--stage", choices=("first", "five", "first-then-five"))
    parser.add_argument("--settings", type=Path, default=HERE / "settings.json")
    arguments = parser.parse_args()
    owner = arguments.owner or "YOUR_KAGGLE_USERNAME"
    if arguments.owner and not re.fullmatch(r"[A-Za-z0-9_-]+", owner):
        raise ValueError("invalid_kaggle_username")
    settings = read_json(arguments.settings)
    if arguments.stage:
        settings["stage"] = arguments.stage
    validate_settings(settings)
    manifest_path = project_file(settings["manifest"])
    manifest = read_json(manifest_path)
    members = set(BASE_FILES)
    relative_experiment = HERE.relative_to(PROJECT_ROOT).as_posix()
    members.update(
        relative_experiment + "/" + filename for filename in EXPERIMENT_FILES
    )
    members.add(settings["manifest"])
    for entry in manifest["entries"]:
        packet_path = project_file(entry["packet_path"])
        packet = read_json(packet_path)
        project_file(packet["source"]["path"])
        members.update((entry["packet_path"], packet["source"]["path"]))
    report = check_manifest(manifest, PROJECT_ROOT)
    if not report["valid"] or len(manifest["entries"]) != 5:
        raise ValueError("invalid_five_case_manifest")
    if settings["first_packet_id"] not in {
        entry["packet_id"] for entry in manifest["entries"]
    }:
        raise ValueError("first_packet_not_in_manifest")
    stamp = (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        + "_"
        + uuid.uuid4().hex[:8]
    )
    output = HERE / "work" / "prepared" / stamp
    dataset, kernel = output / "dataset", output / "kernel"
    dataset.mkdir(parents=True, exist_ok=False)
    kernel.mkdir()
    bundle = dataset / "spo-small-lm-bundle.zip"
    snapshot = {
        "files": {},
        "prepared_prompts": {},
        "scope": "development_translation_only",
    }
    with zipfile.ZipFile(bundle, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(members):
            raw = project_file(name).read_bytes()
            if name == relative_experiment + "/settings.json":
                raw = (
                    json.dumps(settings, ensure_ascii=False, indent=2) + "\n"
                ).encode("utf-8")
            snapshot["files"][name] = hashlib.sha256(raw).hexdigest()
            archive.writestr(name, raw)
        for entry in manifest["entries"]:
            packet = read_json(PROJECT_ROOT / entry["packet_path"])
            prompt = compile_translator(packet, style=settings["prompt_style"])
            snapshot["prepared_prompts"][entry["packet_id"]] = prompt.metadata()
        archive.writestr(
            "bundle-manifest.json",
            json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n",
        )
    (dataset / "spo-small-lm-bundle.sha256").write_text(
        digest(bundle) + "\n", encoding="ascii"
    )
    write_json(output / "packet_validation.json", report)
    write_json(output / "bundle-manifest.json", snapshot)
    write_json(
        dataset / "dataset-metadata.json",
        {
            "id": owner + "/spo-small-lm-inputs",
            "title": "SPO Small LM Inputs",
            "licenses": [{"name": "other"}],
            "description": "Private development bundle: selected judicial inputs, source snapshots, and the SPO translation implementation. No independent gold answers included.",
        },
    )
    metadata = read_json(HERE / "kernel-metadata.json")
    metadata["id"] = owner + "/spo-qwen35-4b-pilot"
    metadata["dataset_sources"] = [owner + "/spo-small-lm-inputs"]
    write_json(kernel / "kernel-metadata.json", metadata)
    shutil.copyfile(HERE / "bootstrap.py", kernel / "bootstrap.py")
    write_json(
        output / "preparation.json",
        {
            "stage": settings["stage"],
            "owner_configured": bool(arguments.owner),
            "bundle_sha256": digest(bundle),
            "bundle_size_bytes": bundle.stat().st_size,
            "model_weights_included": False,
            "upload_performed": False,
            "model_called": False,
        },
    )
    print(
        json.dumps(
            {"prepared": str(output), "owner_configured": bool(arguments.owner)},
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
