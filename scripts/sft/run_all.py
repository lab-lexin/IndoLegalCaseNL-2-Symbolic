#!/usr/bin/env python3
"""Run the SFT teacher data steps in order: plan, generate (paid model calls), prepare.

Finished steps and batches are skipped, so running it again continues where it stopped.
With our published teacher outputs in data/sft/theft/silver_generation/, step 2 finds
every batch done and makes no calls.
"""

import runpy
from pathlib import Path

from _common import finish

STEPS = ["01_plan_batches.py", "02_generate.py", "03_prepare.py"]


def run() -> int:
    here = Path(__file__).resolve().parent
    for name in STEPS:
        print(f"== {name}", flush=True)
        code = runpy.run_path(str(here / name), run_name="step")["run"]()
        if code:
            print(f"Stopped at {name} (exit code {code}).")
            return code
    print("SFT teacher data complete.")
    return 0


if __name__ == "__main__":
    finish(run())
