"""Terminal workflow results shared by runners and reports."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class RunResult:
    """The saved case directory, exit status and available usage/failure details."""

    status: str
    output_dir: Path
    exit_code: int
    failure_category: str | None = None
    failure_hint: str | None = None
    outcome: str | None = None  # translation_report.outcome (checks/outcome.py)
    usage: dict[str, Any] | None = None


@dataclass(frozen=True)
class BatchResult:
    """A saved batch record and its execution outcome."""

    status: str
    output_dir: Path
    exit_code: int
    summary: dict[str, Any] | None
