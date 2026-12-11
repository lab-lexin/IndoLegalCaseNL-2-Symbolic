#!/usr/bin/env python3
"""Step 5: translate validation_100 with the four checkpoints, then choose one. GPU.

In:  the four exports of each config (step 4), configs/rq3/translate/<config>.json,
     data/nl_packets/theft/v1/splits/validation_100.csv
Out: runs/evaluation/rq3-final-<config>-val100-001_qwen35_9b_final_<config>_<tag>_01
     (four runs per config) and runs/training/qwen35_9b_final_<config>_v001/checkpoint_choice.json

The choice, fixed on 2 December before any result: the fewest broken SRs (cases without
a valid final SR) on validation_100; on a tie, the earlier checkpoint. No judge and no
loss. With our published validation runs present, it only recomputes the choice.

    python scripts/rq3/05_validate.py           # all four configs
    python scripts/rq3/05_validate.py w1_zs     # only the named configs
"""

import sys

from _common import (CHECKPOINTS, choice_file, choose, finish, plan, relative, require_linux,
                     run_plan, selected, started_tests, validation_done, validation_run_id, write_json)


def run(argv: list[str] | None = None) -> int:
    for config in selected(argv or []):
        if not validation_done(config):
            require_linux()
            code = run_plan(plan(config, "val100", list(CHECKPOINTS)), validation_run_id(config))
            if code or not validation_done(config):
                print(f"Stopped at {config} validation (exit code {code}). Run the same command to resume.")
                return code or 1
        record = choose(config)
        started = started_tests(config)
        if started and started != [record["chosen"]]:
            print(f"[{config}] test100 was run with {started}, but the rule now chooses "
                  f"{record['chosen']}; not changing the choice.")
            return 1
        write_json(choice_file(config), record)
        summary = ", ".join(f"{tag} {item['sr']} SR/{item['broken']} broken"
                            for tag, item in record["checkpoints"].items())
        print(f"[{config}] {summary} -> chosen {record['chosen']} ({relative(choice_file(config))})")
    return 0


if __name__ == "__main__":
    finish(run(sys.argv[1:]))
