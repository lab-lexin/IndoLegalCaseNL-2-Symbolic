#!/usr/bin/env python3
"""Step 6: split the screened packets into train, validation and test (80/10/10, seed 42).

In:  the pool, its screening and configs/data/splits.json
Out: data/nl_packets/theft/v1/splits/ (membership.csv, train.csv, validation.csv,
     test.csv, summary.json); packet files move into packets/<role>/
"""

from _common import audit_csv, completed, finish, pipeline, pool_dir, project, skip

from data_preparation.splits import main


def run() -> int:
    pool = pool_dir()
    if completed(pool / "splits/summary.json"):
        return skip("split", str((pool / "splits").relative_to(project("."))))
    return main([
        "--pool-manifest", str(pool / "manifest.json"),
        "--config", str(project(pipeline()["splits"])),
        "--audit", str(audit_csv()),
    ])


if __name__ == "__main__":
    finish(run())
