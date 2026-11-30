"""Write a reconstruct + judge config for every final SR of one translation run.

Reads only the run's summary.json and case folders. Writes three files under
configs/experiments/evaluation/ and never overwrites them:
  <id>.json           the experiment config (run it with scripts/run_experiment.py)
  <id>_inputs.json    one entry per completed case with a final SR
  <id>_excluded.json  the cases with no SR (they score 0 in the measures step)

Default setup = the Jev v7 development runs: DeepSeek v4.1 Flash 1017 via
OpenRouter DeepInfra fp8 (temperature 0, reasoning off) and TypeSafe Jev 1.14.
Pass --setup tokenrouter_decider for the free TokenRouter + Perplexity setup.

Example:
  python -B -X utf8 scripts/prepare_reconstruction_run.py \
      --run runs/evaluation/rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_04 \
      --experiment-id rq2-q9b-a3-test100-recon-jev7
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SETUPS = {
    "deepinfra_jev": {
        "model": {
            "provider": "openrouter",
            "name": "deepseek/deepseek-v4.1-flash-1017",
            "connection_config": "configs/connections/openrouter_deepinfra_fp8.json",
            "generation_config": "configs/generation/openrouter_none_reasoning.json",
            "temperature": 0, "max_output_tokens": 65536, "request_timeout_seconds": 600,
        },
        "judge": {
            "provider": "openrouter", "name": "typesafe/jev-1.14",
            "connection_config": "configs/connections/openrouter_jev.json",
            "request_timeout_seconds": 600,
        },
    },
    "tokenrouter_decider": {
        "model": {
            "provider": "chat_endpoint",
            "name": "deepseek/deepseek-v4.1-flash-1017-free",
            "connection_config": "configs/connections/tokenrouter_deepseek_free.json",
            "generation_config": "configs/generation/openrouter_none_reasoning.json",
            "temperature": 0, "max_output_tokens": 65536, "request_timeout_seconds": 600,
        },
        "judge": {
            "provider": "openrouter", "name": "perplexity/pplx-decider-v1.3:free",
            "connection_config": "configs/connections/openrouter_pplx_decider.json",
            "request_timeout_seconds": 600,
        },
    },
}


def relative(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", required=True, help="translation run folder (has summary.json)")
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--setup", choices=sorted(SETUPS), default="deepinfra_jev")
    parser.add_argument("--purpose", choices=("evaluation", "development"), default="evaluation")
    args = parser.parse_args()

    run = (ROOT / args.run).resolve() if not Path(args.run).is_absolute() else Path(args.run)
    summary = json.loads((run / "summary.json").read_text(encoding="utf-8"))
    entries, excluded = [], []
    for case in summary["cases"]:
        report = case.get("translation_report") if isinstance(case.get("translation_report"), dict) else {}
        folder = run / case["run_path"] if case.get("run_path") else None
        packet = folder / "01_inputs" / "packet.json" if folder else None
        final = folder / "05_final" / "representation.json" if folder else None
        record = {"packet_id": case["packet_id"], "run_path": case.get("run_path"),
                  "status": case.get("status"), "outcome": report.get("outcome")}
        if case.get("status") == "completed" and final and final.is_file() and packet.is_file():
            entries.append({
                "packet_id": case["packet_id"],
                "case_label": case.get("case_label", case["packet_id"]),
                "packet_file": relative(packet),
                "representation_file": relative(final),
                "origin_run": relative(folder),
            })
        else:
            excluded.append(record)
    if len({entry["packet_id"] for entry in entries}) != len(entries):
        print("duplicate packet_id in run; stopping", file=sys.stderr)
        return 1

    out = ROOT / "configs" / "experiments" / "evaluation"
    names = {key: out / f"{args.experiment_id}{suffix}.json"
             for key, suffix in (("config", ""), ("inputs", "_inputs"), ("excluded", "_excluded"))}
    existing = [path for path in names.values() if path.exists()]
    if existing:
        print("refusing to overwrite: " + ", ".join(relative(path) for path in existing), file=sys.stderr)
        return 1
    setup = SETUPS[args.setup]
    config = {
        "format_version": 1, "operation": "reconstruct",
        "experiment_id": args.experiment_id, "purpose": args.purpose,
        "manifest": relative(names["inputs"]),
        "model": setup["model"],
        "evaluation": {"method": "reconstruction", "backend": "jev", "style": "granular",
                       "model": setup["judge"]},
        "execution": {"stop_on_failure": False},
        "output_root": "runs",
    }
    out.mkdir(parents=True, exist_ok=True)
    names["inputs"].write_text(json.dumps({"entries": entries}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    names["excluded"].write_text(json.dumps({
        "translation_run": relative(run), "cases_in_run": len(summary["cases"]),
        "reconstructed": len(entries), "excluded": excluded,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    names["config"].write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(entries)} cases to reconstruct and judge, {len(excluded)} without SR (listed in the _excluded file)")
    for path in names.values():
        print("wrote", relative(path))
    print("run with:\n  python -B -X utf8 scripts/run_experiment.py --config "
          f"{relative(names['config'])} --env-file .env.local")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
