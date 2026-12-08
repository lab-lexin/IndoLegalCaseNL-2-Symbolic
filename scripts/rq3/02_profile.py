#!/usr/bin/env python3
"""Step 2: tokenize the training pairs and check their lengths. GPU not needed.

In:  configs/rq3/training/<config>.json, data/sft/theft/prepared/final_<w>_<prompt>_v001
     (scripts/sft/), the Qwen3.5-9B tokenizer in work/serving/cache/weights
Out: data/sft/theft/tokenized/qwen9b_final_<config>_v001/ (token counts per pair; a pair
     over the length ceiling stops training: overflow_policy error)

    python scripts/rq3/02_profile.py            # all four configs
    python scripts/rq3/02_profile.py w0_zs      # only the named configs
"""

import subprocess
import sys

from _common import (PROJECT_ROOT, TRAINING_PYTHON, finish, read_json, recipe, relative,
                     selected, tokenized_dir)


def run(argv: list[str] | None = None) -> int:
    for config in selected(argv or []):
        manifest = tokenized_dir(config) / "manifest.json"
        if manifest.is_file() and read_json(manifest).get("status") == "ready":
            print(f"[{config}] already profiled: {relative(tokenized_dir(config))}")
            continue
        if not TRAINING_PYTHON.is_file():
            print("The fine-tuning environment is missing: run scripts/rq3/01_install.py first.")
            return 2
        print(f"== profile {config}", flush=True)
        code = subprocess.call([str(TRAINING_PYTHON), "-B", "-m", "training", "profile",
                                "--config", relative(recipe(config))], cwd=PROJECT_ROOT)
        if code:
            return code
    return 0


if __name__ == "__main__":
    finish(run(sys.argv[1:]))
