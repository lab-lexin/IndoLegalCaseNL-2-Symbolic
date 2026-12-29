#!/usr/bin/env python3
"""Step 3: RQ2, six workflows on Qwen3.5-9B over test_100. GPU, about 57 hours.

    python scripts/rq/03_run_rq2.py          # all six workflows
    python scripts/rq/03_run_rq2.py a3       # only the named ones, each as its own run

In:  configs/rq2/plan.json (a0, a1, a2, a3, b1, c1), configs/serving/models/qwen35_9b.json,
     data/nl_packets/theft/v1/splits/test_100.csv
Out: runs/evaluation/rq2-test100-001_qwen35_9b_01 ... _06 (a0 ... c1, see
     configs/rq2/runs.json); the plan record in work/experiment_plans/rq2-test100-001/

The plan starts the model server, runs the six workflows one after another and stops
the server. If it stops, the same command resumes it. With our published runs in
runs/evaluation/ it reports them done and starts nothing.
"""

import sys

from _common import finish, run_conditions, run_plan


def run(names: list[str] | None = None) -> int:
    return run_conditions("rq2", names) if names else run_plan("rq2")


if __name__ == "__main__":
    finish(run(sys.argv[1:]))
