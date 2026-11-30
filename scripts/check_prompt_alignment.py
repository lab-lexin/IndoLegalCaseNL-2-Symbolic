"""Check that every workflow's prompts and examples match a3 wherever the task is the same.

a3 (five calls) is the basis. Another workflow may differ only where its
workflow differs: which calls are combined, what one call returns, and the
rules that exist only for its own step (b1's target section, c1's pending
slots, a0's SPO format). This script reads files only; it runs no model.

1. Prompt text: each a3 instruction block a workflow shares must appear in it
   verbatim (``SHARED``; ``=Call`` means the whole call equals a3's, ``=a2/Call``
   another workflow's). Lines that occur nowhere in a3 are listed per call so
   the workflow-specific wording can be reviewed. extra-a5 must also select the
   same examples as the calls it copies (``SAME_SELECTIONS``).
2. Examples: each workflow's demonstration of a story must equal a3's
   demonstration of the same story for the same task (same entities, same
   passages, same trees, same labels).

Usage: python -X utf8 scripts/check_prompt_alignment.py [--show-specific]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "spo_legal/translation/prompt_templates"
CALL = re.compile(r"<!-- call: (\w+) -->\r?\n")


def calls(prefix: str) -> dict[str, str]:
    text = next(ROOT.glob(prefix + "-*/prompt.md")).read_text(encoding="utf-8")
    parts = CALL.split(text)
    return {name: body.strip() for name, body in zip(parts[1::2], parts[2::2])}


def between(text: str, start: str, end: str) -> str:
    begin = text.index(start)
    return text[begin:text.index(end, begin + len(start))].strip()


def bullets(block: str) -> list[str]:
    """Top-level ``- `` items of a block, each with its continuation lines."""
    items: list[str] = []
    for line in block.splitlines():
        if line.startswith("- "):
            items.append(line)
        elif items and line.startswith("  "):
            items[-1] += "\n" + line
    return items


A3 = calls("a3")
BLOCK = {
    "entities": between(A3["Entities"], "## Decisions", "## Output"),
    "references": between(A3["References"], "## Decisions", "## Output"),
    "division": A3["Division"],
    "unpack_rules": between(A3["Unpack"], "### Choose the representation", "### Tree format"),
    "tree_format": between(A3["Unpack"], "### Tree format", "## Output"),
    "unpack_call": A3["Unpack"][:A3["Unpack"].index("## Output")].strip(),
    "unpack_trees_output": between(A3["Unpack"], "- `trees`", "- `issues`"),
    "heading_root": "For a unit containing only an organizational heading, use a null root.",
    "label_rules": "\n".join(bullets(between(A3["Label"], "## Decisions", "## Output"))[1:]),
}
BLOCK["entities"] = "\n".join(bullets(BLOCK["entities"]))
BLOCK["references"] = "\n".join(bullets(BLOCK["references"]))
# Division's rules that apply with or without excerpts (a0 and a1 have no excerpts).
DIVISION_RULES = bullets(between(A3["Division"], "## Decisions", "## Output"))[:2]

SHARED = {
    ("a0", "TranslateToSPO"): ["entities", "unpack_rules", "label_rules", *("division_%d" % i for i in range(2))],
    ("a1", "TranslateToTrees"): ["entities", "unpack_rules", "tree_format", "label_rules",
                                 *("division_%d" % i for i in range(2))],
    ("a2", "Coreference"): ["entities", "references"],
    ("a2", "Division"): ["division"],
    ("a2", "Unpack_Label"): ["unpack_call", "unpack_trees_output", "label_rules"],
    ("b1", "Entities"): ["=Entities"], ("b1", "References"): ["=References"],
    ("b1", "Division"): ["=Division"], ("b1", "Label"): ["=Label"],
    # b1 returns only its section's roots, so its trees line names them instead.
    ("b1", "UnpackBySection"): ["unpack_call", "heading_root"],
    ("c1", "Entities"): ["=Entities"], ("c1", "References"): ["=References"],
    ("c1", "Division"): ["=Division"], ("c1", "Label"): ["=Label"],
    ("c1", "DraftUnpack"): ["unpack_call", "unpack_trees_output"],
    # extra-a5 is a2's Coreference call followed by a3's last three calls, verbatim.
    ("extra-a5", "Coreference"): ["=a2/Coreference"],
    ("extra-a5", "Division"): ["=Division"], ("extra-a5", "Unpack"): ["=Unpack"],
    ("extra-a5", "Label"): ["=Label"],
}
# Workflows whose example selections are copied call by call from another workflow.
SAME_SELECTIONS = {
    "extra-a5": {"Coreference": "a2", "Division": "a3", "Unpack": "a3", "Label": "a3"},
}
for index, rule in enumerate(DIVISION_RULES):
    BLOCK[f"division_{index}"] = rule


def check_prompts(show_specific: bool) -> list[str]:
    problems = []
    a3_lines = {line.strip() for body in A3.values() for line in body.splitlines()}
    for (workflow, call), shared in SHARED.items():
        text = calls(workflow).get(call)
        if text is None:
            problems.append(f"{workflow}/{call}: call missing")
            continue
        for name in shared:
            if name.startswith("="):
                source, _, basis = name[1:].rpartition("/")
                if text != (calls(source)[basis] if source else A3[basis]):
                    problems.append(f"{workflow}/{call}: differs from {source or 'a3'}/{basis}")
            elif BLOCK[name] not in text:
                problems.append(f"{workflow}/{call}: a3 block '{name}' not verbatim")
        if show_specific:
            own = [line for line in text.splitlines() if line.strip() and line.strip() not in a3_lines]
            print(f"--- {workflow}/{call}: {len(own)} workflow-specific lines")
            for line in own:
                print("    " + line)
    for workflow, sources in SAME_SELECTIONS.items():
        mine = selections(workflow)
        if set(mine) != set(sources):
            problems.append(f"{workflow}: example calls {sorted(mine)} != {sorted(sources)}")
        for call, source in sources.items():
            if mine.get(call) != selections(source).get(call):
                problems.append(f"{workflow}/{call}: examples differ from {source}/{call}")
    return problems


def selections(prefix: str) -> dict:
    return json.loads(next(ROOT.glob(prefix + "-*/examples.json")).read_text(encoding="utf-8"))


def story_views() -> dict[str, dict]:
    return {path.stem: json.loads(path.read_text(encoding="utf-8"))["views"]
            for path in sorted((ROOT / "examples").glob("*.json"))}


def fill(value, expansions):
    if isinstance(value, list):
        return [fill(item, expansions) for item in value]
    if isinstance(value, dict):
        if value.keys() == {"pending"}:
            return expansions[value["pending"]]
        return {key: fill(item, expansions) for key, item in value.items()}
    return value


def check_examples() -> list[str]:
    problems = []

    def same(story, what, left, right):
        if left != right:
            problems.append(f"{story}: {what} differs from a3")

    for story, views in story_views().items():
        ent, ref, unpack, label = (views.get(k) for k in ("Entities", "References", "Unpack", "Label"))
        if "Coreference" in views:
            co = views["Coreference"]
            if ent:
                same(story, "Coreference.entities vs Entities", co["output"]["entities"], ent["output"]["entities"])
            if ref:
                same(story, "Coreference.passages vs References", co["output"]["passages"], ref["output"]["passages"])
        if unpack is None:
            continue
        trees = unpack["output"]["trees"]
        if "Unpack_Label" in views:
            combined = views["Unpack_Label"]
            same(story, "Unpack_Label.input vs Unpack", combined["input"], unpack["input"])
            same(story, "Unpack_Label.trees vs Unpack", combined["output"]["trees"], trees)
            if label:
                same(story, "Unpack_Label.new_objects vs Label", combined["output"]["new_objects"],
                     label["output"]["new_objects"])
        for name in sorted(v for v in views if v.startswith("UnpackSection")):
            part = views[name]
            roots = part["input"]["target_roots"]
            base = {k: v for k, v in part["input"].items()
                    if k not in ("target_section", "target_roots", "introduced_ids")}
            same(story, f"{name}.input vs Unpack", base, unpack["input"])
            same(story, f"{name}.trees vs Unpack", part["output"]["trees"], {r: trees[r] for r in roots})
        if "DraftUnpack" in views:
            draft = views["DraftUnpack"]
            same(story, "DraftUnpack.input vs Unpack", draft["input"], unpack["input"])
            expansions = views.get("ExpandTargets", {}).get("output", {}).get("expansions", {})
            same(story, "DraftUnpack+ExpandTargets trees vs Unpack",
                 fill(draft["output"]["trees"], expansions), trees)
        if "TranslateToTrees" in views:
            direct = views["TranslateToTrees"]["output"]
            direct_trees = {k: v for s in direct["sections"] for k, v in s["trees"].items()}
            same(story, "TranslateToTrees.trees vs Unpack", direct_trees, trees)
            if label and ent:
                same(story, "TranslateToTrees.objects vs Entities+Label", direct["objects"],
                     {**ent["output"]["entities"], **label["output"]["new_objects"]})
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show-specific", action="store_true")
    args = parser.parse_args()
    problems = check_prompts(args.show_specific) + check_examples()
    for problem in problems:
        print("MISMATCH", problem)
    print("aligned with a3" if not problems else f"{len(problems)} mismatches")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
