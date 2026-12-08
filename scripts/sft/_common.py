"""Shared setup for the SFT teacher-data step scripts in this folder.

The scripts read configs/sft/, take no required arguments and run the same way from
any working directory, on Linux and on Windows.
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

if sys.version_info < (3, 10):
    raise SystemExit("Python 3.10 or newer is required.")

# The runner reads and writes UTF-8 text; restart in UTF-8 mode when the platform
# default is different (for example Windows), as the original runs did with -X utf8.
if not sys.flags.utf8_mode:
    raise SystemExit(subprocess.call([sys.executable, "-X", "utf8", *sys.argv]))

sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
PLAN = PROJECT_ROOT / "configs/sft/plan.json"
PREPARE_CONFIGS = [PROJECT_ROOT / "configs/sft/prepare_zs.json",
                   PROJECT_ROOT / "configs/sft/prepare_fs.json"]


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def project(relative: str) -> Path:
    """A path from the configs, which are written relative to the project root."""
    return (PROJECT_ROOT / relative).resolve()


def data_root() -> Path:
    return project(read_json(PLAN)["data_root"])


def batches() -> list[dict]:
    """The rows of batches.csv: one per batch, in run order."""
    with (data_root() / "batches.csv").open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def batch_state(row: dict) -> str:
    """"done", "unfinished" (an interrupted run; the same command resumes it) or "new"."""
    summary = project(row["output_directory"]) / "summary.json"
    if not summary.is_file():
        return "unfinished" if summary.parent.exists() else "new"
    saved = read_json(summary)
    if saved.get("unfinished_packet_ids") or saved.get("not_run_packet_ids") \
            or saved.get("active_packet_ids"):
        return "unfinished"
    return "done"


def finish(code: int) -> None:
    raise SystemExit(code)
