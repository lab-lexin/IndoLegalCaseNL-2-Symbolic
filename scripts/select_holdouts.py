"""Apply a saved active-holdout selection recipe from the project checkout."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from data_preparation.holdouts import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
