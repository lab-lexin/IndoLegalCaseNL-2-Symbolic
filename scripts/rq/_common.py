"""Shared setup for the RQ1/RQ2 translation step scripts in this folder.

vLLM runs on Linux with an NVIDIA GPU only. The scripts can be started with any
Python 3.11+; the model steps run inside the pinned vLLM environment that step 1
creates at work/serving/environments/vllm032.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    raise SystemExit("Python 3.11 or newer is required (vLLM 0.32 needs 3.11-3.14).")
if not sys.flags.utf8_mode:
    raise SystemExit(subprocess.call([sys.executable, "-X", "utf8", *sys.argv]))

sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
WORKSPACE = PROJECT_ROOT / "work/serving"
ENV = WORKSPACE / "environments/vllm032"
ENV_PYTHON = ENV / "bin/python"
PROFILES = PROJECT_ROOT / "configs/serving/models"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def require_linux() -> None:
    if not sys.platform.startswith("linux"):
        raise SystemExit("This step needs Linux with an NVIDIA GPU (vLLM).")


def env_ready() -> bool:
    record = ENV / "installation.json"
    return ENV_PYTHON.is_file() and record.is_file() and \
        read_json(record).get("status") == "installed_not_runtime_verified"


def run_finished(folder: Path) -> bool:
    """A translation run whose every case reached an end (failed cases count)."""
    summary = folder / "summary.json"
    if not summary.is_file():
        return False
    saved = read_json(summary)
    return (saved.get("status") in ("completed", "failed")
            and not saved.get("unfinished_packet_ids")
            and not saved.get("active_packet_ids")
            and not saved.get("not_run_packet_ids"))


def run_plan(question: str) -> int:
    """Run configs/<question>/plan.json under its fixed run ID, unless already done."""
    runs = read_json(PROJECT_ROOT / f"configs/{question}/runs.json")
    conditions = {name: item for name, item in runs["conditions"].items() if "fresh" in item}
    for kind in ("published", "fresh"):
        if all(run_finished(PROJECT_ROOT / item[kind]) for item in conditions.values()):
            print(f"[{question}] already done ({kind} runs):")
            for name, item in conditions.items():
                print(f"  {name}: {item[kind]}")
            return 0
    require_linux()
    if not env_ready():
        print("The vLLM environment is missing: run scripts/rq/01_install.py first.")
        return 2
    command = [str(ENV_PYTHON), "-X", "utf8", "-B", str(PROJECT_ROOT / "scripts/run_experiment_plan.py"),
               "--config", f"configs/{question}/plan.json", "--run-id", runs["run_id"],
               "--progress", "plain"]
    print("Running: " + " ".join(command[3:]), flush=True)
    return subprocess.call(command, cwd=PROJECT_ROOT)


def finish(code: int) -> None:
    raise SystemExit(code)
