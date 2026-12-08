"""Judge (Jev 1.14, prompt v10) the DeepInfra reconstructions of a group with one command.

Same groups as scripts/reconstruct_groups.py. For each reconstruction run
runs/evaluation/<model>-<cond>-test100-recon-deepinfra, in order:
  - writes configs/experiments/evaluation/<model>-<cond>-test100-jev10.json (+ _inputs)
    if missing (scripts/prepare_judge_run.py: completed cases only, 4 judged at once)
  - skips it if runs/evaluation/<...>-jev10 already finished; resumes it in the same
    folder if it exists unfinished (finished cases kept, cut-off attempts set aside)
  - otherwise runs it with the ordinary runner (scripts/run_experiment.py)
A missing or unfinished reconstruction run is reported and skipped; a failed judge run
does not stop the next one. A summary is printed at the end.

  python -B -X utf8 scripts/judge_groups.py --group rq2-q9b      # a0, a1, a2fix, a3
  python -B -X utf8 scripts/judge_groups.py --group rq1-slm      # Qwen 4B, Gemma E4B, SEA-LION E2B (a3)
  python -B -X utf8 scripts/judge_groups.py --group b1c1         # b1, c1
  add --plan-only to write/check the configs without running anything
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prepare_judge_run import ROOT, judge_paths, relative, write_judge_experiment  # noqa: E402
from reconstruct_groups import GROUPS, output_status  # noqa: E402

RECON_SUFFIX, JUDGE_SUFFIX = "-recon-deepinfra", "-jev10"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--group", required=True, choices=sorted(GROUPS))
    parser.add_argument("--env-file", default=".env.local")
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--plan-only", action="store_true", help="write/check configs, run nothing")
    args = parser.parse_args()

    results = []
    for recon_id, _ in GROUPS[args.group]:
        judge_id = recon_id.removesuffix(RECON_SUFFIX) + JUDGE_SUFFIX
        recon_status = output_status(recon_id)
        if recon_status not in ("completed", "failed"):
            # "failed" = finished with some failed cases; those cases are simply not judged.
            results.append((judge_id, f"reconstruction {recon_id} is {recon_status or 'missing'}, skipped"))
            continue
        config, _ = judge_paths(judge_id)
        if not config.exists():
            write_judge_experiment(ROOT / "runs" / "evaluation" / recon_id, judge_id,
                                   concurrency=args.concurrency)
        status = output_status(judge_id)
        if status == "completed":
            results.append((judge_id, "already completed, skipped"))
            continue
        action = "start" if status is None else f"resume ({status})"
        if args.plan_only:
            results.append((judge_id, f"would {action}: " + relative(config)))
            continue
        # An unfinished run continues in its own folder: finished cases are kept.
        print(f"\n=== {judge_id}  <-  {recon_id}  [{action}]", flush=True)
        code = subprocess.call([sys.executable, "-B", "-X", "utf8", "scripts/run_experiment.py",
                                "--config", relative(config), "--env-file", args.env_file], cwd=ROOT)
        results.append((judge_id, f"finished: {output_status(judge_id)} (exit {code})"))

    print("\nsummary:")
    for judge_id, note in results:
        print(f"  {judge_id}: {note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
