"""Supervise owned model endpoints independently of research execution."""

from __future__ import annotations

import hashlib
import importlib.metadata
import os
import platform
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from spo_legal.serving.config import launch_command, require_cached_model
from spo_legal.serving.connection import export_connection
from spo_legal.serving.local_endpoint import OwnedEndpoint
from spo_legal.serving.records import (
    EngineError,
    RunLock,
    append_json,
    fingerprint,
    identity,
    linux_required,
    new_id,
    owned_identity,
    read_json,
    stop_owned,
    utc_now,
    write_json,
)
from spo_legal.serving.resources import (
    GIB,
    metric_summary,
    pressure,
    pressure_requires_stop,
    snapshot,
)


def plan(profile: dict, workspace: Path) -> dict:
    return {
        "profile": profile,
        "profile_sha256": fingerprint(profile),
        "command": launch_command(profile, workspace.resolve()),
        "base_url": "http://127.0.0.1:" + str(profile["server"]["port"]) + "/v1",
        "authentication": "per_launch_key_in_private_workspace_credentials_file",
        "weights_downloaded": False,
        "model_started": False,
    }


def environment(workspace: Path, profile: dict) -> tuple[dict, dict]:
    values = {
        "CUDA_VISIBLE_DEVICES": profile["server"]["cuda_visible_devices"],
        "TOKENIZERS_PARALLELISM": "false",
        "HF_ENABLE_PARALLEL_LOADING": "false",
        "HF_HOME": str(workspace / "cache" / "huggingface"),
        "HF_HUB_CACHE": str(workspace / "cache" / "weights"),
        "HF_HUB_OFFLINE": "1",
        "VLLM_CACHE_ROOT": str(workspace / "cache" / "vllm"),
        "TRITON_CACHE_DIR": str(workspace / "cache" / "triton"),
        "TORCHINDUCTOR_CACHE_DIR": str(workspace / "cache" / "torchinductor"),
        "TORCH_HOME": str(workspace / "cache" / "torch"),
        "VLLM_NO_USAGE_STATS": "1",
        "HF_HUB_DISABLE_TELEMETRY": "1",
        "DO_NOT_TRACK": "1",
        "HF_XET_HIGH_PERFORMANCE": "0",
        "MAX_JOBS": "2",
        "NVCC_THREADS": "1",
    }
    threads = str(profile["server"]["cpu_threads"])
    # Explicitly selecting a venv's Python does not activate its bin directory.
    binary_paths = [str(Path(sys.executable).parent)]
    cuda_home = profile["server"]["cuda_home"]
    if cuda_home is not None:
        cuda_bin = Path(cuda_home) / "bin"
        if not (cuda_bin / "ptxas").is_file() or not (cuda_bin / "nvcc").is_file():
            raise EngineError("configured_cuda_toolkit_missing")
        values.update(
            {
                "CUDA_HOME": cuda_home,
                "TRITON_PTXAS_PATH": str(cuda_bin / "ptxas"),
            }
        )
        binary_paths.append(str(cuda_bin))
    values["PATH"] = os.pathsep.join([*binary_paths, os.environ.get("PATH", "")])
    for name in [
        "OMP_NUM_THREADS",
        "MKL_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ]:
        values[name] = threads
    # Only this allowlist is persisted. Inherited tokens/SSH variables never are.
    inherited = {
        key: value for key, value in os.environ.items() if not key.startswith("VLLM_")
    }
    return {**inherited, **values}, values


def installed_versions() -> dict:
    versions = {}
    for name in ["vllm", "torch", "transformers", "triton", "flashinfer-python"]:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def private_directory(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    if path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077:
        raise EngineError("workspace_must_be_private_and_owned")


def terminate_child(child: subprocess.Popen, grace: int) -> None:
    """The group was created by this supervisor; never discover targets by name."""
    try:
        os.killpg(child.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        child.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        child.wait(timeout=10)


def preflight_server(profile: dict, workspace: Path, directory: Path,
                     record: dict, supervisor_log) -> dict:
    """Check the pinned model, runtime, resources and port before creating credentials."""
    supervisor_log.write(utc_now() + " preflight\n")
    record["model_cache"] = require_cached_model(profile, workspace)
    write_json(directory / "server.json", record)
    sample = snapshot(workspace, profile["server"]["cuda_visible_devices"])
    versions = installed_versions()
    write_json(
        directory / "preflight.json",
        {
            "resources": sample,
            "packages": versions,
            "platform": {
                "machine": platform.machine(),
                "python": platform.python_version(),
            },
        },
    )
    if versions["vllm"] is None:
        raise EngineError("vllm_not_installed_in_this_python_environment")
    if versions["vllm"].split("+")[0] != profile["server"]["vllm_version"]:
        raise EngineError("installed_vllm_does_not_match_profile")
    if sample["gpu"] is None:
        raise EngineError("nvidia_device_measurement_unavailable")
    category = pressure(sample, profile, starting=True)
    if category:
        raise EngineError(category)
    with socket.socket() as probe:
        try:
            # Match normal TCP server restart behavior: old TIME_WAIT
            # connections must not look like an active listener.
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind(("127.0.0.1", profile["server"]["port"]))
        except OSError as error:
            record["port_preflight_error"] = {
                "host": "127.0.0.1",
                "port": profile["server"]["port"],
                "errno": error.errno,
            }
            raise EngineError("configured_port_unavailable") from error
    return versions


def check_running_server(profile: dict, child, sample: dict, record: dict,
                         directory: Path, low_samples: int, previous_pressure):
    """Apply the existing resource policy and detect an exited engine."""
    category = pressure(sample, profile)
    should_stop = pressure_requires_stop(category, profile)
    low_samples = low_samples + 1 if should_stop else 0
    if category != previous_pressure:
        action = "stop_after_samples" if should_stop else "warn" if category else "clear"
        append_json(directory / "events.jsonl", {
            "at": utc_now(), "event": "resource_pressure",
            "category": category, "action": action,
        })
        print(f"resource pressure: {category or 'clear'} | action {action}", flush=True)
        previous_pressure = category
    if (
        low_samples
        >= profile["monitoring"]["low_memory_samples_before_stop"]
    ):
        raise EngineError(category or "resource_pressure")
    if child.poll() is not None:
        record["engine_exit_code"] = child.returncode
        raise EngineError("model_server_exited")
    return low_samples, category, should_stop


def read_engine_metrics(endpoint, sample: dict, previous_metrics):
    """Record one metrics sample and estimate output rate from consecutive counters."""
    try:
        sample["engine_metrics"] = endpoint.metrics()
        sample["metrics_error"] = None
        metrics_at = time.monotonic()
        metrics = sample["engine_metrics"]
        generated = metrics.get(
            "vllm:generation_tokens",
            metrics.get("vllm:generation_tokens_total"),
        )
        sample["engine_output_tokens_per_second"] = None
        if generated is not None:
            if previous_metrics is not None:
                old_time, old_count = previous_metrics
                sample["engine_output_tokens_per_second"] = round(
                    max(0, generated - old_count)
                    / max(metrics_at - old_time, 0.001),
                    2,
                )
            previous_metrics = (metrics_at, generated)
    except EngineError as error:
        previous_metrics = None
        sample.update(engine_metrics=None, metrics_error=str(error))
    return previous_metrics


def serve(
    profile: dict,
    workspace: Path,
    run_dir: Path | None = None,
    *,
    connection_output: Path | None = None,
) -> Path:
    """Run in the foreground and publish a connection only after model readiness."""
    linux_required()
    os.umask(0o077)
    workspace = workspace.resolve()
    private_directory(workspace)
    server_id = new_id()
    directory = (run_dir or workspace / "servers" / server_id).resolve()
    directory.mkdir(parents=True, exist_ok=False, mode=0o700)
    connection_path = (connection_output or directory / "connection.json").absolute()
    started = time.monotonic()
    stop_event = threading.Event()
    previous_handlers = {}
    child = None
    record = {
        "kind": "spo_inference_server_v1",
        "server_id": server_id,
        "started_at": utc_now(),
        "status": "preflight",
        "supervisor": identity(os.getpid()),
        "profile_sha256": fingerprint(profile),
        "failure_category": None,
        "connection_output": str(connection_path),
        "capacity": {
            name: profile["server"][name]
            for name in (
                "max_num_seqs",
                "max_model_len",
                "kv_cache_memory_bytes",
                "max_num_batched_tokens",
            )
        },
    }
    write_json(directory / "server.json", record)
    write_json(directory / "profile.json", profile)
    write_json(directory / "launch.json", plan(profile, workspace))
    # Each port has one lifetime owner. The existing workspace lock now serializes
    # model loading/downloads; release it only after readiness and connection export.
    locks = workspace / "locks"
    private_directory(locks)
    endpoint_lock = RunLock(locks / f"port-{profile['server']['port']}.lock")
    startup_lock = RunLock(workspace / "serve.lock")
    endpoint_locked = False
    startup_locked = False
    try:
        if connection_path.exists() or connection_path.is_symlink():
            raise EngineError("connection_output_already_exists")
        endpoint_lock.__enter__()
        endpoint_locked = True
        startup_lock.__enter__()
        startup_locked = True
        with (directory / "supervisor.log").open(
            "a", encoding="utf-8"
        ) as supervisor_log:
            versions = preflight_server(profile, workspace, directory, record, supervisor_log)
            credentials = workspace / "credentials"
            private_directory(credentials)
            key_file = credentials / (server_id + ".key")
            token = secrets.token_urlsafe(32)
            descriptor = os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                handle.write(token + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            endpoint_info = {
                "base_url": plan(profile, workspace)["base_url"],
                "model": profile["model"]["served_name"],
                "api_key_file": str(key_file),
                "server_id": server_id,
                "checkpoint": profile["model"],
            }
            write_json(directory / "endpoint.json", endpoint_info)
            child_env, safe_env = environment(workspace, profile)
            child_env["VLLM_API_KEY"] = token
            write_json(
                directory / "environment.json",
                {
                    "packages": versions,
                    "explicit_environment": safe_env,
                    "engine_source_sha256": {
                        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                        for path in sorted(Path(__file__).parent.glob("*.py"))
                    },
                    "authentication": "VLLM_API_KEY supplied privately, value omitted",
                },
            )
            for sig in (signal.SIGINT, signal.SIGTERM):
                previous_handlers[sig] = signal.signal(sig, lambda *_: stop_event.set())
            with (directory / "engine.log").open("xb") as engine_log:
                child = subprocess.Popen(
                    launch_command(profile, workspace),
                    env=child_env,
                    stdout=engine_log,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
                record.update(status="starting", engine=identity(child.pid))
                write_json(directory / "server.json", record)
                endpoint = OwnedEndpoint(directory)
                low_samples = 0
                previous_pressure = None
                last_print = 0.0
                previous_metrics = None
                while not stop_event.is_set():
                    sample = snapshot(
                        workspace, profile["server"]["cuda_visible_devices"], child.pid
                    )
                    low_samples, category, should_stop = check_running_server(
                        profile, child, sample, record, directory, low_samples, previous_pressure,
                    )
                    previous_pressure = category
                    if record["status"] == "starting":
                        try:
                            models = endpoint.json("/v1/models")
                            if not any(
                                item.get("id") == endpoint.model
                                for item in models.get("data", [])
                            ):
                                raise EngineError("served_model_identity_mismatch")
                        except EngineError as error:
                            record["last_readiness_category"] = str(error)
                            if (
                                time.monotonic() - started
                                > profile["server"]["startup_timeout_seconds"]
                            ):
                                raise EngineError(
                                    "server_startup_deadline_exceeded"
                                ) from error
                        else:
                            record.update(
                                status="ready",
                                ready_at=utc_now(),
                                startup_seconds=round(time.monotonic() - started, 3),
                                last_readiness_category=None,
                            )
                            write_json(directory / "server.json", record)
                            record["connection_file"] = str(
                                export_connection(directory, connection_path)
                            )
                            write_json(directory / "server.json", record)
                            startup_lock.__exit__()
                            startup_locked = False
                            append_json(
                                directory / "events.jsonl",
                                {
                                    "at": utc_now(),
                                    "event": "ready",
                                    "connection_file": record["connection_file"],
                                },
                            )
                            print(
                                f"ready | model {endpoint.model} | "
                                f"connection {record['connection_file']}",
                                flush=True,
                            )
                    if record["status"] == "ready":
                        previous_metrics = read_engine_metrics(endpoint, sample, previous_metrics)
                    append_json(directory / "resources.jsonl", sample)
                    record.update(
                        heartbeat_at=utc_now(),
                        resources=sample,
                        resource_pressure_category=category,
                        resource_pressure_action=(
                            "stop_after_samples" if should_stop else "warn" if category else None
                        ),
                    )
                    write_json(directory / "server.json", record)
                    if time.monotonic() - last_print >= 10:
                        summary = metric_summary(sample)
                        available = (
                            sample["system_memory_bytes"].get("MemAvailable", 0) / GIB
                        )
                        print(
                            f"{record['status']} | available RAM {available:.1f} GiB | "
                            f"running {summary['requests_running']} | "
                            f"waiting {summary['requests_waiting']} | "
                            f"output {sample.get('engine_output_tokens_per_second')} tokens/s | "
                            f"{directory}",
                            flush=True,
                        )
                        last_print = time.monotonic()
                    stop_event.wait(profile["monitoring"]["sample_interval_seconds"])
                record["status"] = "stopped"
    except BaseException as error:
        record.update(
            status="failed",
            failure_category=str(error)
            if isinstance(error, EngineError)
            else "supervisor_" + type(error).__name__,
        )
        raise
    finally:
        try:
            if child is not None:
                terminate_child(child, profile["server"]["shutdown_grace_seconds"])
        finally:
            for sig, handler in previous_handlers.items():
                signal.signal(sig, handler)
            record["finished_at"] = utc_now()
            try:
                write_json(directory / "server.json", record)
            finally:
                try:
                    if startup_locked:
                        startup_lock.__exit__()
                finally:
                    if endpoint_locked:
                        endpoint_lock.__exit__()
    return directory


def status(directory: Path) -> dict:
    record = read_json(directory / "server.json")
    heartbeat = record.get("heartbeat_at")
    heartbeat_age = None
    if heartbeat is not None:
        try:
            heartbeat_age = round(
                max(
                    0,
                    (
                        datetime.now(timezone.utc) - datetime.fromisoformat(heartbeat)
                    ).total_seconds(),
                ),
                1,
            )
        except (TypeError, ValueError):
            pass
    return {
        **record,
        "supervisor_alive": owned_identity(record.get("supervisor", {})),
        "engine_alive": owned_identity(record.get("engine", {})),
        "heartbeat_age_seconds": heartbeat_age,
        **metric_summary(record.get("resources") or {}),
    }


def stop(directory: Path) -> None:
    record = read_json(directory / "server.json")
    if record.get("kind") != "spo_inference_server_v1":
        raise EngineError("not_an_engine_server_record")
    if owned_identity(record.get("supervisor", {})):
        stop_owned(record["supervisor"])
    elif owned_identity(record.get("engine", {})):
        # A killed supervisor cannot run finally; still target only its recorded child.
        stop_owned(record["engine"])
    else:
        raise EngineError("no_verified_owned_server_process_remains")
