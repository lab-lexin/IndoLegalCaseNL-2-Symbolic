#!/usr/bin/env python3
"""Step 3: turn the teacher outputs into training pairs. No model calls.

In:  configs/sft/prepare_zs.json and prepare_fs.json, configs/sft/plan.json and every
     batch in data/sft/theft/silver_generation/
Out: data/sft/theft/prepared/final_w0_{zs,fs}_v001/ (SR targets) and
     final_w1_{zs,fs}_v001/ (property-tree targets), each with train.jsonl,
     validation.jsonl, provenance.jsonl, exclusions.jsonl and manifest.json

Only clean cases become pairs (target_policy clean_only): completed, final SR valid,
no repairs or diagnostics. Every other case is listed in exclusions.jsonl with its
reason. Our data gives 1,236 train and 160 validation pairs per output.
"""

from _common import PREPARE_CONFIGS, finish, project, read_json

from training.prepare import prepare


def run() -> int:
    for config in PREPARE_CONFIGS:
        cfg = read_json(config)
        outputs = [project(cfg["output"])] + (
            [project(cfg["compiled_output"])] if cfg.get("compiled_output") else [])
        if all((out / "manifest.json").is_file() for out in outputs):
            print(f"[{config.name}] already done: {cfg['output']}")
            continue
        print(f"== {config.name}", flush=True)
        try:
            prepare(str(config))
        except (OSError, ValueError, KeyError) as error:
            print(f"Stopped at {config.name}: {error}")
            return 2
    return 0


if __name__ == "__main__":
    finish(run())
