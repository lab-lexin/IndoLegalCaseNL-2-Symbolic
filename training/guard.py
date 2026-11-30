"""Linux training supervisor: reserve host RAM/disk and stop only its own worker.

The GB10 shares host and device memory. CUDA accounting alone is insufficient.
These are best-effort safeguards, not a system-wide memory quota.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path

from spo_legal.serving.records import RunLock
from training.common import ROOT, now, path, require, write_json
from training.formatting import training_config

GIB = 1024**3


def sample(directory: Path) -> dict:
    memory = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, value = line.split(":", 1)
        if key in {"MemTotal", "MemAvailable", "SwapTotal", "SwapFree"}:
            memory[key] = int(value.split()[0]) * 1024
    require("MemAvailable" in memory, "Host available-memory measurement unavailable")
    return {
        "at": now(),
        "memory_bytes": memory,
        "disk_free_bytes": shutil.disk_usage(directory).free,
    }


def preflight(cfg: dict) -> dict:
    """No model imports or GPU allocations; also usable as a standalone command."""
    require(sys.platform == "linux", "Training resource guards require Linux /proc")
    limits = cfg["resources"]
    workspace = path(limits["serving_workspace"])
    require(workspace.is_dir(), "Serving workspace must exist before training")
    output = path(cfg["run"]["output"])
    output.parent.mkdir(parents=True, exist_ok=True)
    current = sample(output.parent)
    require(
        current["memory_bytes"]["MemAvailable"]
        >= limits["min_available_gib_before_start"] * GIB,
        "Insufficient host RAM before training; stop other workloads first",
    )
    require(
        current["disk_free_bytes"] >= limits["min_disk_free_gib"] * GIB,
        "Insufficient checkpoint disk reserve",
    )
    return current


def configure_allocator(cfg: dict) -> dict:
    """Bound PyTorch CUDA allocations before loading weights (not CPU/native RAM)."""
    import torch

    require(
        os.environ.get("SPO_TRAINING_SUPERVISED") == str(os.getppid()),
        "Launch through python -m training train so the resource supervisor stays active",
    )
    current = preflight(cfg)
    limits = cfg["resources"]
    total = torch.cuda.get_device_properties(0).total_memory
    budget = min(
        total * limits["max_cuda_memory_fraction"],
        current["memory_bytes"]["MemAvailable"]
        - limits["min_available_gib_while_running"] * GIB,
    )
    require(budget > 0, "No safe CUDA allocation budget remains")
    fraction = min(budget / total, 1.0)
    torch.cuda.set_per_process_memory_fraction(fraction, 0)
    return {
        "cuda_allocator_budget_bytes": int(budget),
        "cuda_allocator_fraction": fraction,
        "preflight": current,
        "scope": "PyTorch CUDA allocator only; host watchdog is separate",
    }


def guarded_train(config_file: str) -> Path:
    cfg = training_config(config_file)
    initial = preflight(cfg)
    limits = cfg["resources"]
    workspace = path(limits["serving_workspace"])
    # Serving releases this lock after loading, so also probe its lifetime port locks.
    # Keeping the startup lock held prevents a new owned server/download from starting.
    with ExitStack() as stack:
        stack.enter_context(RunLock(workspace / "serve.lock"))
        for lock in sorted((workspace / "locks").glob("port-*.lock")):
            stack.enter_context(RunLock(lock))
        stack.enter_context(RunLock(workspace / "training.lock"))
        initial = preflight(cfg)
        directory = path("work/training/supervision") / (
            path(cfg["run"]["output"]).name + "_" + now().replace(":", "-")
        )
        directory.mkdir(parents=True, exist_ok=False)
        write_json(directory, "config.json", cfg)
        write_json(
            directory, "status.json", {"status": "starting", "preflight": initial}
        )
        environment = os.environ.copy()
        environment["SPO_TRAINING_SUPERVISED"] = str(os.getpid())
        command = [
            sys.executable,
            "-B",
            "-u",
            "-c",
            "import ctypes,os,signal,sys; "
            "parent=os.getppid(); "
            "libc=ctypes.CDLL(None,use_errno=True); "
            "result=libc.prctl(1,signal.SIGKILL,0,0,0); "
            "assert result == 0, 'Cannot arm Linux parent-death protection'; "
            "assert str(os.getppid()) == os.environ['SPO_TRAINING_SUPERVISED'], 'Supervisor exited'; "
            "from training.train import train; print(train(sys.argv[1]))",
            str(path(config_file)),
        ]
        child = None
        stop = {"requested": False, "force": False}
        previous = {}

        def request_stop(signum, frame):
            if stop["requested"]:
                stop["force"] = True
            stop["requested"] = True

        def send(sig):
            if child is not None and child.poll() is None:
                try:
                    os.killpg(child.pid, sig)
                except ProcessLookupError:
                    pass

        reason = None
        stop_at = None
        low_samples = 0
        try:
            for sig in (signal.SIGINT, signal.SIGTERM):
                previous[sig] = signal.signal(sig, request_stop)
            child = subprocess.Popen(
                command, cwd=ROOT, env=environment, start_new_session=True
            )
            write_json(
                directory,
                "status.json",
                {"status": "running", "worker_pid": child.pid, "updated_at": now()},
            )
            print(f"Training supervisor: {directory}", flush=True)
            with (directory / "resources.jsonl").open("a", encoding="utf-8") as log:
                while child.poll() is None:
                    try:
                        current = sample(path(cfg["run"]["output"]).parent)
                        log.write(json.dumps(current) + "\n")
                        log.flush()
                        available = current["memory_bytes"]["MemAvailable"]
                        low_samples = (
                            low_samples + 1
                            if available
                            < limits["min_available_gib_while_running"] * GIB
                            else 0
                        )
                        if available < limits["critical_available_gib"] * GIB:
                            reason = "critical_host_memory_reserve"
                            send(signal.SIGKILL)
                            break
                        if (
                            current["disk_free_bytes"]
                            < limits["min_disk_free_gib"] * GIB
                        ):
                            reason = reason or "checkpoint_disk_reserve"
                        elif low_samples >= limits["low_memory_samples_before_stop"]:
                            reason = reason or "host_memory_reserve"
                    except Exception as error:
                        reason = reason or "resource_measurement_failed"
                        write_json(
                            directory,
                            "measurement_error.json",
                            {"type": type(error).__name__, "message": str(error)},
                        )
                    if stop["force"]:
                        reason = reason or "second_interrupt"
                        send(signal.SIGKILL)
                        break
                    if (reason or stop["requested"]) and stop_at is None:
                        reason = reason or "user_interrupt"
                        stop_at = time.monotonic()
                        print(
                            f"Stopping owned training worker: {reason}; checkpoint save is best effort.",
                            flush=True,
                        )
                        send(signal.SIGINT)
                    if stop_at is not None:
                        elapsed = time.monotonic() - stop_at
                        if elapsed >= limits["stop_grace_seconds"] + 10:
                            send(signal.SIGKILL)
                            break
                        if elapsed >= limits["stop_grace_seconds"]:
                            send(signal.SIGTERM)
                    time.sleep(limits["sample_interval_seconds"])
            code = child.wait(timeout=15)
            write_json(
                directory,
                "status.json",
                {
                    "status": "stopped"
                    if reason
                    else ("completed" if code == 0 else "failed"),
                    "reason": reason,
                    "worker_exit_code": code,
                    "updated_at": now(),
                    "recovery": "Use the latest complete checkpoint. No automatic restart.",
                },
            )
            require(
                code == 0 and reason is None,
                f"Training stopped/failed ({reason or code}); inspect {directory}",
            )
        finally:
            if child is not None and child.poll() is None:
                send(signal.SIGKILL)
                child.wait(timeout=15)
            for sig, handler in previous.items():
                signal.signal(sig, handler)
    return path(cfg["run"]["output"])
