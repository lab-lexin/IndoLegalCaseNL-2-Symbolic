"""Reconstruct (no judge) a fixed group of translation runs with one command.

Each translation run becomes its own reconstruct experiment, so every condition keeps
its own run folder for the later judge step. Model: DeepSeek v4.1 Flash 1017 via
OpenRouter DeepInfra fp8 (temperature 0, reasoning off), 4 cases at a time.
For each run, in order:
  - writes configs/experiments/evaluation/<id>.json (+ _inputs, _excluded) if missing
  - skips it if runs/evaluation/<id> already finished; resumes it in the same folder if
    it exists unfinished (finished cases kept, cut-off attempts set aside, usage kept)
  - otherwise runs it with the ordinary runner (scripts/run_experiment.py)
A failed or partly failed run does not stop the next one; a summary is printed at the end.

  python -B -X utf8 scripts/reconstruct_groups.py --group rq2-q9b      # a0, a1, a2fix, a3
  python -B -X utf8 scripts/reconstruct_groups.py --group rq1-slm      # Qwen 4B, Gemma E4B, SEA-LION E2B (a3)
  python -B -X utf8 scripts/reconstruct_groups.py --group b1c1         # b1, c1
  add --plan-only to write/check the configs without running anything
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prepare_reconstruction_run import ROOT, config_paths, relative, write_experiment  # noqa: E402

T = "runs/evaluation/"
GROUPS = {
    "rq2-q9b": [
        ("rq2-q9b-a0-test100-recon-deepinfra", T + "rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_01"),
        ("rq2-q9b-a1-test100-recon-deepinfra", T + "rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_02"),
        ("rq2-q9b-a2fix-test100-recon-deepinfra", T + "rq2-q9b-realigned-a2fix-test100-001_qwen35_9b_01"),
        ("rq2-q9b-a3-test100-recon-deepinfra", T + "rq2-q9b-realigned-a0a3-test100-001_qwen35_9b_04"),
    ],
    "rq1-slm": [
        ("rq2-q4b-a3-test100-recon-deepinfra", T + "rq2-slm3-realigned-a3-test100-001_qwen35_4b_01"),
        ("rq2-gemma4-e4b-a3-test100-recon-deepinfra", T + "rq2-slm3-realigned-a3-test100-001_gemma4_e4b_01"),
        ("rq2-sealion-e2b-a3-test100-recon-deepinfra", T + "rq2-slm3-realigned-a3-test100-001_sea_lion45_e2b_01"),
    ],
    "b1c1": [
        ("rq2-q9b-b1-test100-recon-deepinfra", T + "rq2-q9b-realigned-b1c1-test100-001_qwen35_9b_01"),
        ("rq2-q9b-c1-test100-recon-deepinfra", T + "rq2-q9b-realigned-b1c1-test100-001_qwen35_9b_02"),
    ],
}


def output_status(experiment_id: str) -> str | None:
    summary = ROOT / "runs" / "evaluation" / experiment_id / "summary.json"
    if not (ROOT / "runs" / "evaluation" / experiment_id).exists():
        return None
    try:
        return json.loads(summary.read_text(encoding="utf-8")).get("status", "unknown")
    except (OSError, ValueError):
        return "unreadable"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--group", required=True, choices=sorted(GROUPS))
    parser.add_argument("--env-file", default=".env.local")
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--plan-only", action="store_true", help="write/check configs, run nothing")
    args = parser.parse_args()

    results = []
    for experiment_id, translation_run in GROUPS[args.group]:
        run = ROOT / translation_run
        if not (run / "summary.json").is_file():
            results.append((experiment_id, "missing translation run " + translation_run))
            continue
        config = config_paths(experiment_id)["config"]
        if not config.exists():
            write_experiment(run, experiment_id, setup="deepinfra_jev", judge=False,
                             purpose="evaluation", concurrency=args.concurrency)
        status = output_status(experiment_id)
        if status == "completed":
            results.append((experiment_id, "already completed, skipped"))
            continue
        action = "start" if status is None else f"resume ({status})"
        if args.plan_only:
            results.append((experiment_id, f"would {action}: " + relative(config)))
            continue
        # An unfinished run continues in its own folder: finished cases are kept.
        print(f"\n=== {experiment_id}  <-  {translation_run}  [{action}]", flush=True)
        code = subprocess.call([sys.executable, "-B", "-X", "utf8", "scripts/run_experiment.py",
                                "--config", relative(config), "--env-file", args.env_file], cwd=ROOT)
        results.append((experiment_id, f"finished: {output_status(experiment_id)} (exit {code})"))

    print("\nsummary:")
    for experiment_id, note in results:
        print(f"  {experiment_id}: {note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
