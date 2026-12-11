#!/usr/bin/env python3
"""Step 2: run the teacher on every batch. THIS MAKES PAID MODEL CALLS.

In:  data/sft/theft/batches.csv, configs/sft/batches/<batch>.json and .env.local
     (OPENROUTER_API_KEY; see .env.example)
Out: data/sft/theft/silver_generation/<batch>/ (cases/cNNNN/<attempt>/, summary.json, ...)

Batches run one after another, four cases at a time inside a batch. A finished batch
is skipped; an interrupted one is resumed by the same command. Failed cases stay as
they are: step 3 keeps only clean targets.

    python scripts/sft/02_generate.py                 # every batch, in order
    python scripts/sft/02_generate.py train_007       # only the named batches
"""

import subprocess
import sys

from _common import PROJECT_ROOT, batch_state, batches, finish, project


def run(names: list[str] | None = None) -> int:
    rows = batches()
    known = {row["batch"] for row in rows}
    unknown = sorted(set(names or []) - known)
    if unknown:
        print(f"Unknown batch: {', '.join(unknown)}. Batches: {', '.join(sorted(known))}")
        return 2
    env_file = PROJECT_ROOT / ".env.local"
    for row in rows:
        if names and row["batch"] not in names:
            continue
        state = batch_state(row)
        if state == "done":
            print(f"[{row['batch']}] already done: {row['output_directory']}")
            continue
        if not env_file.is_file():
            print("Missing .env.local: copy .env.example and set OPENROUTER_API_KEY.")
            return 2
        print(f"== {row['batch']} ({row['cases']} cases, {state})", flush=True)
        code = subprocess.call([
            sys.executable, "-X", "utf8", "-B", str(PROJECT_ROOT / "scripts/run_experiment.py"),
            "--config", str(project(row["config"])), "--env-file", str(env_file),
            "--progress", "plain",
        ], cwd=PROJECT_ROOT)
        if code or batch_state(row) != "done":
            print(f"Stopped at {row['batch']} (exit code {code}). Run the same command to resume.")
            return code or 1
    return 0


if __name__ == "__main__":
    finish(run(sys.argv[1:]))
