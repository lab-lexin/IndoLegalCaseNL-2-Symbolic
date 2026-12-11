"""Serving resource measurements; unavailable values stay null."""

from __future__ import annotations

import csv
import math
import os
import shutil
import subprocess
from pathlib import Path

from spo_legal.serving.records import utc_now

GIB = 1024**3


def command(args: list[str]) -> dict:
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=5)
        return {"exit_code": result.returncode, "stdout": result.stdout.strip()}
    except (OSError, subprocess.TimeoutExpired):
        return {"exit_code": None, "stdout": ""}


def numeric(text: str):
    try:
        value = float(text.strip())
        return value if math.isfinite(value) else None
    except ValueError:
        return None


def process_group_rss(group_id: int | None) -> int | None:
    if group_id is None:
        return None
    total, found = 0, False
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            fields = (proc / "stat").read_text().rsplit(")", 1)[1].split()
            if int(fields[2]) == group_id and proc.stat().st_uid == os.getuid():
                total += int(fields[21]) * os.sysconf("SC_PAGE_SIZE")
                found = True
        except (OSError, ValueError, IndexError):
            continue
    return total if found else None


def snapshot(workspace: Path, device: str, group_id: int | None = None) -> dict:
    memory, swap = {}, {}
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            name, value = line.split(":", 1)
            if name in {"MemTotal", "MemAvailable", "SwapTotal", "SwapFree"}:
                memory[name] = int(value.split()[0]) * 1024
        for line in Path("/proc/vmstat").read_text().splitlines():
            name, value = line.split()
            if name in {"pswpin", "pswpout"}:
                swap[name] = int(value)
    except OSError:
        pass
    gpu = None
    result = command(
        [
            "nvidia-smi",
            "-i",
            device,
            "--query-gpu=index,name,driver_version,utilization.gpu,temperature.gpu,memory.used,memory.total",
            "--format=csv,noheader,nounits",
        ]
    )
    if result["exit_code"] == 0:
        rows = list(csv.reader(result["stdout"].splitlines()))
        if len(rows) == 1 and len(rows[0]) == 7:
            values = [value.strip() for value in rows[0]]
            gpu = dict(zip(["index", "name", "driver_version"], values[:3]))
            gpu.update(
                dict(
                    zip(
                        [
                            "device_utilization_percent",
                            "temperature_celsius",
                            "device_memory_used_mib",
                            "device_memory_total_mib",
                        ],
                        [numeric(value) for value in values[3:]],
                    )
                )
            )
    return {
        "at": utc_now(),
        "system_memory_bytes": memory,
        "swap_page_counters": swap,
        "disk_free_bytes": shutil.disk_usage(workspace).free,
        "gpu": gpu,
        "owned_process_group_rss_bytes": process_group_rss(group_id),
    }


def pressure(sample: dict, profile: dict, *, starting: bool = False) -> str | None:
    limits = profile["monitoring"]
    # A warning-only RAM policy must not hide simultaneous disk pressure.
    if sample["disk_free_bytes"] < limits["min_disk_free_gib"] * GIB:
        return "disk_space_below_reserve"
    available = sample["system_memory_bytes"].get("MemAvailable")
    if available is None:
        return "system_memory_measurement_unavailable"
    key = (
        "min_available_gib_before_start"
        if starting
        else "min_available_gib_while_running"
    )
    if available < limits[key] * GIB:
        return "system_memory_below_reserve"
    return None


def pressure_requires_stop(category: str | None, profile: dict) -> bool:
    """Allow warning-only low RAM without disabling disk or measurement safeguards."""
    if category is None:
        return False
    return not (
        category == "system_memory_below_reserve"
        and profile["monitoring"].get("low_memory_action", "stop") == "warn"
    )


def parse_metrics(text: str) -> dict:
    wanted = {
        "vllm:num_requests_running",
        "vllm:num_requests_waiting",
        "vllm:kv_cache_usage_perc",
        "vllm:generation_tokens",
        "vllm:generation_tokens_total",
        "vllm:prompt_tokens",
        "vllm:prompt_tokens_total",
        "vllm:num_preemptions_total",
    }
    values = {}
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        parts = line.rsplit(None, 1)
        if len(parts) != 2:
            continue
        name = parts[0].split("{", 1)[0]
        if name in wanted:
            value = numeric(parts[1])
            if value is not None:
                values[name] = values.get(name, 0) + value
    return values


def metric_summary(sample: dict) -> dict:
    """Expose queue/cache measurements, retaining null when a metric is unavailable."""
    metrics = sample.get("engine_metrics") or {}
    cache = metrics.get("vllm:kv_cache_usage_perc")
    return {
        "requests_running": metrics.get("vllm:num_requests_running"),
        "requests_waiting": metrics.get("vllm:num_requests_waiting"),
        # Despite its name, the native gauge is a fraction: 1 means 100 percent.
        "kv_cache_usage_percent": round(cache * 100, 2) if cache is not None else None,
        "engine_output_tokens_per_second": sample.get(
            "engine_output_tokens_per_second"
        ),
        "preemptions_total": metrics.get("vllm:num_preemptions_total"),
        "metrics_error": sample.get("metrics_error"),
    }
