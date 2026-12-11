"""Write an evaluate config that judges only the sampled section-versions.

Each of the 60 sampled section-versions (20 sections x a0/a1/a3) gets its own pair
file holding just that element, taken unchanged from the reconstruct run's saved
pairs. A section is one judge request either way, so this sends exactly what a full
run would send for that section. evaluation_id = "<condition>--<packet_id>", which
report.py --judge-run all=<run> reads.

  python -B -X utf8 manual_judge_review/prepare_sample_judge.py --judge jev --experiment-id mjr-sample-jev
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
JUDGES = {
    "jev": {"provider": "openrouter", "name": "typesafe/jev-1.14",
            "connection_config": "configs/connections/openrouter_jev.json", "request_timeout_seconds": 600},
    "decider": {"provider": "openrouter", "name": "perplexity/pplx-decider-v1.3:free",
                "connection_config": "configs/connections/openrouter_pplx_decider.json", "request_timeout_seconds": 600},
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--judge", choices=sorted(JUDGES), default="jev")
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--concurrency", type=int, default=4, help="cases judged at once")
    parser.add_argument("--pack", default="pack", help="pack folder (pack_heldout: the held-out check)")
    args = parser.parse_args()
    key = json.loads((HERE / args.pack / "key.json").read_text(encoding="utf-8"))["sections"]
    work = HERE / "judge_runs" / args.experiment_id
    config_path = work / "config.json"
    if work.exists():
        print(f"{work.relative_to(ROOT)} exists; choose another --experiment-id", file=sys.stderr)
        return 1
    (work / "pairs").mkdir(parents=True)
    entries = []
    for uid, item in key.items():
        for letter, version in sorted(item["versions"].items()):
            case = ROOT / version["case"]
            saved = json.loads((case / "04_evaluation" / "reconstruction" / "input.json").read_text(encoding="utf-8"))
            element = [e for e in saved["elements"] if e["element_id"] == item["element_id"]]
            if len(element) != 1:
                print(f"section {uid} {letter}: element not found in {version['case']}", file=sys.stderr)
                return 1
            pair_file = work / "pairs" / f"{version['condition']}--{item['packet_id']}.json"
            pair_file.write_text(json.dumps({"elements": element}, ensure_ascii=False, indent=1), encoding="utf-8")
            entries.append({"evaluation_id": f"{version['condition']}--{item['packet_id']}",
                            "pair_file": pair_file.relative_to(ROOT).as_posix(),
                            "origin_run": version["case"]})
    manifest = work / "inputs.json"
    manifest.write_text(json.dumps({"entries": entries}, indent=1), encoding="utf-8")
    config = {
        "format_version": 1, "operation": "evaluate", "experiment_id": args.experiment_id,
        "purpose": "development", "manifest": manifest.relative_to(ROOT).as_posix(),
        "evaluation": {"method": "reconstruction", "backend": "jev", "style": "granular", "model": JUDGES[args.judge]},
        "execution": {"stop_on_failure": False, "concurrency": args.concurrency}, "output_root": "runs",
    }
    config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    print(f"{len(entries)} section-versions to judge with {JUDGES[args.judge]['name']}")
    print("run with:\n  python -B -X utf8 scripts/run_experiment.py --config "
          f"{config_path.relative_to(ROOT).as_posix()} --env-file .env.local")
    print(f"then: python -B -X utf8 manual_judge_review/report.py --judge-run all=runs/development/{args.experiment_id}"
          f" --out manual_judge_review/report_{args.judge}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
