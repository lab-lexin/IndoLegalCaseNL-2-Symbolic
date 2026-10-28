"""Durable serving records and verified ownership, without credentials in diagnostics."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import signal
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


class EngineError(Exception):
    """A stable, non-secret failure category suitable for saved status."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + uuid4().hex[:8]


def encode_json(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    ).encode("utf-8")


def fingerprint(value: object) -> str:
    return hashlib.sha256(encode_json(value)).hexdigest()


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise EngineError("unreadable_json_file") from error


def write_json(path: Path, value: object) -> None:
    """Keep the previous complete status until the new record is flushed to disk."""
    temporary = path.with_name(path.name + "." + uuid4().hex + ".tmp")
    try:
        with temporary.open("xb") as handle:
            handle.write(encode_json(value))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        if os.name == "posix":
            descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
    finally:
        temporary.unlink(missing_ok=True)


def append_json(path: Path, value: object) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(value, ensure_ascii=False, allow_nan=False) + "\n")
        handle.flush()


def linux_required() -> None:
    if platform.system() != "Linux":
        raise EngineError("execution_requires_linux_use_plan_on_other_hosts")


def identity(pid: int) -> dict:
    """Record process birth time so stale PID files cannot select another process."""
    proc = Path("/proc") / str(pid)
    try:
        fields = (proc / "stat").read_text().rsplit(")", 1)[1].split()
        return {
            "pid": pid,
            "uid": proc.stat().st_uid,
            "start_ticks": fields[19],
            "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
            "hostname": platform.node(),
        }
    except (OSError, IndexError) as error:
        raise EngineError("process_no_longer_exists") from error


def owned_identity(record: dict) -> bool:
    try:
        return record.get("uid") == os.getuid() and identity(record["pid"]) == record
    except (EngineError, KeyError, TypeError):
        return False


def stop_owned(record: dict) -> None:
    linux_required()
    pidfd = None
    try:
        if hasattr(os, "pidfd_open"):
            pidfd = os.pidfd_open(record["pid"])
        if not owned_identity(record):
            raise EngineError("refusing_to_signal_unverified_process")
        if pidfd is not None and hasattr(signal, "pidfd_send_signal"):
            signal.pidfd_send_signal(pidfd, signal.SIGTERM)
        else:
            os.kill(record["pid"], signal.SIGTERM)
    except OSError as error:
        raise EngineError("process_signal_failed") from error
    finally:
        if pidfd is not None:
            os.close(pidfd)


class RunLock:
    """Hold one kernel-managed lock for a batch or the model-serving workspace."""

    def __init__(self, path: Path):
        self.path = path
        self.handle = None

    def __enter__(self):
        import fcntl

        self.handle = self.path.open("a+")
        try:
            fcntl.flock(self.handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            self.handle.close()
            raise EngineError("another_process_holds_run_lock") from error
        return self

    def __exit__(self, *_):
        if self.handle is not None:
            self.handle.close()


def elapsed(started: float) -> float:
    return round(time.monotonic() - started, 3)
