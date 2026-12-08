#!/usr/bin/env python3
"""Step 4: merge the checkpoints at 0.5, 1, 1.5 and 2 epochs into full BF16 models. GPU.

In:  runs/training/qwen35_9b_final_<config>_v001 (milestones.json, checkpoints/)
Out: work/training/exports/qwen35_9b_final_<config>_<e05|e10|e15|e20>_merged_v001/
     (about 18 GB each), and a server profile per export in work/rq3/serving/ that pins
     the export by the hash of its export_manifest.json

    python scripts/rq3/04_export.py             # all four configs
    python scripts/rq3/04_export.py w0_fs       # only the named configs
"""

import subprocess
import sys

from _common import (CHECKPOINTS, PROJECT_ROOT, TRAINING_PYTHON, export_dir, export_done, finish,
                     read_json, relative, require_linux, selected, serving_profile, training_dir,
                     training_done, validation_done)


def run(argv: list[str] | None = None) -> int:
    for config in selected(argv or []):
        if validation_done(config):
            print(f"[{config}] validation runs exist; exports not needed for them")
            continue
        if not training_done(config):
            print(f"[{config}] not trained yet: run scripts/rq3/03_train.py {config}")
            return 2
        milestones = read_json(training_dir(config) / "milestones.json")["epochs_by_update"]
        for tag, epoch in CHECKPOINTS.items():
            if not export_done(config, tag):
                require_linux()
                step = next(update for update, value in milestones.items() if abs(value - epoch) < 1e-9)
                out = export_dir(config, tag)
                if out.exists():
                    print(f"{relative(out)} is an unfinished export; move it away and run again.")
                    return 2
                print(f"== export {config} {tag} (checkpoint-{step})", flush=True)
                code = subprocess.call([str(TRAINING_PYTHON), "-B", "-m", "training", "export",
                                        "--run", relative(training_dir(config)),
                                        "--checkpoint", relative(training_dir(config) / f"checkpoints/checkpoint-{step}"),
                                        "--output", relative(out), "--merge"], cwd=PROJECT_ROOT)
                if code:
                    return code
            print(f"[{config} {tag}] {relative(serving_profile(config, tag))}")
    return 0


if __name__ == "__main__":
    finish(run(sys.argv[1:]))
