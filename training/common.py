"""Small, dependency-free configuration and artifact helpers."""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from spo_legal.representation.schema import read_json
from spo_legal.storage import atomic_json, atomic_write

ROOT = Path(__file__).resolve().parents[1]


class TrainingError(ValueError):
    """An actionable preparation/configuration failure before model execution."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise TrainingError(message)


def path(value: str | Path, root: Path = ROOT) -> Path:
    result = Path(value)
    return (result if result.is_absolute() else root / result).resolve()


def relative(value: Path) -> str:
    try:
        return value.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(value.resolve())


def sha256(value: Path) -> str:
    return hashlib.sha256(value.read_bytes()).hexdigest()


def fingerprint(value: object) -> str:
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def fresh_directory(directory: Path) -> None:
    require(not directory.exists(), f"Output already exists: {directory}")
    directory.mkdir(parents=True)


def write_json(directory: Path, name: str, value: object) -> None:
    atomic_json(directory / name, value)


def write_lines(directory: Path, name: str, rows: list[dict]) -> None:
    data = "".join(
        json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n" for row in rows
    )
    atomic_write(directory / name, data.encode("utf-8"))


def read_lines(file: Path) -> list[dict]:
    with file.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def read_csv(file: Path) -> list[dict]:
    with file.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def config(file: str | Path, allowed: set[str], required: set[str]) -> dict:
    value = read_json(path(file))
    require(isinstance(value, dict), "Configuration must be an object")
    require(
        not set(value) - allowed, f"Unknown config keys: {sorted(set(value) - allowed)}"
    )
    require(
        required <= set(value), f"Missing config keys: {sorted(required - set(value))}"
    )
    require(value.get("format_version") == 1, "Expected format_version: 1")
    return value


def verify_files(directory: Path, manifest: dict) -> None:
    require(
        manifest.get("status") == "ready", "Dataset is not ready; inspect its report"
    )
    for name, digest in manifest["files"].items():
        file = path(name, directory)
        require(
            file.is_relative_to(directory.resolve()),
            "Dataset file escapes its directory",
        )
        require(sha256(file) == digest, f"Dataset changed: {name}")
