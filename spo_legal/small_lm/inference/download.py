"""Download the pinned checkpoint separately from GPU startup, with visible progress."""

from __future__ import annotations

import contextlib
import os
import shutil
import sys
from pathlib import Path

from .config import require_cached_model
from .records import (
    EngineError,
    RunLock,
    identity,
    linux_required,
    new_id,
    utc_now,
    write_json,
)
from .resources import GIB
from .server import environment, private_directory


class _ProgressLog:
    """Keep the Hub client's progress visible in tmux and retain it on disk."""

    def __init__(self, terminal, log):
        self.terminal, self.log = terminal, log

    def write(self, text):
        self.terminal.write(text)
        self.log.write(text)
        self.flush()
        return len(text)

    def flush(self):
        self.terminal.flush()
        self.log.flush()

    def isatty(self):
        return False


def download(profile: dict, workspace: Path) -> Path:
    """Fetch complete files into the private cache; no model or CUDA runtime is loaded."""
    linux_required()
    os.umask(0o077)
    workspace = workspace.resolve()
    private_directory(workspace)
    with RunLock(workspace / "serve.lock"):
        if (
            shutil.disk_usage(workspace).free
            < profile["monitoring"]["min_disk_free_gib"] * GIB
        ):
            raise EngineError("disk_space_below_reserve")
        directory = workspace / "downloads" / new_id()
        directory.mkdir(parents=True, mode=0o700)
        _, explicit = environment(workspace, profile)
        explicit.update(
            CUDA_VISIBLE_DEVICES="",
            HF_HUB_OFFLINE="0",
            HF_HUB_DISABLE_XET="1",
            HF_HUB_DOWNLOAD_TIMEOUT="60",
            HF_HUB_ETAG_TIMEOUT="30",
            HF_HUB_DISABLE_UPDATE_CHECK="1",
        )
        record = {
            "kind": "spo_model_download_v1",
            "status": "downloading",
            "started_at": utc_now(),
            "process": identity(os.getpid()),
            "checkpoint": profile["model"],
            "explicit_environment": explicit,
            "transport": "huggingface_hub_http_xet_disabled",
            "max_workers": 2,
            "gpu_model_started": False,
        }
        write_json(directory / "download.json", record)
        print("Download records: " + str(directory), flush=True)
        previous = {key: os.environ.get(key) for key in explicit}
        os.environ.update(explicit)
        try:
            # Hub settings are read at import time. Do not import it above this point.
            from huggingface_hub import snapshot_download

            with (directory / "download.log").open("x", encoding="utf-8") as log:
                progress = _ProgressLog(sys.stderr, log)
                with (
                    contextlib.redirect_stdout(progress),
                    contextlib.redirect_stderr(progress),
                ):
                    snapshot_download(
                        repo_id=profile["model"]["repository"],
                        revision=profile["model"]["revision"],
                        cache_dir=str(workspace / "cache/weights"),
                        max_workers=2,
                    )
            record["model_cache"] = require_cached_model(profile, workspace)
            record["status"] = "downloaded_not_runtime_verified"
        except BaseException as error:
            record.update(
                status="interrupted"
                if isinstance(error, KeyboardInterrupt)
                else "failed",
                failure_category=str(error)
                if isinstance(error, EngineError)
                else "download_" + type(error).__name__,
            )
            if isinstance(error, (KeyboardInterrupt, EngineError)):
                raise
            raise EngineError(record["failure_category"]) from error
        finally:
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
            record["finished_at"] = utc_now()
            write_json(directory / "download.json", record)
        print("Checkpoint cached; GPU runtime has not been verified.", flush=True)
        return directory
