"""Draw the manual judge-review sample from finished reconstruct + judge runs.

Reads only the runs. Writes pack/ (sections shown to the annotator, a hidden key
with configurations and judge labels, an empty file for Claude's labels, and a
record of how the sample was drawn).

The draw is prefix-stable: one seeded order of all eligible sections is fixed, so
--sections 25 keeps the first 20 sections of --sections 20 and adds five.

  python -B -X utf8 manual_judge_review/sample.py            # 20 sections, a0/a1/a3
  python -B -X utf8 manual_judge_review/sample.py --sections 25 --force
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RUNS = {
    "a0": "runs/evaluation/rq2-q9b-a0-test100-recon-tokenrouter-decider",
    "a1": "runs/evaluation/rq2-q9b-a1-test100-recon-tokenrouter-decider",
    "a3": "runs/evaluation/rq2-q9b-a3-test100-recon-tokenrouter-decider",
}
SEED = 20261130
# Strata by element; the aggravating circumstances share one stratum.
STRATA = ("subject", "taking", "intent_ownership", "aggravating", "shared_other")
PATTERNS = [
    ("subject", r"barang ?siapa|setiap orang"),
    ("taking", r"mengambil"),
    ("intent_ownership", r"maksud|dimiliki|memiliki|dikuasai|melawan hukum|kepunyaan|milik orang lain"),
    ("aggravating", r"malam|pekarangan|rumah|dua orang atau lebih|bersekutu|bersama|membongkar|merusak"
                    r"|memanjat|anak kunci|perintah palsu|pakaian jabatan|kekerasan|ancaman|ternak"),
]


def stratum(heading: str | None, element_id: str) -> str:
    if "shared" in element_id:
        return "shared_other"
    text = (heading or "").lower()
    for name, pattern in PATTERNS:
        if re.search(pattern, text):
            return name
    return "shared_other"


def load_run(condition: str, path: Path) -> dict:
    """(packet_id, element_id) -> section data for one finished run."""
    out = {}
    for case in sorted(glob.glob(str(path / "cases" / "*" / "*"))):
        case = Path(case)
        pairs_file = case / "04_evaluation" / "reconstruction" / "input.json"
        if not pairs_file.is_file():
            continue
        packet = json.loads((case / "01_inputs" / "packet.json").read_text(encoding="utf-8"))
        headings = {e["id"]: e.get("heading") for a in packet["analyses"] for e in a["elements"]}
        judgments = {}
        for file in glob.glob(str(case / "04_evaluation" / "reconstruction" / "elements" / "*" / "judgment.json")):
            value = json.loads(Path(file).read_text(encoding="utf-8"))
            judgments[value["element_id"]] = value
        for element in json.loads(pairs_file.read_text(encoding="utf-8"))["elements"]:
            eid = element["element_id"]
            if eid not in judgments:
                continue
            heads = set(element.get("heading_passage_ids") or [])
            passages = [p for p in element["source_passages"] if p["id"] not in heads]
            if not passages or not element["candidate_sentences"]:
                continue
            judge = {"completeness": {a["id"]: {"label": a["verdict"], "probabilities": a["probabilities"]}
                                      for a in judgments[eid]["source_assessments"]},
                     "support": {a["id"]: {"label": a["verdict"], "probabilities": a["probabilities"]}
                                 for a in judgments[eid]["candidate_assessments"]}}
            out[(packet["packet_id"], eid)] = {
                "heading": headings.get(eid),
                "heading_passages": [p for p in element["source_passages"] if p["id"] in heads],
                "passages": passages,
                "sentences": element["candidate_sentences"],
                "case": case.relative_to(ROOT).as_posix(),
                "judge": judge,
            }
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sections", type=int, default=20)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--force", action="store_true", help="overwrite an existing pack")
    args = parser.parse_args()
    pack = HERE / "pack"
    if (pack / "sections.json").exists() and not args.force:
        print("pack/ already exists; use --force to redraw (labels stay valid for sections kept)", file=sys.stderr)
        return 1

    runs = {c: load_run(c, ROOT / p) for c, p in RUNS.items()}
    common = sorted(set.intersection(*(set(r) for r in runs.values())))
    any_run = runs[next(iter(runs))]
    by_stratum = {s: [] for s in STRATA}
    for key in common:
        by_stratum[stratum(any_run[key]["heading"], key[1])].append(key)

    # One fixed order per stratum: shuffled, then alternating longer and shorter
    # sections (by source words) so long passages are always represented.
    rng = random.Random(args.seed)
    ordered = {}
    for name, keys in by_stratum.items():
        words = {k: sum(len(p["text"].split()) for p in any_run[k]["passages"]) for k in keys}
        median = sorted(words.values())[len(words) // 2] if words else 0
        longer = [k for k in keys if words[k] >= median]
        shorter = [k for k in keys if words[k] < median]
        rng.shuffle(longer)
        rng.shuffle(shorter)
        ordered[name] = [k for pair in zip(longer, shorter) for k in pair] + longer[len(shorter):] + shorter[len(longer):]

    # Round-robin over strata; at most one section per decision.
    chosen, used, cursor = [], set(), {s: 0 for s in STRATA}
    while len(chosen) < args.sections and any(cursor[s] < len(ordered[s]) for s in STRATA):
        for name in STRATA:
            while cursor[name] < len(ordered[name]):
                key = ordered[name][cursor[name]]
                cursor[name] += 1
                if key[0] not in used:
                    chosen.append((name, key))
                    used.add(key[0])
                    break
            if len(chosen) == args.sections:
                break

    sections, key_file = [], {}
    for number, (name, (packet_id, element_id)) in enumerate(chosen, 1):
        uid = hashlib.sha256(f"{args.seed}|{packet_id}|{element_id}".encode()).hexdigest()[:10]
        letters = list("ABC")
        random.Random(f"{args.seed}|{uid}").shuffle(letters)
        base = any_run[(packet_id, element_id)]
        versions, mapping = {}, {}
        for letter, condition in sorted(zip(letters, RUNS)):
            item = runs[condition][(packet_id, element_id)]
            versions[letter] = [{"id": s["id"], "text": s["text"]} for s in item["sentences"]]
            mapping[letter] = {"condition": condition, "case": item["case"], "judge": item["judge"]}
        sections.append({
            "uid": uid, "number": number, "decision": f"D-{number:02d}", "stratum": name,
            "heading": base["heading"],
            "heading_passages": [{"id": p["id"], "text": p["text"]} for p in base["heading_passages"]],
            "passages": [{"id": p["id"], "text": p["text"]} for p in base["passages"]],
            "versions": versions,
        })
        key_file[uid] = {"packet_id": packet_id, "element_id": element_id, "stratum": name, "versions": mapping}

    pack_id = hashlib.sha256(json.dumps([s["uid"] for s in sections]).encode()).hexdigest()[:12]
    pack.mkdir(exist_ok=True)
    public = {"pack_id": pack_id, "seed": args.seed, "sections": sections}
    (pack / "sections.json").write_text(json.dumps(public, ensure_ascii=False, indent=1), encoding="utf-8")
    # label.html reads the pack as a script, which works when opened from disk.
    (pack / "sections.js").write_text("window.PACK = " + json.dumps(public, ensure_ascii=False) + ";\n", encoding="utf-8")
    (pack / "key.json").write_text(json.dumps({"pack_id": pack_id, "sections": key_file}, ensure_ascii=False, indent=1), encoding="utf-8")
    # Claude's labels: keep every entry already written, add empty slots for new sections.
    claude = pack / "claude_labels.json"
    existing = json.loads(claude.read_text(encoding="utf-8"))["sections"] if claude.exists() else {}
    template = {"pack_id": pack_id, "annotator": "Claude", "sections": {
        s["uid"]: existing.get(s["uid"]) or {
            letter: {"completeness": {p["id"]: None for p in s["passages"]},
                     "support": {x["id"]: None for x in sentences}}
            for letter, sentences in s["versions"].items()} for s in sections}}
    claude.write_text(json.dumps(template, ensure_ascii=False, indent=1), encoding="utf-8")
    (pack / "claude_labels.js").write_text("window.CLAUDE = " + json.dumps(template, ensure_ascii=False) + ";\n", encoding="utf-8")
    units = sum(len(s["passages"]) * 3 for s in sections), sum(len(v) for s in sections for v in s["versions"].values())
    record = {
        "pack_id": pack_id, "drawn_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "seed": args.seed, "sections": len(sections), "runs": RUNS,
        "eligible_sections": len(common), "eligible_by_stratum": {s: len(v) for s, v in by_stratum.items()},
        "chosen_by_stratum": {s: sum(n == s for n, _ in chosen) for s in STRATA},
        "completeness_units": units[0], "support_units": units[1],
        "rule": "sections judged in every run; strata by element heading; within a stratum a seeded "
                "order alternating longer/shorter sections; round-robin over strata; one section per decision",
    }
    (pack / "sample_record.json").write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(sections)} sections, {units[0]} passage labels, {units[1]} sentence labels -> {pack.relative_to(ROOT)}")
    print(json.dumps(record["chosen_by_stratum"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
