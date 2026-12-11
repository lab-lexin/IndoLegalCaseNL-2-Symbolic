#!/usr/bin/env python3
"""Step 1: audit every XML file of the indo-law corpus.

In:  the corpus folder named in configs/data/corpus.json
Out: data_preparation/outputs/xml_audit/20261020-baseline-v1/
     (xml_quality.csv, section_quality.csv, summary.json, run.json)
"""

from _common import completed, finish, pipeline, project, skip

from data_preparation.audit import main
from data_preparation.corpus import corpus_root


def run() -> int:
    settings = pipeline()["audit"]
    output = project(settings["output_dir"])
    if completed(output / "run.json"):
        return skip("audit", str(output.relative_to(project("."))))
    return main([
        "--source-dir", str(corpus_root()),
        "--output-dir", str(output),
        "--config", str(project(settings["rules"])),
        "--workers", str(settings["workers"]),
    ])


if __name__ == "__main__":
    finish(run())
