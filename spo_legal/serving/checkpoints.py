"""Pinned checkpoint manifest and local cache inspection; no downloads or GPU work."""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from spo_legal.serving.records import EngineError, owned_identity, read_json


def load_checkpoints(path: Path) -> list[dict]:
    """Require immutable revisions and a safe, size-recorded download inventory."""
    manifest = read_json(path)
    if manifest.get("format_version") != 1:
        raise EngineError("unsupported_checkpoint_manifest")
    models = manifest.get("models", [])
    identifiers = set()
    for model in models:
        identifier = model["id"]
        if not re.fullmatch(r"[a-z0-9-]+", identifier) or identifier in identifiers:
            raise EngineError("invalid_checkpoint_id")
        identifiers.add(identifier)
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", model["repository"]):
            raise EngineError("invalid_checkpoint_repository")
        if not re.fullmatch(r"[0-9a-f]{40}", model["revision"]):
            raise EngineError("checkpoint_requires_pinned_revision")
        files = model["files"]
        names = set()
        for entry in files:
            name = entry["name"]
            if (
                not name
                or PurePosixPath(name).is_absolute()
                or ".." in PurePosixPath(name).parts
                or "\\" in name
                or name in names
                or type(entry["bytes"]) is not int
                or entry["bytes"] < 0
                or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", entry["blob"])
            ):
                raise EngineError("invalid_checkpoint_file_inventory")
            names.add(name)
        if not {"config.json", "tokenizer_config.json"} <= names or not any(
            name.endswith(".safetensors") for name in names
        ):
            raise EngineError("incomplete_checkpoint_file_inventory")
    if not models:
        raise EngineError("empty_checkpoint_manifest")
    return models


def snapshot_path(workspace: Path, model: dict) -> Path:
    return (
        workspace
        / "cache/weights"
        / ("models--" + model["repository"].replace("/", "--"))
        / "snapshots"
        / model["revision"]
    )


def cached_file(path: Path, expected_bytes: int) -> bool:
    try:
        return path.is_file() and path.stat().st_size == expected_bytes
    except OSError:
        return False


def weight_progress(workspace: Path, model: dict) -> dict:
    """Count complete weights and this process's open HTTP partials, excluding old remnants."""
    snapshot = snapshot_path(workspace, model)
    weights = [
        entry for entry in model["files"] if entry["name"].endswith(".safetensors")
    ]
    observed = {
        entry["blob"]: entry["bytes"]
        if cached_file(snapshot / entry["name"], entry["bytes"])
        else 0
        for entry in weights
    }
    expected = {entry["blob"]: entry["bytes"] for entry in weights}
    blobs = snapshot.parent.parent / "blobs"
    try:
        descriptors = list(Path("/proc/self/fd").iterdir())
    except OSError:
        descriptors = []
    for descriptor in descriptors:
        try:
            target = descriptor.resolve()
            blob = target.name.split(".", 1)[0]
            if (
                target.parent == blobs
                and target.name.endswith(".incomplete")
                and blob in expected
            ):
                observed[blob] = max(
                    observed[blob], min(target.stat().st_size, expected[blob])
                )
        except OSError:
            continue
    return {
        "observed_weight_bytes": sum(observed.values()),
        "total_weight_bytes": sum(expected.values()),
        "method": "complete_snapshot_files_and_own_open_partials_not_checksum_verification",
    }


def other_downloads(workspace: Path) -> list[str]:
    """Wait only for live, identity-verified download commands owned by this account."""
    active = []
    for path in (workspace / "downloads").glob("*/download.json"):
        try:
            record = read_json(path)
            if record.get("status") == "downloading" and owned_identity(
                record.get("process", {})
            ):
                active.append(path.parent.name)
        except (EngineError, OSError, KeyError, TypeError):
            continue
    return active
