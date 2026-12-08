#!/usr/bin/env python3
"""Step 1: cut the train and validation splits into teacher batches. No model calls.

In:  configs/sft/plan.json and the split lists in data/nl_packets/theft/v1/splits/
Out: configs/sft/batches/<batch>.json, data/sft/theft/manifests/<batch>.csv and
     data/sft/theft/batches.csv. train_001 holds split rows 1-50, every later batch
     100 rows and train_018 the last 6; validation_all holds all 207 validation rows.
     Files that already exist must be identical, so running it again only checks them.
"""

from _common import PLAN, finish

from scripts.prepare_sft_dataset_creation import prepare


def run() -> int:
    try:
        prepare(PLAN)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Planning failed: {error}")
        return 2
    return 0


if __name__ == "__main__":
    finish(run())
