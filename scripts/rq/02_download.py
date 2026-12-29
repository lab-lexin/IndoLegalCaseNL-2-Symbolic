#!/usr/bin/env python3
"""Step 2: download the five models at their pinned revisions (about 63 GB).

In:  configs/serving/models/*.json; HF_TOKEN in the environment if Hugging Face asks for
     a login (Gemma models often need their licence accepted first)
Out: work/serving/cache/weights/models--<org>--<name>/snapshots/<revision>/

    python scripts/rq/02_download.py               # all five
    python scripts/rq/02_download.py qwen35_9b      # only the named models
"""

import subprocess
import sys

from _common import ENV_PYTHON, PROFILES, PROJECT_ROOT, WORKSPACE, env_ready, finish, read_json, require_linux

from spo_legal.serving.config import model_snapshot_path

MODELS = ["qwen35_9b", "qwen35_4b", "gemma4_e4b", "gemma4_e2b", "sea_lion45_e2b"]


def run(names: list[str] | None = None) -> int:
    unknown = sorted(set(names or []) - set(MODELS))
    if unknown:
        print(f"Unknown model: {', '.join(unknown)}. Models: {', '.join(MODELS)}")
        return 2
    for name in names or MODELS:
        profile = PROFILES / f"{name}.json"
        snapshot = model_snapshot_path(read_json(profile), WORKSPACE)
        if (snapshot / "config.json").is_file():
            print(f"[{name}] already downloaded: {snapshot.relative_to(PROJECT_ROOT)}")
            continue
        require_linux()
        if not env_ready():
            print("The vLLM environment is missing: run scripts/rq/01_install.py first.")
            return 2
        print(f"== {name}", flush=True)
        code = subprocess.call([str(ENV_PYTHON), "-X", "utf8", "-B", "-m", "spo_legal.serving",
                                "download", "--profile", str(profile), "--workspace", str(WORKSPACE)],
                               cwd=PROJECT_ROOT)
        if code:
            print(f"Stopped at {name} (exit code {code}). Run the same command to retry.")
            return code
    return 0


if __name__ == "__main__":
    finish(run(sys.argv[1:]))
