"""Reconstruct, judge and score every condition, skipping what is already done.

  python scripts/eval/run_all.py [condition ...]

Steps 1 and 2 take condition codes or prefixes (e.g. Q9-a0); step 3 always scores all
13 conditions, so it runs only when no condition is named.
"""

from __future__ import annotations

import subprocess
import sys

from _common import PROJECT_ROOT, finish

STEPS = ("01_reconstruct.py", "02_judge.py")


def main(argv: list[str]) -> int:
    for step in STEPS:
        print(f"\n=== {step}", flush=True)
        code = subprocess.call([sys.executable, "-X", "utf8", str(PROJECT_ROOT / "scripts/eval" / step), *argv])
        if code != 0:
            print(f"{step} did not finish; fix that and run again.")
            return code
    if argv:
        return 0
    print("\n=== 03_score.py", flush=True)
    return subprocess.call([sys.executable, "-X", "utf8", str(PROJECT_ROOT / "scripts/eval/03_score.py")])


if __name__ == "__main__":
    finish(main(sys.argv[1:]))
