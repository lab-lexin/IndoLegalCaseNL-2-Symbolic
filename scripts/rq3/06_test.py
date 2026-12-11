#!/usr/bin/env python3
"""Step 6: translate test_100 once, with the chosen checkpoint of each config. GPU.

In:  runs/training/qwen35_9b_final_<config>_v001/checkpoint_choice.json (step 5), the
     chosen export, data/nl_packets/theft/v1/splits/test_100.csv
Out: runs/evaluation/rq3-final-<config>-<tag>-test100-001_qwen35_9b_final_<config>_<tag>_01

Only the chosen checkpoint ever sees test_100. With our published test runs present it
reports them done.

    python scripts/rq3/06_test.py               # all four configs
    python scripts/rq3/06_test.py w0_zs         # only the named configs
"""

import sys

from _common import (choice_file, finish, plan, read_json, relative, require_linux, run_finished,
                     run_plan, selected, test_run, test_run_id)


def run(argv: list[str] | None = None) -> int:
    for config in selected(argv or []):
        if not choice_file(config).is_file():
            print(f"[{config}] no checkpoint chosen yet: run scripts/rq3/05_validate.py {config}")
            return 2
        tag = read_json(choice_file(config))["chosen"]
        if run_finished(test_run(config, tag)):
            print(f"[{config}] already done: {relative(test_run(config, tag))}")
            continue
        require_linux()
        code = run_plan(plan(config, "test100", [tag]), test_run_id(config, tag))
        if code or not run_finished(test_run(config, tag)):
            print(f"Stopped at {config} test (exit code {code}). Run the same command to resume.")
            return code or 1
    return 0


if __name__ == "__main__":
    finish(run(sys.argv[1:]))
