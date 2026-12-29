"""Validate deployment profiles and build model-server arguments."""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path
from typing import Any

from spo_legal.serving.local_export import (
    export_path,
    validate_reference,
    verify_export,
)
from spo_legal.serving.records import EngineError, read_json

_PACKAGE_PARENT = Path(__file__).resolve().parents[2]
_SOURCE_CHECKOUT = (_PACKAGE_PARENT / "pyproject.toml").is_file()
PROJECT_ROOT = _PACKAGE_PARENT if _SOURCE_CHECKOUT else Path.cwd()
DEFAULT_PROFILE = PROJECT_ROOT / "configs/serving/models/qwen35_9b.json"
DEFAULT_WORKSPACE = PROJECT_ROOT / "work/serving"

# These native BF16 checkpoints share the HTTP contract, but not the reasoning parser.
MODEL_PARSERS = {
    "Qwen/Qwen3.5-4B": "qwen3",
    "Qwen/Qwen3.5-9B": "qwen3",
    "google/gemma-4-E2B-it": "gemma4",
    "google/gemma-4-E4B-it": "gemma4",
    "aisingapore/Gemma-SEA-LION-v4.5-E2B-IT": "gemma4",
}


def keys(value: Any, required: set[str], optional: set[str] | None = None) -> None:
    """Reject misspellings instead of quietly ignoring execution settings."""
    if not isinstance(value, dict) or not required <= value.keys():
        raise EngineError("invalid_configuration_fields")
    if value.keys() - required - (optional or set()):
        raise EngineError("unknown_configuration_fields")


def number(value: Any, low: float, high: float, *, integer: bool = False) -> None:
    types = (int,) if integer else (int, float)
    if type(value) not in types or not math.isfinite(value) or not low <= value <= high:
        raise EngineError("invalid_numeric_configuration")


def load_profile(path: Path) -> dict[str, Any]:
    profile = read_json(path)
    if not isinstance(profile, dict):
        raise EngineError("invalid_configuration_fields")
    version = profile.get("format_version")
    if type(version) is not int or version != 2:
        raise EngineError("unsupported_profile_version")
    keys(profile, {"format_version", "model", "server", "monitoring", "backend"})
    if profile["backend"] != "vllm":
        raise EngineError("unsupported_serving_backend")
    model = profile["model"]
    keys(model, {"repository", "revision", "served_name", "dtype"}, {"local_export"})
    if "local_export" in model:
        validate_reference(model["local_export"])
    if not isinstance(model["repository"], str) or not re.fullmatch(
        r"[\w.-]+/[\w.-]+", model["repository"]
    ):
        raise EngineError("invalid_model_repository")
    if not isinstance(model["revision"], str) or not re.fullmatch(
        r"[0-9a-f]{40}", model["revision"]
    ):
        raise EngineError("immutable_model_revision_required")
    if model["repository"] not in MODEL_PARSERS:
        raise EngineError("unsupported_serving_model_repository")
    if not isinstance(model["served_name"], str) or not re.fullmatch(
        r"[\w.-]+", model["served_name"]
    ):
        raise EngineError("invalid_served_name")
    if model["dtype"] != "bfloat16":
        raise EngineError("serving_profile_requires_bfloat16")
    server = profile["server"]
    keys(
        server,
        {
            "vllm_version",
            "host",
            "port",
            "cuda_visible_devices",
            "cuda_home",
            "gpu_memory_utilization",
            "max_model_len",
            "kv_cache_memory_bytes",
            "max_num_seqs",
            "max_num_batched_tokens",
            "cpu_threads",
            "enforce_eager",
            "startup_timeout_seconds",
            "shutdown_grace_seconds",
        },
        {"reasoning_parser", "client_idle_timeout_seconds"},
    )
    # Older Qwen v2 profiles omitted this field. Gemma profiles must select it explicitly.
    parser = server.setdefault("reasoning_parser", "qwen3")
    if parser != MODEL_PARSERS[model["repository"]]:
        raise EngineError("reasoning_parser_does_not_match_model")
    if server["host"] != "127.0.0.1":
        raise EngineError("loopback_bind_required")
    if type(server["enforce_eager"]) is not bool:
        raise EngineError("invalid_eager_execution_setting")
    if "client_idle_timeout_seconds" in server:
        number(server["client_idle_timeout_seconds"], 1, 86400, integer=True)
    number(server["gpu_memory_utilization"], 0.01, 0.9)
    if server["cuda_home"] is not None and (
        not isinstance(server["cuda_home"], str)
        or not server["cuda_home"].startswith("/")
    ):
        raise EngineError("cuda_home_must_be_an_absolute_linux_path_or_null")
    if not isinstance(server["vllm_version"], str) or not re.fullmatch(
        r"\d+\.\d+\.\d+", server["vllm_version"]
    ):
        raise EngineError("pinned_vllm_version_required")
    if not isinstance(server["cuda_visible_devices"], str) or not re.fullmatch(
        r"\d+", server["cuda_visible_devices"]
    ):
        raise EngineError("one_cuda_device_required")
    for key, low, high in [
        ("port", 1024, 65535),
        ("max_model_len", 1024, 262144),
        ("kv_cache_memory_bytes", 1, 128 * 1024**3),
        ("max_num_seqs", 1, 1024),
        ("max_num_batched_tokens", 1, 262144),
        ("cpu_threads", 1, 64),
        ("startup_timeout_seconds", 1, 7200),
        ("shutdown_grace_seconds", 1, 300),
    ]:
        number(server[key], low, high, integer=True)
    if server["max_num_batched_tokens"] > server["max_model_len"]:
        raise EngineError("prefill_budget_exceeds_context")
    if server["max_num_batched_tokens"] < server["max_num_seqs"]:
        raise EngineError("batched_token_budget_below_sequence_capacity")
    monitor = profile["monitoring"]
    keys(
        monitor,
        {
            "sample_interval_seconds",
            "min_available_gib_before_start",
            "min_available_gib_while_running",
            "low_memory_samples_before_stop",
            "min_disk_free_gib",
        },
        {"low_memory_action"},
    )
    for key in monitor:
        if key != "low_memory_action":
            number(monitor[key], 1, 1024, integer=True)
    if monitor.get("low_memory_action", "stop") not in ("stop", "warn"):
        raise EngineError("invalid_low_memory_action")
    if (
        monitor["min_available_gib_while_running"]
        >= monitor["min_available_gib_before_start"]
    ):
        raise EngineError("invalid_memory_watermarks")
    return profile


def model_snapshot_path(profile: dict[str, Any], workspace: Path) -> Path:
    model = profile["model"]
    if "local_export" in model:
        return export_path(model, PROJECT_ROOT)
    repository_cache = "models--" + model["repository"].replace("/", "--")
    return (
        workspace / "cache/weights" / repository_cache / "snapshots" / model["revision"]
    )


def require_cached_model(profile: dict[str, Any], workspace: Path) -> dict[str, Any]:
    """Reject missing weight shards before allocating a GPU engine or starting its timer."""
    directory = model_snapshot_path(profile, workspace)
    local_export = (
        verify_export(profile["model"], PROJECT_ROOT)
        if "local_export" in profile["model"]
        else None
    )
    required = ["config.json", "tokenizer.json", "tokenizer_config.json"]
    # Gemma supplies additional EOS IDs here. The pinned Qwen 9B has no such file.
    if MODEL_PARSERS[profile["model"]["repository"]] == "gemma4":
        required.append("generation_config.json")
    if any(not (directory / name).is_file() for name in required):
        raise EngineError("model_cache_incomplete_run_download_first")
    tokenizer = read_json(directory / "tokenizer_config.json")
    if not isinstance(tokenizer, dict):
        raise EngineError("invalid_cached_tokenizer_config")
    if (
        not tokenizer.get("chat_template")
        and not (directory / "chat_template.jinja").is_file()
    ):
        raise EngineError("model_cache_missing_chat_template_run_download_first")
    index = directory / "model.safetensors.index.json"
    expected_bytes = None
    if index.is_file():
        metadata = read_json(index)
        if not isinstance(metadata, dict) or not isinstance(
            metadata.get("weight_map"), dict
        ):
            raise EngineError("invalid_model_weight_index")
        names = list(metadata["weight_map"].values())
        extra = metadata.get("metadata", {})
        if not isinstance(extra, dict):
            raise EngineError("invalid_model_weight_index")
        expected_bytes = extra.get("total_size")
    else:
        names = ["model.safetensors"]
    if not names or any(
        not isinstance(name, str) or Path(name).name != name for name in names
    ):
        raise EngineError("invalid_model_weight_index")
    names = set(names)
    shards = [directory / name for name in sorted(names)]
    if any(not path.is_file() or path.stat().st_size == 0 for path in shards):
        raise EngineError("model_cache_incomplete_run_download_first")
    actual_bytes = sum(path.stat().st_size for path in shards)
    if type(expected_bytes) is int and actual_bytes < expected_bytes:
        raise EngineError("model_cache_incomplete_run_download_first")
    return {
        "snapshot_path": str(directory),
        "weight_shards": sorted(names),
        "weight_file_bytes": actual_bytes,
        "expected_tensor_bytes": expected_bytes,
        "verification": "local_export_sha256_and_weight_file_presence"
        if local_export
        else "cached_file_presence_and_sizes_not_runtime_or_checksum_verification",
        **({"local_export": local_export} if local_export else {}),
    }


def launch_command(profile: dict[str, Any], workspace: Path) -> list[str]:
    model, server = profile["model"], profile["server"]
    command = [
        sys.executable,
        "-m",
        "vllm.entrypoints.openai.api_server",
        "--model",
        str(model_snapshot_path(profile, workspace)),
        "--revision",
        model["revision"],
        "--tokenizer-revision",
        model["revision"],
        "--served-model-name",
        model["served_name"],
        "--dtype",
        model["dtype"],
        "--host",
        server["host"],
        "--port",
        str(server["port"]),
        "--tensor-parallel-size",
        "1",
        "--generation-config",
        "vllm",
        "--reasoning-parser",
        server.get("reasoning_parser", "qwen3"),
        "--language-model-only",
        "--no-enable-prefix-caching",
        "--enable-chunked-prefill",
        "--download-dir",
        str(workspace / "cache" / "weights"),
    ]
    for key in [
        "max_model_len",
        "kv_cache_memory_bytes",
        "max_num_seqs",
        "max_num_batched_tokens",
        "gpu_memory_utilization",
    ]:
        command.extend(["--" + key.replace("_", "-"), str(server[key])])
    if server["enforce_eager"]:
        command.append("--enforce-eager")
    return command
