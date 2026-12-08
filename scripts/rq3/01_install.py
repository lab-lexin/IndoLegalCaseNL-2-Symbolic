#!/usr/bin/env python3
"""Step 1: create the fine-tuning environment (Unsloth 2026.11.4) on top of the vLLM one.

In:  work/serving/environments/vllm032 (scripts/rq/01_install.py), which supplies torch
     2.13.0+cu130; configs/environments/unsloth-constraints.txt
Out: work/training/unsloth-environment/ (compare `pip freeze --all` with
     configs/environments/unsloth.txt)

The environment reads the vLLM environment's packages through a .pth file, so torch
is installed once; it adds Unsloth and its pinned training libraries.
"""

import subprocess
import sys

from _common import (PROJECT_ROOT, SERVING_ENV, TRAINING_ENV, TRAINING_PYTHON, all_done, finish,
                     relative, require_linux)


def run() -> int:
    if TRAINING_PYTHON.is_file():
        print(f"[install] already done: {relative(TRAINING_ENV)}")
        return 0
    if all_done():
        print("[install] not needed: every config's test run is finished")
        return 0
    require_linux()
    if not (SERVING_ENV / "bin/python").is_file():
        print("The vLLM environment is missing: run scripts/rq/01_install.py first.")
        return 2
    version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    serving_site = SERVING_ENV / f"lib/{version}/site-packages"
    if not serving_site.is_dir():
        print(f"Start this with the Python that made the vLLM environment ({serving_site} not found).")
        return 2
    code = subprocess.call([sys.executable, "-m", "venv", str(TRAINING_ENV)])
    if code:
        return code
    (TRAINING_ENV / f"lib/{version}/site-packages/serving-runtime.pth").write_text(
        str(serving_site) + "\n", encoding="utf-8")
    return subprocess.call([str(TRAINING_PYTHON), "-m", "pip", "install",
                            "-c", str(PROJECT_ROOT / "configs/environments/unsloth-constraints.txt"),
                            "unsloth==2026.11.4"], cwd=PROJECT_ROOT)


if __name__ == "__main__":
    finish(run())
