"""Reconstruct, judge and score every condition, skipping what is already done.

  python scripts/eval/run_all.py [condition ...]

Without names: all 14 conditions, and the Chapter 4 report in runs/report/subq/. With condition
codes or prefixes (e.g. G2-a3): only those, scored into runs/report/selected/subq/.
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
    print("\n=== 03_score.py", flush=True)
    return subprocess.call([sys.executable, "-X", "utf8", str(PROJECT_ROOT / "scripts/eval/03_score.py"), *argv])


if __name__ == "__main__":
    finish(main(sys.argv[1:]))
