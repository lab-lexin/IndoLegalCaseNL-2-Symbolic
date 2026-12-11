#!/usr/bin/env python3
"""Run the RQ1/RQ2 translation steps in order: install, download, RQ2, RQ1.

Finished steps are skipped, so running it again continues where it stopped. With our
published runs in runs/evaluation/, steps 3 and 4 report them done; steps 1 and 2
still set up the environment and models unless they are already there.
"""

import runpy
from pathlib import Path

from _common import finish

STEPS = ["01_install.py", "02_download.py", "03_run_rq2.py", "04_run_rq1.py"]


def run() -> int:
    here = Path(__file__).resolve().parent
    for name in STEPS:
        print(f"== {name}", flush=True)
        code = runpy.run_path(str(here / name), run_name="step")["run"]()
        if code:
            print(f"Stopped at {name} (exit code {code}).")
            return code
    print("RQ1 and RQ2 translation runs complete.")
    return 0


if __name__ == "__main__":
    finish(run())
