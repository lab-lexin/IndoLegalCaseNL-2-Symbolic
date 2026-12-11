#!/usr/bin/env python3
"""Step 4: collect the finished Luna packets into one packet pool.

In:  the batches in configs/data/theft_export.json, the audit, the exclusion list
     configs/data/development_sources.csv
Out: data/nl_packets/theft/v1/ (packets/, manifest.json, index.csv, selection.csv,
     summary.json)
"""

from _common import completed, finish, pipeline, pool_dir, project, skip

from data_preparation.export import main


def run() -> int:
    output = pool_dir()
    if completed(output / "summary.json"):
        return skip("export", str(output.relative_to(project("."))))
    return main(["--config", str(project(pipeline()["export"]))])


if __name__ == "__main__":
    finish(run())
