"""Shared setup for the data-preparation step scripts in this folder.

Every step reads configs/data/pipeline.json, so the scripts take no arguments.
They run the same way from any working directory, on Linux and on Windows.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

if sys.version_info < (3, 10):
    raise SystemExit("Python 3.10 or newer is required.")

# The modules read and write UTF-8 text; restart in UTF-8 mode when the platform
# default is different (for example Windows), as the original runs did with -X utf8.
if not sys.flags.utf8_mode:
    raise SystemExit(subprocess.call([sys.executable, "-X", "utf8", *sys.argv]))

sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
PIPELINE = PROJECT_ROOT / "configs/data/pipeline.json"


def pipeline() -> dict:
    return json.loads(PIPELINE.read_text(encoding="utf-8"))


def project(relative: str) -> Path:
    """A path from the configs, which are written relative to the project root."""
    return (PROJECT_ROOT / relative).resolve()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def completed(path: Path) -> bool:
    """True when a step's own record says it finished."""
    return path.is_file() and read_json(path).get("status") in {"complete", "completed"}


def export_recipe() -> dict:
    return read_json(project(pipeline()["export"]))


def pool_dir() -> Path:
    recipe = export_recipe()
    return project(f"data/nl_packets/{recipe['collection']}/{recipe['dataset_id']}")


def audit_csv() -> Path:
    return project(pipeline()["audit"]["output_dir"]) / "xml_quality.csv"


def skip(step: str, reason: str) -> int:
    print(f"[{step}] already done: {reason}")
    return 0


def finish(code: int) -> None:
    raise SystemExit(code)
