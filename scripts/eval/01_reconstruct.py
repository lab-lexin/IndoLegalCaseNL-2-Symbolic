"""Step 1: write every final SR back to text (DeepSeek v4.1 Flash via OpenRouter, paid).

  python scripts/eval/01_reconstruct.py [condition ...]      e.g. Q9-a0 or rq2-q9b-a0

Per condition: runs/evaluation/<prefix>-test100-recon-deepinfra. Its config lists
the completed cases with a final SR (_inputs) and the rest (_excluded). For our runs
the config is the one in configs/experiments/evaluation/; it is rebuilt here and must
come out the same. For any other translation run it is written to work/eval/.
A finished run is skipped; an unfinished one resumes in its folder.
"""

from __future__ import annotations

import subprocess
import sys

from _common import (GENERATED, OUR_CONFIGS, PROJECT_ROOT, RUNS, SETTINGS, env_file_args, finish,
                     read_json, recon_id, relative, run_finished, same_bytes, selected,
                     translation_run, write_json)
from prepare_reconstruction_run import collect


def expected(experiment_id: str, translation, folder) -> dict:
    """The three files of one reconstruction config, as values."""
    settings = read_json(SETTINGS / "reconstruction.json")
    entries, excluded, total = collect(translation)
    return {
        "": {"format_version": 1, "operation": "reconstruct", "experiment_id": experiment_id,
             "purpose": "evaluation",
             "manifest": relative(folder / f"{experiment_id}_inputs.json"),
             "model": settings["model"], "execution": settings["execution"], "output_root": "runs"},
        "_inputs": {"entries": entries},
        "_excluded": {"translation_run": relative(translation), "cases_in_run": total,
                      "reconstructed": len(entries), "excluded": excluded},
    }


def config_for(condition: dict, translation) -> tuple:
    """(config path, note). Ours when our config was made from this translation run."""
    experiment_id = recon_id(condition)
    ours = OUR_CONFIGS / f"{experiment_id}_excluded.json"
    if ours.is_file() and read_json(ours)["translation_run"] == relative(translation):
        files = expected(experiment_id, translation, OUR_CONFIGS)
        for suffix, value in files.items():
            path = OUR_CONFIGS / f"{experiment_id}{suffix}.json"
            if read_json(path) != value:
                raise SystemExit(f"{relative(path)} differs from a rebuild from {relative(translation)}")
        return OUR_CONFIGS / f"{experiment_id}.json", "our config, rebuilt the same"
    folder = GENERATED / "reconstruction"
    files = expected(experiment_id, translation, folder)
    run = RUNS / experiment_id
    for suffix, value in files.items():
        path = folder / f"{experiment_id}{suffix}.json"
        if run.exists() and path.is_file() and read_json(path) != value:
            raise SystemExit(f"{relative(path)} would change but {relative(run)} already started from it; "
                             "move the run away first")
        write_json(path, value)
    return folder / f"{experiment_id}.json", "config written to work/eval/reconstruction/"


def check_run(run, config) -> None:
    """The run was made from this config (hash in its experiment.json)."""
    recorded = read_json(run / "experiment.json")
    for key, path in (("configuration", config),
                      ("manifest", config.with_name(config.stem + "_inputs.json"))):
        if not same_bytes(path, recorded[key]["sha256"]):
            raise SystemExit(f"{relative(run)} was not made from {relative(path)} (hash differs)")


def main(argv: list[str]) -> int:
    failed = []
    for condition in selected(argv):
        experiment_id = recon_id(condition)
        translation = translation_run(condition)
        if translation is None:
            print(f"[{condition['code']}] no finished translation run for {condition['translation']}: "
                  "run the RQ1/RQ2/RQ3 steps first")
            failed.append(condition["code"])
            continue
        config, note = config_for(condition, translation)
        run = RUNS / experiment_id
        print(f"[{condition['code']}] {relative(translation)} -> {relative(run)} ({note})")
        if run_finished(run):
            check_run(run, config)
            print("  already done")
            continue
        print(f"  {'resuming' if run.exists() else 'starting'}", flush=True)
        code = subprocess.call([sys.executable, "-B", "-X", "utf8", str(PROJECT_ROOT / "scripts/run_experiment.py"),
                                "--config", relative(config), *env_file_args(), "--progress", "plain"],
                               cwd=PROJECT_ROOT)
        if code != 0 or not run_finished(run):
            failed.append(condition["code"])
    if failed:
        print("not finished: " + ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    finish(main(sys.argv[1:]))
