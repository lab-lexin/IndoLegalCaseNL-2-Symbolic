#!/usr/bin/env python3
"""Step 7: choose the 100 validation and 100 test decisions used in the experiments.

In:  the split lists and configs/data/theft_holdouts.json (seed 42)
Out: data/nl_packets/theft/v1/splits/ validation_100.csv, test_100.csv and the two
     _remainder.csv lists; packet files move into selected/ and remainder/
A repeated run with the same config checks the saved lists and changes nothing.
"""

from _common import finish, pipeline, project

from data_preparation.holdouts import main


def run() -> int:
    return main(["--config", str(project(pipeline()["holdouts"]))])


if __name__ == "__main__":
    finish(run())
