"""Export a credential reference and immutable model identity from an owned launch."""

from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

from spo_legal.serving.records import (
    EngineError,
    fingerprint,
    owned_identity,
    read_json,
    write_json,
)


def export_connection(run_dir: Path, output: Path) -> Path:
    record = read_json(run_dir / "server.json")
    profile = read_json(run_dir / "profile.json")
    endpoint = read_json(run_dir / "endpoint.json")
    if (
        record.get("status") != "ready"
        or not owned_identity(record.get("supervisor", {}))
        or not owned_identity(record.get("engine", {}))
    ):
        raise EngineError("connection_export_requires_live_owned_ready_server")
    if record.get("profile_sha256") != fingerprint(profile) or endpoint.get(
        "server_id"
    ) != record.get("server_id"):
        raise EngineError("server_record_identity_mismatch")
    model = profile["model"]
    value = {
        "format_version": 1,
        "base_url": endpoint["base_url"],
        "model": endpoint["model"],
        "backend": "vllm",
        "api_key_file": endpoint["api_key_file"],
        "idle_timeout_seconds": profile["server"].get(
            "client_idle_timeout_seconds", 180
        ),
        "context_capacity": profile["server"]["max_model_len"],
        "capabilities": {
            "output_modes": ["text", "json", "schema"],
            "generation_controls": [
                "thinking",
                "top_p",
                "top_k",
                "min_p",
                "presence_penalty",
                "frequency_penalty",
                "repetition_penalty",
                "seed",
            ],
            "tokenize": True,
        },
        "model_identity": {
            "repository": model["repository"],
            "revision": model["revision"],
            "tokenizer_revision": model["revision"],
            "dtype": model["dtype"],
            "vllm_version": profile["server"]["vllm_version"],
            "reasoning_parser": profile["server"].get("reasoning_parser", "qwen3"),
            "profile_sha256": record["profile_sha256"],
            "server_id": record["server_id"],
            "server_run": str(run_dir.resolve()),
        },
    }
    if "local_export" in model:
        artifact = (record.get("model_cache") or {}).get("local_export")
        if (
            not isinstance(artifact, dict)
            or artifact.get("manifest_sha256")
            != model["local_export"]["manifest_sha256"]
        ):
            raise EngineError("local_export_identity_not_verified")
        fields = {
            "local_export_path": artifact.get("path"),
            "local_export_manifest_sha256": artifact.get("manifest_sha256"),
            "local_export_kind": artifact.get("kind"),
            "source_checkpoint": artifact.get("source_checkpoint"),
        }
        if any(not isinstance(item, str) or not item for item in fields.values()):
            raise EngineError("local_export_identity_not_verified")
        value["model_identity"].update(fields)
    if output.exists() or output.is_symlink():
        raise EngineError("connection_output_already_exists")
    previous = os.umask(0o077)
    temporary = output.with_name(output.name + "." + uuid4().hex + ".tmp")
    try:
        output.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        write_json(temporary, value)
        # Publish a complete file without replacing another launch's connection.
        try:
            os.link(temporary, output)
        except FileExistsError:
            raise EngineError("connection_output_already_exists") from None
        descriptor = os.open(output.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    finally:
        os.umask(previous)
        temporary.unlink(missing_ok=True)
    return output
