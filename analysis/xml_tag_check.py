"""Counts behind Section 3.1.1 (where element discussions sit relative to the XML tags).

Read-only. Reads the exported theft packets and their source XML snapshots in
this repository; it changes nothing and imports none of its code.

    python -B -X utf8 analysis/xml_tag_check.py      (works from any folder)

First run on 2026-11-26. Output:
    decisions 2070, passages 61846
    passages by enclosing tag: pertimbangan_hukum 35550, fakta 14973, fakta_hukum 7596,
        riwayat_dakwaan 2308, riwayat_tuntutan 1291, riwayat_penahanan 89, identitas 32,
        riwayat_perkara 7
    decisions whose XML has a pertimbangan_hukum tag: 1166
        of which some element-discussion passage lies outside it: 20 (all outside: 6)
    decisions whose XML has no pertimbangan_hukum tag: 904
    decisions where a selection boundary falls inside one physical XML line: 596
    element discussions: 9948
"""

import collections
import glob
import json
import os
import sys

PACKETS = "data/nl_packets/theft/v1/packets/**/*.json"
SNAPSHOTS = "data_preparation/codex_luna_sectionizer/source_snapshots/"


def source_path(packet):
    """Resolve historical source paths to the shared snapshot store."""
    candidates = [
        packet["source"]["path"],
        SNAPSHOTS + os.path.basename(packet["source"]["path"]),
        SNAPSHOTS + packet["source"]["sha256"] + ".xml",
    ]
    return next(path for path in candidates if os.path.exists(path))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    files = [f for f in glob.glob(PACKETS, recursive=True)
             if "excluded" not in f.replace("\\", "/")]
    tags = collections.Counter()
    with_tag = some_outside = all_outside = without_tag = split_line = elements = 0
    for name in files:
        with open(name, encoding="utf-8") as handle:
            packet = json.load(handle)
        sections = [passage["section"] for passage in packet["passages"]]
        tags.update(sections)
        elements += sum(len(a["elements"]) for a in packet["analyses"])
        # A passage ID such as p74_1 marks a line cut at a selection boundary.
        split_line += any("_" in passage["id"] for passage in packet["passages"])
        with open(source_path(packet), encoding="utf-8-sig") as handle:
            has_tag = "<pertimbangan_hukum" in handle.read()
        if has_tag:
            with_tag += 1
            some_outside += any(s != "pertimbangan_hukum" for s in sections)
            all_outside += all(s != "pertimbangan_hukum" for s in sections)
        else:
            without_tag += 1
    print("decisions", len(files), "passages", sum(tags.values()))
    print("passages by enclosing tag:", tags.most_common())
    print("with tag", with_tag, "some outside", some_outside, "all outside", all_outside)
    print("without tag", without_tag)
    print("boundary inside one line", split_line)
    print("element discussions", elements)


if __name__ == "__main__":
    main()
