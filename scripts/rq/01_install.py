#!/usr/bin/env python3
"""Step 1: create the pinned vLLM environment (vLLM 0.32.0, torch 2.13.0, CUDA 13.0).

In:  this Python (3.11-3.14), internet access to PyPI and download.pytorch.org
Out: work/serving/environments/vllm032/ with installation.json, installation.log and
     resolved-requirements.txt (compare it with configs/environments/vllm032.txt)
"""

from _common import ENV, PROFILES, PROJECT_ROOT, WORKSPACE, env_ready, finish, require_linux

import subprocess
import sys


def run() -> int:
    if env_ready():
        print(f"[install] already done: {ENV.relative_to(PROJECT_ROOT)}")
        return 0
    require_linux()
    if ENV.exists():
        print(f"{ENV} exists but is not a finished install; remove it and run again.")
        return 2
    return subprocess.call([sys.executable, "-X", "utf8", "-B", "-m", "spo_legal.serving", "install",
                            "--profile", str(PROFILES / "qwen35_9b.json"),
                            "--workspace", str(WORKSPACE)], cwd=PROJECT_ROOT)


if __name__ == "__main__":
    finish(run())
