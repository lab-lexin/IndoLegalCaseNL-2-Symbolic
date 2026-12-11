"""Count of the 2,398 theft decisions whose XML has no pertimbangan_hukum tag (Section 3.1.1).

Read-only. Reads the ten theft batch lists of the selection agent and the source XML
snapshots of this repository; it changes nothing and imports none of its code.

    python -B -X utf8 analysis/xml_tag_all.py      (works from any folder)

Added 2026-12-08 so that the 1,085 in Section 3.1.1 has a script behind it.
"""

import csv
import glob
import os
import sys

BATCHES = "data_preparation/codex_luna_sectionizer/batches/corpus/01_theft/theft_*.csv"
SNAPSHOTS = "data_preparation/codex_luna_sectionizer/source_snapshots/"
CORPUS = "../../indo-law/dataset/"  # Indo-Law XML files, used when no snapshot was archived


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    names = []
    for batch in sorted(glob.glob(BATCHES)):
        with open(batch, encoding="utf-8-sig", newline="") as handle:
            names += [row["source_path"] for row in csv.DictReader(handle)]
    missing = without_tag = 0
    for name in names:
        candidates = [SNAPSHOTS + os.path.basename(name), CORPUS + os.path.basename(name)]
        path = next((p for p in candidates if os.path.exists(p)), None)
        if path is None:
            missing += 1
            continue
        with open(path, encoding="utf-8-sig") as handle:
            without_tag += "<pertimbangan_hukum" not in handle.read()
    print("theft decisions", len(names), "distinct", len(set(names)), "snapshot missing", missing)
    print("without pertimbangan_hukum tag", without_tag)


if __name__ == "__main__":
    main()
