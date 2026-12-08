"""Choose the checkpoint of one final SFT config from its validation generation runs.

usage: python3 work/training/pick_checkpoint.py w1_zs|w1_fs|w0_zs|w0_fs val100|val207
("zs" and "fs" mean w1_zs and w1_fs.)
Rule, fixed on 2 December before any result: fewest broken SRs (a case without a valid
final SR) on the validation inputs; on a tie, the earlier checkpoint. No judge metric
and no loss is used. Reads saved run records only and writes a selection record.
"""
import collections
import glob
import json
import os
import sys

config, scope = sys.argv[1], sys.argv[2]
if config in ("zs", "fs"):
    config = "w1_" + config
parts = {"val100": ["val100"], "val207": ["val100", "valrest"]}[scope]
expected = {"val100": 100, "valrest": 107}
SR = ("succeeded", "succeeded_with_findings")
TAGS = ("e05", "e10", "e15", "e20")  # checkpoints at 0.5, 1, 1.5 and 2 epochs
result = {}
for tag in TAGS:
    model = f"qwen35_9b_final_{config}_{tag}"
    outcomes, failures, per_case = collections.Counter(), collections.Counter(), {}
    for part in parts:
        root = f"runs/evaluation/rq3-final-{config.replace('_', '-')}-{part}-001_{model}_01"
        cases = sorted(glob.glob(root + "/cases/c*"))
        if len(cases) != expected[part]:
            sys.exit(f"{root}: {len(cases)} of {expected[part]} cases, not choosing yet")
        for case in cases:
            runs = sorted(glob.glob(case + "/*/run.json"), key=os.path.getmtime)
            record = json.load(open(runs[-1], encoding="utf-8")) if runs else {}
            outcome = (record.get("translation_report") or {}).get("outcome")
            if record.get("status") not in ("completed", "failed") or outcome is None:
                sys.exit(f"{case}: status {record.get('status')}, outcome {outcome}, not choosing yet")
            outcomes[outcome] += 1
            per_case[f"{part}/{os.path.basename(case)}"] = outcome
            if outcome not in SR:
                failures[str((record.get("failure") or {}).get("category"))] += 1
    result[tag] = {
        "cases": sum(outcomes.values()),
        "sr": sum(outcomes[o] for o in SR),
        "broken": sum(n for o, n in outcomes.items() if o not in SR),
        "outcomes": dict(outcomes),
        "failures": dict(failures),
        "per_case": per_case,
    }
only = lambda x, y: sum(x["per_case"][c] in SR and y["per_case"][c] not in SR for c in x["per_case"])
chosen = min(TAGS, key=lambda tag: (result[tag]["broken"], tag))
record = {
    "config": config,
    "scope": scope,
    "rule": "fewest_broken_sr_then_earlier_checkpoint",
    "chosen": chosen,
    # Cases with an SR at the first checkpoint of the pair but not at the second.
    "sr_only_first_of_pair": {
        f"{x}_not_{y}": only(result[x], result[y]) for x in TAGS for y in TAGS if x != y
    },
    "checkpoints": result,
}
folder = "work/training/logs_sft_final"
os.makedirs(folder, exist_ok=True)
json.dump(record, open(f"{folder}/selection_{config}_{scope}.json", "w"), indent=2)
json.dump(record, open(f"{folder}/selection_{config}.json", "w"), indent=2)
for tag in result:
    r = result[tag]
    print(f"{config} {tag}: SR {r['sr']}/{r['cases']}, broken {r['broken']}, failures {r['failures']}")
print(f"{config}: chosen {chosen} ({scope}); paired differences are in the record")
