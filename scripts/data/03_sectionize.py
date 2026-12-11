#!/usr/bin/env python3
"""Step 3: check the Luna sectionizer outputs that the export reads.

Luna is run by a Codex session, not by this script; see 03_sectionize.md.
This step only reports whether every batch named in configs/data/theft_export.json
is present and finished, so that run_all.py can continue with the export.

In:  data_preparation/codex_luna_sectionizer/outputs/theft_001 ... theft_010
Out: nothing (a status report)
"""

import csv
from collections import Counter

from _common import export_recipe, finish, project


def run() -> int:
    missing, unfinished = [], []
    for name in export_recipe()["batch_dirs"]:
        batch = project(name)
        if not (batch / "batch.json").is_file() or not (batch / "cases.csv").is_file():
            missing.append(name)
            continue
        with (batch / "cases.csv").open(encoding="utf-8-sig", newline="") as stream:
            counts = Counter(row["status"] for row in csv.DictReader(stream))
        print(f"[sectionize] {name}: {dict(sorted(counts.items()))}")
        if counts["running"] or counts["not_run"]:
            unfinished.append(name)
    if missing or unfinished:
        for name in missing:
            print(f"[sectionize] missing: {name}")
        for name in unfinished:
            print(f"[sectionize] unfinished: {name}")
        print("[sectionize] Download the published Luna outputs, or run Luna; see scripts/data/03_sectionize.md.")
        return 1
    print("[sectionize] all batches present and finished")
    return 0


if __name__ == "__main__":
    finish(run())
