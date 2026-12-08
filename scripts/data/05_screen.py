#!/usr/bin/env python3
"""Step 5: run the translation input checks on every exported packet.

In:  data/nl_packets/theft/v1/manifest.json
Out: data/nl_packets/theft/v1/screening/ (packets.csv, summary.json)
"""

from _common import completed, finish, pool_dir, project, skip

from data_preparation.screening import main


def run() -> int:
    pool = pool_dir()
    if completed(pool / "screening/summary.json"):
        return skip("screen", str((pool / "screening").relative_to(project("."))))
    return main(["--pool-manifest", str(pool / "manifest.json")])


if __name__ == "__main__":
    finish(run())
