"""Explicit checkpoint acquisition, private model serving, monitoring and connection export."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from spo_legal.serving.config import DEFAULT_PROFILE, DEFAULT_WORKSPACE, load_profile
from spo_legal.serving.connection import export_connection
from spo_legal.serving.download import download
from spo_legal.serving.environment import install
from spo_legal.serving.records import EngineError, linux_required
from spo_legal.serving.server import plan, serve, status, stop


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("plan", "install", "download", "serve"):
        command = commands.add_parser(name)
        command.add_argument(
            "--profile", "--config", type=Path, default=DEFAULT_PROFILE
        )
        command.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE)
        if name == "install":
            command.add_argument("--environment", type=Path)
        if name == "serve":
            command.add_argument("--run-dir", type=Path)
            command.add_argument(
                "--connection-output",
                type=Path,
                help="Fresh connection path, published on readiness; defaults to RUN/connection.json",
            )
    command = commands.add_parser("status")
    command.add_argument("--run-dir", type=Path, required=True)
    command.add_argument("--watch", action="store_true")
    command = commands.add_parser("stop")
    command.add_argument("--run-dir", type=Path, required=True)
    command = commands.add_parser("connection")
    command.add_argument("--run-dir", type=Path, required=True)
    command.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            print(
                json.dumps(plan(load_profile(args.profile), args.workspace), indent=2)
            )
            return 0
        linux_required()
        if args.command == "status":
            while True:
                result = status(args.run_dir)
                memory = (
                    (result.get("resources") or {})
                    .get("system_memory_bytes", {})
                    .get("MemAvailable")
                )
                gpu = (result.get("resources") or {}).get("gpu") or {}
                print(
                    json.dumps(
                        {
                            "status": result["status"],
                            "supervisor_alive": result["supervisor_alive"],
                            "engine_alive": result["engine_alive"],
                            "available_ram_gib": round(memory / 1024**3, 1)
                            if memory is not None
                            else None,
                            "failure_category": result.get("failure_category"),
                            "resource_pressure_category": result.get("resource_pressure_category"),
                            "resource_pressure_action": result.get("resource_pressure_action"),
                            "capacity": result.get("capacity"),
                            "connection_file": result.get("connection_file"),
                            "heartbeat_age_seconds": result["heartbeat_age_seconds"],
                            "requests_running": result["requests_running"],
                            "requests_waiting": result["requests_waiting"],
                            "kv_cache_usage_percent": result["kv_cache_usage_percent"],
                            "engine_output_tokens_per_second": result[
                                "engine_output_tokens_per_second"
                            ],
                            "preemptions_total": result["preemptions_total"],
                            "metrics_error": result["metrics_error"],
                            "device_gpu_utilization_percent": gpu.get(
                                "device_utilization_percent"
                            ),
                            "startup_seconds": result.get("startup_seconds"),
                            "last_readiness_category": result.get(
                                "last_readiness_category"
                            ),
                        }
                    ),
                    flush=True,
                )
                if not args.watch:
                    return 0
                time.sleep(5)
        elif args.command == "stop":
            stop(args.run_dir)
            print("Stop requested for the verified owned server.")
        elif args.command == "connection":
            print(export_connection(args.run_dir, args.output))
        else:
            profile = load_profile(args.profile)
            if args.command == "install":
                print(install(profile, args.workspace, args.environment))
            elif args.command == "download":
                print(download(profile, args.workspace))
            elif args.command == "serve":
                print(
                    serve(
                        profile,
                        args.workspace,
                        args.run_dir,
                        connection_output=args.connection_output,
                    )
                )
        return 0
    except KeyboardInterrupt:
        print(json.dumps({"status": "interrupted"}), file=sys.stderr)
        return 130
    except (EngineError, OSError, ValueError, TypeError, KeyError) as error:
        category = (
            str(error)
            if isinstance(error, EngineError)
            else "serving_" + type(error).__name__
        )
        print(json.dumps({"status": "failed", "category": category}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
