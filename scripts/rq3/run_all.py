#!/usr/bin/env python3
"""Run the RQ3 steps in order for the four configs: install, profile, train, export,
validate and choose, test. Finished steps are skipped; the same command continues.

Needs the vLLM environment and the Qwen3.5-9B weights from scripts/rq/ (steps 1-2) and
the prepared pairs from scripts/sft/. With our published runs it only recomputes and
records the checkpoint choices.
"""

import runpy
from pathlib import Path

from _common import finish

STEPS = ["01_install.py", "02_profile.py", "03_train.py", "04_export.py",
         "05_validate.py", "06_test.py"]


def run() -> int:
    here = Path(__file__).resolve().parent
    for name in STEPS:
        print(f"== {name}", flush=True)
        code = runpy.run_path(str(here / name), run_name="step")["run"]()
        if code:
            print(f"Stopped at {name} (exit code {code}).")
            return code
    print("RQ3 complete.")
    return 0


if __name__ == "__main__":
    finish(run())
