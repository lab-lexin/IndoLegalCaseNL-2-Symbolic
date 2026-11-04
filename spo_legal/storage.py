"""Shared artifact paths and atomic writes; local retries never resend model calls."""

from __future__ import annotations

import json
import os
import shutil
import time
from pathlib import Path
from uuid import uuid4


def storage_path(path: Path) -> Path:
    """Use absolute native paths, including Windows extended-length/UNC paths."""
    resolved = path.resolve()
    if os.name != "nt" or str(resolved).startswith("\\\\?\\"):
        return resolved
    text = str(resolved)
    return Path("\\\\?\\UNC\\" + text[2:] if text.startswith("\\\\") else "\\\\?\\" + text)


class ArtifactIOError(OSError):
    """Identify a failed artifact operation without retaining arbitrary error text."""

    def __init__(self, operation: str, path: Path, cause: OSError):
        super().__init__(cause.errno, "artifact_io_failure")
        self.details = {
            "operation": operation, "artifact": path.name,
            "path_tail": "/".join(path.parts[-5:]),
            "path_characters": len(str(path)),
            "exception_type": type(cause).__name__, "errno": cause.errno,
            "winerror": getattr(cause, "winerror", None),
        }


def atomic_write(path: Path, content: bytes) -> None:
    """Flush a short temporary file, then replace with bounded lock retries."""
    path = storage_path(path)
    temporary = path.with_name(".tmp-" + uuid4().hex[:12])
    operation = "create_temporary"
    try:
        with temporary.open("xb") as handle:
            operation = "write_and_flush"
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        operation = "replace"
        for attempt in range(4):
            try:
                os.replace(temporary, path)
                break
            except PermissionError:
                if attempt == 3:
                    raise
                time.sleep((0.05, 0.15, 0.3)[attempt])
    except OSError as error:
        raise ArtifactIOError(operation, path, error) from None
    finally:
        # Cleanup must not mask the original failure or a successful replacement.
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass


def atomic_json(path: Path, value: object, *, allow_nan: bool = False) -> None:
    content = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=allow_nan) + "\n"
    atomic_write(path, content.encode("utf-8"))


def preflight_storage(directory: Path) -> dict:
    """Exercise storage before paid work; retain free space as a snapshot, not a promise."""
    directory = storage_path(directory)
    probe = directory / (".probe-" + uuid4().hex[:8])
    try:
        atomic_write(probe, b"first")
        atomic_write(probe, b"replacement")
        if probe.read_bytes() != b"replacement":
            raise OSError("artifact_preflight_readback_failed")
        probe.unlink()
        return {"valid": True, "free_bytes": shutil.disk_usage(directory).free,
                "directory_characters": len(str(directory))}
    except OSError as error:
        if isinstance(error, ArtifactIOError):
            raise
        raise ArtifactIOError("preflight_read_or_remove", probe, error) from None
    finally:
        try:
            probe.unlink(missing_ok=True)
        except OSError:
            pass
