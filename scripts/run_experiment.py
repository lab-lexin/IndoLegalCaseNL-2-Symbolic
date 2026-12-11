"""Run a configured experiment or watch its saved progress from this checkout."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from spo_legal.execution.experiment import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
