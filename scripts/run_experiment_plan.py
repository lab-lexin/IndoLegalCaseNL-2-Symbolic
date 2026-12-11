"""Check or execute sequential model groups using the ordinary experiment runner."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from spo_legal.execution.runners.plan import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
