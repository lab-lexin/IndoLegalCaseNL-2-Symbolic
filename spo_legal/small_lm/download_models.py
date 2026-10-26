"""Cache pinned comparison checkpoints without loading a model or taking the serve lock."""

from __future__ import annotations

import argparse
import contextlib
import logging
import math
import os
import re
import shutil
import signal
import sys
import threading
import time
from pathlib import Path, PurePosixPath

from .inference.download import _ProgressLog
from .inference.records import (
    EngineError,
    RunLock,
    identity,
    linux_required,
    new_id,
    owned_identity,
    read_json,
    utc_now,
    write_json,
)

DEFAULT_MANIFEST = Path(__file__).with_name("checkpoints.json")
DEFAULT_WORKSPACE = Path(__file__).parent / "inference" / "work"
GIB = 1024**3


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


def download_models(models: list[dict], workspace: Path, reserve_gib: float) -> Path:
    """Download one checkpoint at a time; reruns reuse the Hub's cache and partial-file handling."""
    linux_required()
    workspace = workspace.resolve()
    workspace.mkdir(parents=True, exist_ok=True, mode=0o700)
    root = workspace / "downloads/model_queue"
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    with RunLock(root / "queue.lock"):
        directory = root / new_id()
        directory.mkdir(mode=0o700)
        write_json(
            directory / "checkpoints.json", {"format_version": 1, "models": models}
        )
        record = {
            "kind": "spo_checkpoint_download_queue_v1",
            "status": "preparing",
            "started_at": utc_now(),
            "process": identity(os.getpid()),
            "gpu_model_started": False,
            "disk_reserve_gib": reserve_gib,
            "models": [
                {
                    "id": model["id"],
                    "repository": model["repository"],
                    "revision": model["revision"],
                    "status": "pending",
                }
                for model in models
            ],
        }
        write_json(root / "latest.json", {"run_id": directory.name})
        state_lock = threading.RLock()
        stop_monitor = threading.Event()
        monitoring_errors = []
        current = None

        def save():
            record["heartbeat_at"] = utc_now()
            write_json(directory / "queue.json", record)

        def report():
            with state_lock:
                if current is None:
                    message = record["status"]
                    if record.get("waiting_for"):
                        message += " | " + ", ".join(record["waiting_for"])
                else:
                    model, row, started = current
                    row["progress"] = weight_progress(workspace, model)
                    row["elapsed_seconds"] = round(time.monotonic() - started, 1)
                    progress = row["progress"]
                    observed, total = (
                        progress["observed_weight_bytes"],
                        progress["total_weight_bytes"],
                    )
                    message = (
                        f"{row['id']} | {row['status']} | weights {observed / 1e9:.2f}/{total / 1e9:.2f} GB "
                        f"({100 * observed / total:.1f}%) | elapsed {row['elapsed_seconds']:.0f}s"
                    )
                save()
                print(message, flush=True)

        def monitor():
            while not stop_monitor.wait(5):
                try:
                    report()
                except Exception as error:
                    monitoring_errors.append(type(error).__name__)
                    print(
                        "Download monitoring failed; inspect download.log.",
                        file=sys.stderr,
                        flush=True,
                    )
                    return

        print("Download records: " + str(directory), flush=True)
        save()
        worker = None
        try:
            # Keep the first Qwen download's bandwidth; this does not wait for a model server.
            while active := other_downloads(workspace):
                record.update(
                    status="waiting_for_existing_download", waiting_for=active
                )
                report()
                time.sleep(5)
            record.pop("waiting_for", None)
            remaining = sum(
                entry["bytes"]
                for model in models
                for entry in model["files"]
                if not cached_file(
                    snapshot_path(workspace, model) / entry["name"], entry["bytes"]
                )
            )
            record["additional_file_bytes_before_start"] = remaining
            if shutil.disk_usage(workspace).free < remaining + reserve_gib * GIB:
                raise EngineError("insufficient_disk_for_queue_and_reserve")
            # Hub environment settings must be applied before its first import.
            os.environ.update(
                CUDA_VISIBLE_DEVICES="",
                HF_HOME=str(workspace / "cache/huggingface"),
                HF_HUB_CACHE=str(workspace / "cache/weights"),
                HF_HUB_OFFLINE="0",
                HF_HUB_DISABLE_XET="1",
                HF_XET_HIGH_PERFORMANCE="0",
                HF_HUB_DOWNLOAD_TIMEOUT="60",
                HF_HUB_ETAG_TIMEOUT="30",
                HF_HUB_DISABLE_TELEMETRY="1",
                HF_HUB_DISABLE_PROGRESS_BARS="1",
                HF_HUB_DISABLE_UPDATE_CHECK="1",
            )
            from huggingface_hub import snapshot_download

            with (directory / "download.log").open("x", encoding="utf-8") as log:
                handler = logging.StreamHandler(log)
                handler.setFormatter(
                    logging.Formatter("%(asctime)s %(levelname)s %(message)s")
                )
                logger = logging.getLogger("huggingface_hub")
                logger.addHandler(handler)
                output = _ProgressLog(sys.stdout, log)
                try:
                    with (
                        contextlib.redirect_stdout(output),
                        contextlib.redirect_stderr(output),
                    ):
                        record["status"] = "downloading"
                        worker = threading.Thread(
                            target=monitor, name="checkpoint-progress", daemon=True
                        )
                        worker.start()
                        for model, row in zip(models, record["models"]):
                            if shutil.disk_usage(workspace).free < reserve_gib * GIB:
                                raise EngineError("disk_space_below_reserve")
                            with state_lock:
                                row.update(status="downloading", started_at=utc_now())
                                current = (model, row, time.monotonic())
                            report()
                            snapshot = snapshot_path(workspace, model)
                            if not all(
                                cached_file(snapshot / entry["name"], entry["bytes"])
                                for entry in model["files"]
                            ):
                                snapshot_download(
                                    repo_id=model["repository"],
                                    revision=model["revision"],
                                    cache_dir=str(workspace / "cache/weights"),
                                    allow_patterns=[
                                        entry["name"] for entry in model["files"]
                                    ],
                                    max_workers=2,
                                )
                            if not all(
                                cached_file(snapshot / entry["name"], entry["bytes"])
                                for entry in model["files"]
                            ):
                                raise EngineError(
                                    "downloaded_file_presence_or_size_mismatch"
                                )
                            if monitoring_errors:
                                raise EngineError(
                                    "download_progress_persistence_failed"
                                )
                            with state_lock:
                                row.update(
                                    status="downloaded_not_runtime_verified",
                                    finished_at=utc_now(),
                                    snapshot_path=str(snapshot),
                                )
                            report()
                        with state_lock:
                            current = None
                            record["status"] = "completed_not_runtime_verified"
                finally:
                    stop_monitor.set()
                    if worker is not None:
                        worker.join(timeout=10)
                    logger.removeHandler(handler)
        except BaseException as error:
            with state_lock:
                record.update(
                    status="interrupted"
                    if isinstance(error, KeyboardInterrupt)
                    else "failed",
                    failure_category=str(error)
                    if isinstance(error, EngineError)
                    else "download_" + type(error).__name__,
                )
                if current is not None:
                    current[1].update(status=record["status"], finished_at=utc_now())
            raise
        finally:
            stop_monitor.set()
            with state_lock:
                record["finished_at"] = utc_now()
                save()
        print(
            "All selected checkpoints cached; GPU loading and generation remain unverified.",
            flush=True,
        )
        return directory


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE)
    parser.add_argument(
        "--models", nargs="+", help="Checkpoint IDs; default is the manifest order"
    )
    parser.add_argument("--disk-reserve-gib", type=float, default=30)
    parser.add_argument(
        "--status",
        action="store_true",
        help="Print the latest queue status without downloading",
    )
    args = parser.parse_args(argv)
    previous_mask = os.umask(0o077)
    previous_handler = None
    try:
        if args.status:
            root = args.workspace.resolve() / "downloads/model_queue"
            latest = read_json(root / "latest.json")["run_id"]
            if not re.fullmatch(r"[A-Za-z0-9_]+", latest):
                raise EngineError("invalid_download_run_id")
            import json

            record = read_json(root / latest / "queue.json")
            record["process_alive"] = owned_identity(record["process"])
            print(json.dumps(record, indent=2))
            return 0
        linux_required()
        if not math.isfinite(args.disk_reserve_gib) or args.disk_reserve_gib < 0:
            raise EngineError("invalid_disk_reserve")
        models = load_checkpoints(args.manifest)
        if args.models:
            available = {model["id"]: model for model in models}
            if len(set(args.models)) != len(args.models) or any(
                name not in available for name in args.models
            ):
                raise EngineError("unknown_or_duplicate_checkpoint_id")
            models = [available[name] for name in args.models]

        def interrupted(*_):
            raise KeyboardInterrupt

        previous_handler = signal.signal(signal.SIGTERM, interrupted)
        download_models(models, args.workspace, args.disk_reserve_gib)
        return 0
    except KeyboardInterrupt:
        print(
            "Download queue interrupted; cached files and attempt records are retained.",
            file=sys.stderr,
        )
        return 130
    except (
        EngineError,
        OSError,
        ValueError,
        TypeError,
        KeyError,
        ImportError,
    ) as error:
        category = (
            str(error)
            if isinstance(error, EngineError)
            else "download_" + type(error).__name__
        )
        print("Download queue failed: " + category, file=sys.stderr)
        return 2
    finally:
        os.umask(previous_mask)
        if previous_handler is not None:
            signal.signal(signal.SIGTERM, previous_handler)


if __name__ == "__main__":
    raise SystemExit(main())
