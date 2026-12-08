#!/usr/bin/env python3
"""Step 2: plan the Luna batches from the audit, grouped by offence label.

In:  the audit's xml_quality.csv
Out: data_preparation/codex_luna_sectionizer/batches/corpus/
     (manifest.json; 01_theft/theft_001..010.csv, 02_other_known/, 03_unclassified/)
"""

from _common import audit_csv, finish, pipeline, project, skip

from data_preparation.collection import main


def run() -> int:
    settings = pipeline()["batch_plan"]
    output = project(settings["output_dir"])
    if (output / "manifest.json").is_file():
        return skip("plan batches", str(output.relative_to(project("."))))
    return main([
        "--audit", str(audit_csv()),
        "--output-dir", str(output),
        "--seed", str(settings["seed"]),
        "--batch-size", str(settings["batch_size"]),
        "--category-column", settings["category_column"],
        "--theft-label", settings["theft_label"],
    ])


if __name__ == "__main__":
    finish(run())
