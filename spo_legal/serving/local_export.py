"""Identify and verify a pinned merged training export before server allocation."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from spo_legal.serving.records import EngineError, read_json


def validate_reference(value: object) -> None:
    if (
        not isinstance(value, dict)
        or set(value) != {"path", "manifest_sha256"}
        or not isinstance(value["path"], str)
        or not value["path"].strip()
        or not isinstance(value["manifest_sha256"], str)
        or re.fullmatch(r"[0-9a-f]{64}", value["manifest_sha256"]) is None
    ):
        raise EngineError("invalid_local_export_reference")


def export_path(model: dict, project_root: Path) -> Path:
    value = Path(model["local_export"]["path"])
    return (value if value.is_absolute() else project_root / value).resolve()


def file_hash(path: Path) -> str:
    """Stream large shards rather than temporarily loading them into host RAM."""
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def verify_export(model: dict, project_root: Path) -> dict:
    reference = model["local_export"]
    validate_reference(reference)
    directory = export_path(model, project_root)
    manifest_file = directory / "export_manifest.json"
    try:
        if file_hash(manifest_file) != reference["manifest_sha256"]:
            raise EngineError("local_export_manifest_hash_mismatch")
        manifest = read_json(manifest_file)
        if (
            not isinstance(manifest, dict)
            or manifest.get("status") != "complete"
            or manifest.get("kind") != "merged_bf16"
        ):
            raise EngineError("serving_requires_complete_merged_bf16_export")
        base = manifest.get("base_model")
        if not isinstance(base, dict) or any(
            base.get(key) != model[key] for key in ("repository", "revision")
        ):
            raise EngineError("local_export_base_identity_mismatch")
        files = manifest.get("files")
        if (
            not isinstance(files, dict)
            or not {"config.json", "tokenizer.json", "tokenizer_config.json"}
            <= files.keys()
        ):
            raise EngineError("local_export_file_inventory_incomplete")
        if not (
            "model.safetensors" in files or "model.safetensors.index.json" in files
        ):
            raise EngineError("local_export_weight_inventory_missing")
        for name, expected in files.items():
            if (
                not isinstance(name, str)
                or Path(name).name != name
                or "/" in name
                or "\\" in name
                or name in (".", "..")
                or not isinstance(expected, str)
                or re.fullmatch(r"[0-9a-f]{64}", expected) is None
            ):
                raise EngineError("invalid_local_export_file_inventory")
            file = directory / name
            if (
                not file.resolve().is_relative_to(directory)
                or file_hash(file) != expected
            ):
                raise EngineError("local_export_file_hash_mismatch")
        index = directory / "model.safetensors.index.json"
        if index.is_file():
            weights = read_json(index)
            mapping = weights.get("weight_map") if isinstance(weights, dict) else None
            if (
                not isinstance(mapping, dict)
                or not mapping
                or any(
                    not isinstance(name, str) or name not in files
                    for name in mapping.values()
                )
            ):
                raise EngineError("local_export_weight_inventory_incomplete")
        config = read_json(directory / "config.json")
        if not isinstance(config, dict) or config.get("quantization_config"):
            raise EngineError("local_export_quantization_not_supported")
    except OSError:
        raise EngineError("local_export_missing_or_unreadable") from None
    return {
        "path": str(directory),
        "manifest_sha256": reference["manifest_sha256"],
        "kind": manifest["kind"],
        "base_model": base,
        "source_checkpoint": manifest.get("source_checkpoint"),
        "selection": manifest.get("selection"),
        "verification": "manifest_and_all_exported_file_sha256",
    }
