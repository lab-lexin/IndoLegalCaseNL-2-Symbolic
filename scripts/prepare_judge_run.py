"""Write an evaluate config that judges the saved reconstructions of one run.

Only the judge runs: no translation or reconstruction call. Per completed case it uses
the saved element pairs (04_evaluation/reconstruction/input.json) when the run already
judged them; for reconstruction-only runs it builds the pairs the same way a case does
(evaluation.units.source_elements + align_reconstruction on the packet listed in the
run's packets.json, since such case folders hold no packet copy, and the case's
05_final/representation.json and 05_final/reconstruction.json) and writes them to
work/judge_pairs/<id>/. Cases are taken from the run's summary.json (completed only). Writes two files under configs/experiments/evaluation/ and
never overwrites them:
  <id>.json          the evaluate config (4 cases judged at once by default)
  <id>_inputs.json   one entry per case (evaluation_id = packet_id)

Example:
  python -B -X utf8 scripts/prepare_judge_run.py \
      --recon-run runs/evaluation/rq2-q9b-a3-test100-recon-deepinfra \
      --experiment-id rq2-q9b-a3-test100-jev10 --judge jev
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "configs" / "experiments" / "evaluation"
PAIRS = ROOT / "work" / "judge_pairs"
JUDGES = {
    "jev": {"provider": "openrouter", "name": "typesafe/jev-1.14",
            "connection_config": "configs/connections/openrouter_jev.json", "request_timeout_seconds": 600},
    "decider": {"provider": "openrouter", "name": "perplexity/pplx-decider-v1.3:free",
                "connection_config": "configs/connections/openrouter_pplx_decider.json", "request_timeout_seconds": 600},
}


def relative(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def judge_paths(experiment_id: str) -> tuple[Path, Path]:
    return OUT / f"{experiment_id}.json", OUT / f"{experiment_id}_inputs.json"


def build_pairs(case: Path, packet_file: Path) -> dict | None:
    """The judge's input for one reconstruction-only case, or None if it has no reconstruction."""
    from spo_legal.evaluation.units import align_reconstruction, source_elements

    final = case / "05_final"
    parts = [packet_file, final / "representation.json", final / "reconstruction.json"]
    if not all(path.is_file() for path in parts):
        return None
    packet, representation, reconstruction = (json.loads(p.read_text(encoding="utf-8")) for p in parts)
    return {"elements": align_reconstruction(source_elements(packet, representation), reconstruction)}


def write_judge_experiment(recon_run: Path, experiment_id: str, *, judge: str = "jev",
                           purpose: str = "evaluation", concurrency: int = 4) -> Path:
    config_path, inputs_path = judge_paths(experiment_id)
    if config_path.exists() or inputs_path.exists():
        raise SystemExit(f"refusing to overwrite {relative(config_path)} or its inputs")
    pair_dir = PAIRS / experiment_id
    # The run's own records say which case folder belongs to which packet; a
    # reconstruction-only case folder holds no copy of the packet.
    summary = json.loads((recon_run / "summary.json").read_text(encoding="utf-8"))
    listed = {item["packet_id"]: item
              for item in json.loads((recon_run / "packets.json").read_text(encoding="utf-8"))["entries"]}
    entries, missing = [], []
    for row in summary["cases"]:
        packet_id = row["packet_id"]
        case = recon_run / row["run_path"] if row.get("run_path") else None
        if row.get("status") != "completed" or case is None or not (case / "run.json").is_file():
            missing.append(packet_id)
            continue
        own = case / "01_inputs" / "packet.json"
        packet_file = own if own.is_file() else ROOT / listed[packet_id]["packet_file"]
        origin = own.parent.parent if own.is_file() else packet_file.parent.parent
        saved = case / "04_evaluation" / "reconstruction" / "input.json"
        if saved.is_file():
            pair_file = saved
        else:
            pairs = build_pairs(case, packet_file)
            if pairs is None:
                missing.append(packet_id)
                continue
            pair_dir.mkdir(parents=True, exist_ok=True)
            pair_file = pair_dir / f"{packet_id}.json"
            pair_file.write_text(json.dumps(pairs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        # origin_run (a folder with 01_inputs/packet.json) lets the evaluate runner add
        # title-line labels that older saved pairs lack.
        entries.append({"evaluation_id": packet_id, "pair_file": relative(pair_file),
                        "origin_run": relative(origin)})
    missing += [key for key in summary.get("not_run_packet_ids", []) if key not in missing]
    if not entries:
        raise SystemExit(f"no completed reconstructions in {relative(recon_run)}")
    OUT.mkdir(parents=True, exist_ok=True)
    inputs_path.write_text(json.dumps({"entries": entries}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    config = {
        "format_version": 1, "operation": "evaluate", "experiment_id": experiment_id,
        "purpose": purpose, "manifest": relative(inputs_path),
        "evaluation": {"method": "reconstruction", "backend": "jev", "style": "granular",
                       "model": JUDGES[judge]},
        "execution": {"stop_on_failure": False, "concurrency": concurrency}, "output_root": "runs",
    }
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{experiment_id}: {len(entries)} cases to judge with {JUDGES[judge]['name']}"
          + (f"; {len(missing)} cases without a completed reconstruction" if missing else ""))
    return config_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--recon-run", required=True, help="a reconstruct run folder")
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--judge", choices=sorted(JUDGES), default="jev")
    parser.add_argument("--purpose", choices=("evaluation", "development"), default="evaluation")
    parser.add_argument("--concurrency", type=int, default=4, help="cases judged at once")
    args = parser.parse_args()
    config_path = write_judge_experiment((ROOT / args.recon_run).resolve(), args.experiment_id,
                                         judge=args.judge, purpose=args.purpose,
                                         concurrency=args.concurrency)
    print("run with:\n  python -B -X utf8 scripts/run_experiment.py --config "
          f"{relative(config_path)} --env-file .env.local")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
