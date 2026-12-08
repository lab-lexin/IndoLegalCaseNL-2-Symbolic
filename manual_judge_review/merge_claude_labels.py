"""Merge Claude's batch label files into pack/claude_labels.json (+ .js for the page).

Checks that every passage and sentence of every version has exactly one valid label.

  python -B -X utf8 manual_judge_review/merge_claude_labels.py
"""

from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABELS = {"pass", "partial", "fail"}  # Jev v10 has no "uncertain"


def main() -> int:
    # Optional argument: the pack folder (default pack; pack_heldout for the held-out check).
    pack = HERE / (sys.argv[1] if len(sys.argv) > 1 else "pack")
    public = json.loads((pack / "sections.json").read_text(encoding="utf-8"))
    merged = {}
    for file in sorted(glob.glob(str(pack / "claude_work" / "labels_*.json"))):
        merged.update(json.loads(Path(file).read_text(encoding="utf-8"))["sections"])
    problems, out = [], {}
    for s in public["sections"]:
        got = merged.get(s["uid"])
        if got is None:
            problems.append(f"section {s['number']} ({s['uid']}) has no labels")
            continue
        out[s["uid"]] = {}
        for letter, sentences in s["versions"].items():
            v = got.get(letter) or {}
            entry = {"completeness": {}, "support": {}}
            for side, ids in (("completeness", [p["id"] for p in s["passages"]]), ("support", [x["id"] for x in sentences])):
                for uid in ids:
                    item = (v.get(side) or {}).get(uid)
                    if not isinstance(item, dict) or item.get("label") not in LABELS:
                        problems.append(f"section {s['number']} {letter} {side} {uid}: missing or invalid")
                        continue
                    entry[side][uid] = {"label": item["label"], "reason": str(item.get("reason", "")).strip()}
            out[s["uid"]][letter] = entry
    if problems:
        print("\n".join(problems[:40]), file=sys.stderr)
        print(f"{len(problems)} problems; nothing written", file=sys.stderr)
        return 1
    value = {"pack_id": public["pack_id"], "annotator": "Claude (5 subagents, batches balanced by unit count)", "sections": out}
    (pack / "claude_labels.json").write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")
    (pack / "claude_labels.js").write_text("window.CLAUDE = " + json.dumps(value, ensure_ascii=False) + ";\n", encoding="utf-8")
    n = sum(len(e[side]) for sec in out.values() for e in sec.values() for side in e)
    print(f"merged {len(out)} sections, {n} labels -> {pack.name}/claude_labels.json and .js")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
