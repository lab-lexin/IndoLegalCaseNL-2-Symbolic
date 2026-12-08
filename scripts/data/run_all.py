#!/usr/bin/env python3
"""Run the data preparation from the corpus to the held-out lists, in order.

Steps that are already done are skipped, so running it again continues where it
stopped. It stops at step 3 when the Luna outputs are missing.
"""

import runpy
from pathlib import Path

from _common import finish

STEPS = [
    "01_audit.py", "02_plan_batches.py", "03_sectionize.py",
    "04_export.py", "05_screen.py", "06_split.py", "07_holdouts.py",
]


def run() -> int:
    here = Path(__file__).resolve().parent
    for name in STEPS:
        print(f"== {name}", flush=True)
        code = runpy.run_path(str(here / name), run_name="step")["run"]()
        if code:
            print(f"Stopped at {name} (exit code {code}).")
            return code
    print("Data preparation complete.")
    return 0


if __name__ == "__main__":
    finish(run())
