#!/usr/bin/env python3
"""Step 3: fine-tune Qwen3.5-9B with LoRA, 2 epochs (310 updates) per config. GPU.

In:  configs/rq3/training/<config>.json, the tokenized pairs (step 2)
Out: runs/training/qwen35_9b_final_<config>_v001/ (metrics.jsonl, eval_summary.jsonl,
     milestones.json, a checkpoint every 3 updates, status.json, ...)

If training stops, run the same command: it resumes from the last checkpoint (the
resume config is written to work/rq3/resume/, not to configs/). A config whose
validation and test runs are already finished is skipped.

    python scripts/rq3/03_train.py              # the four configs, one after another
    python scripts/rq3/03_train.py w1_fs        # only the named configs
"""

import subprocess
import sys

from _common import (GENERATED, PROJECT_ROOT, TRAINING_PYTHON, environment_for_training, finish,
                     read_json, recipe, relative, require_linux, selected, training_dir,
                     training_done, validation_done, write_json)


def run(argv: list[str] | None = None) -> int:
    for config in selected(argv or []):
        if training_done(config):
            print(f"[{config}] already trained: {relative(training_dir(config))}")
            continue
        if validation_done(config):
            print(f"[{config}] validation runs exist; training not needed for them")
            continue
        require_linux()
        if not TRAINING_PYTHON.is_file():
            print("The fine-tuning environment is missing: run scripts/rq3/01_install.py first.")
            return 2
        latest = training_dir(config) / "latest_checkpoint.json"
        config_file = recipe(config)
        if latest.is_file():
            resume = read_json(recipe(config))
            resume["run"]["resume_from_checkpoint"] = read_json(latest)["checkpoint"]
            config_file = write_json(GENERATED / f"resume/{config}.json", resume)
            print(f"== resume {config} from {resume['run']['resume_from_checkpoint']}", flush=True)
        elif training_dir(config).exists():
            print(f"{relative(training_dir(config))} exists without a checkpoint; move it away and run again.")
            return 2
        else:
            print(f"== train {config}", flush=True)
        code = subprocess.call([str(TRAINING_PYTHON), "-B", "-u", "-m", "training", "train",
                                "--config", relative(config_file)],
                               cwd=PROJECT_ROOT, env=environment_for_training())
        if code or not training_done(config):
            print(f"Stopped at {config} (exit code {code}). Run the same command to resume.")
            return code or 1
    return 0


if __name__ == "__main__":
    finish(run(sys.argv[1:]))
