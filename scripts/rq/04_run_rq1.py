#!/usr/bin/env python3
"""Step 4: RQ1, a3 on Qwen3.5-4B, Gemma-4-E4B, Gemma-4-E2B and SEA-LION-4.5-E2B over test_100.
GPU, about 21 hours.

    python scripts/rq/04_run_rq1.py                 # all four models
    python scripts/rq/04_run_rq1.py gemma4_e2b      # only the named ones, each as its own run

In:  configs/rq1/plan.json, configs/serving/models/{qwen35_4b,gemma4_e4b,gemma4_e2b,sea_lion45_e2b}.json
Out: runs/evaluation/rq1-test100-001_<model>_01 (see configs/rq1/runs.json). The
     Qwen3.5-9B a3 result is RQ2's a3 run.

One model server at a time; the same command resumes after an interruption. With our
published runs in runs/evaluation/ it reports them done and starts nothing.
"""

import sys

from _common import finish, run_conditions, run_plan


def run(names: list[str] | None = None) -> int:
    return run_conditions("rq1", names) if names else run_plan("rq1")


if __name__ == "__main__":
    finish(run(sys.argv[1:]))
