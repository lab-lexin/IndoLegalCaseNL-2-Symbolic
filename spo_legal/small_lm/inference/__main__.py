"""Command line for private Qwen serving and prepared-request inference."""

from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from .config import DEFAULT_PROFILE, DEFAULT_WORKSPACE, load_profile
from .download import download
from .environment import install
from .records import EngineError, linux_required, new_id, read_json
from .runner import display, run_requests
from .server import plan, serve, status, stop


def show_status(directory: Path) -> None:
    if (directory / "server.json").exists():
        result = status(directory)
        memory = result.get("resources", {}).get("system_memory_bytes", {})
        available = memory.get("MemAvailable")
        gpu = result.get("resources", {}).get("gpu") or {}
        ram = f"{available / 1024**3:.1f} GiB" if available is not None else "unknown"
        heartbeat_at = result.get("heartbeat_at")
        age = None
        if heartbeat_at:
            age = round(
                (
                    datetime.now(timezone.utc) - datetime.fromisoformat(heartbeat_at)
                ).total_seconds(),
                1,
            )
        resources = result.get("resources", {})
        metrics = resources.get("engine_metrics") or {}
        print(
            f"server {result['status']} | supervisor alive {result['supervisor_alive']} | "
            f"engine alive {result['engine_alive']}\n"
            f"available RAM {ram} | device GPU {gpu.get('device_utilization_percent')}% | "
            f"engine output {resources.get('engine_output_tokens_per_second')} tokens/s\n"
            f"requests running {metrics.get('vllm:num_requests_running')} | "
            f"waiting {metrics.get('vllm:num_requests_waiting')} | "
            f"heartbeat age {age}s | failure {result.get('failure_category')}",
            flush=True,
        )
    else:
        print(display(read_json(directory / "batch.json")), flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [
        ("plan", "Print configuration/command without installing or starting anything"),
        (
            "install",
            "Install pinned binary dependencies into a NEW private environment",
        ),
        (
            "serve",
            "Start and supervise one authenticated vLLM server in the foreground",
        ),
        (
            "download",
            "Download the pinned checkpoint into the private cache without loading a GPU model",
        ),
        (
            "infer",
            "Run a saved list of prepared chat requests, without translation logic",
        ),
    ]:
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
        command.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE)
        if name == "install":
            command.add_argument("--environment", type=Path)
        if name == "serve":
            command.add_argument("--run-dir", type=Path)
        if name == "infer":
            command.add_argument("--server-run", type=Path, required=True)
            command.add_argument("--requests", type=Path, required=True)
            command.add_argument("--run-dir", type=Path)
            command.add_argument("--resume", action="store_true")
            command.add_argument("--retry-incomplete", action="store_true")
    command = commands.add_parser(
        "status", help="Read live server or request-batch status"
    )
    command.add_argument("--run-dir", type=Path, required=True)
    command.add_argument("--watch", action="store_true")
    command.add_argument("--interval", type=float, default=5)
    command = commands.add_parser(
        "stop", help="Signal only the recorded, verified supervisor"
    )
    command.add_argument("--run-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    previous_handler = None
    try:
        if args.command == "plan":
            print(
                json.dumps(plan(load_profile(args.profile), args.workspace), indent=2)
            )
            return 0
        linux_required()
        if args.command == "status":
            if args.interval < 1:
                raise EngineError("status_interval_must_be_at_least_one_second")
            while True:
                show_status(args.run_dir)
                if not args.watch:
                    return 0
                time.sleep(args.interval)
        if args.command == "stop":
            stop(args.run_dir)
            print(
                "Stop requested for the verified owned server; inspect status for completion."
            )
            return 0
        profile = load_profile(args.profile)
        if args.command == "install":
            print(install(profile, args.workspace, args.environment))
        elif args.command == "download":
            print(download(profile, args.workspace))
        elif args.command == "serve":
            print(serve(profile, args.workspace, args.run_dir))
        else:
            if args.resume and args.run_dir is None:
                raise EngineError("resume_requires_explicit_run_directory")
            if args.retry_incomplete and not args.resume:
                raise EngineError("retry_incomplete_requires_resume")
            os.umask(0o077)

            def interrupted(*_):
                raise KeyboardInterrupt

            previous_handler = signal.signal(signal.SIGTERM, interrupted)
            directory = (
                args.run_dir or args.workspace / "requests" / new_id()
            ).resolve()
            print("Request artifacts: " + str(directory), flush=True)
            record = run_requests(
                profile,
                args.server_run,
                args.requests,
                directory,
                resume=args.resume,
                retry_incomplete=args.retry_incomplete,
            )
            return 0 if record["status"] == "completed" else 2
        return 0
    except KeyboardInterrupt:
        print(json.dumps({"status": "interrupted"}), file=sys.stderr)
        return 130
    except (EngineError, OSError, ValueError, TypeError, KeyError) as error:
        category = (
            str(error)
            if isinstance(error, EngineError)
            else "engine_" + type(error).__name__
        )
        print(json.dumps({"status": "failed", "category": category}), file=sys.stderr)
        return 2
    finally:
        if previous_handler is not None:
            signal.signal(signal.SIGTERM, previous_handler)


if __name__ == "__main__":
    raise SystemExit(main())
