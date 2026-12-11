"""Shared setup for the RQ3 fine-tuning step scripts in this folder.

Four configs, each trained once: w1 (labelled trees, translated with a1) and w0 (final
SR, translated with a0), each with a zero-shot (zs) or few-shot (fs) student prompt.
Per config: train 2 epochs -> export the checkpoints at 0.5, 1, 1.5 and 2 epochs ->
translate validation_100 with each -> choose one -> translate test_100 once with it.

Generated files (server profiles that pin an export, experiment configs, plans, resume
configs) are written under work/rq3/, never into configs/.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    raise SystemExit("Python 3.11 or newer is required.")
if not sys.flags.utf8_mode:
    raise SystemExit(subprocess.call([sys.executable, "-X", "utf8", *sys.argv]))

sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

CONFIGS = ("w1_zs", "w1_fs", "w0_zs", "w0_fs")          # the order we ran them in
CHECKPOINTS = {"e05": 0.5, "e10": 1.0, "e15": 1.5, "e20": 2.0}
WORKFLOW = {"w0": "a0", "w1": "a1"}
SERVING_ENV = PROJECT_ROOT / "work/serving/environments/vllm032"
VLLM_PYTHON = SERVING_ENV / "bin/python"
TRAINING_ENV = PROJECT_ROOT / "work/training/unsloth-environment"
TRAINING_PYTHON = TRAINING_ENV / "bin/python"
GENERATED = PROJECT_ROOT / "work/rq3"
BASE_PROFILE = PROJECT_ROOT / "configs/serving/models/qwen35_9b.json"
SR_OUTCOMES = ("succeeded", "succeeded_with_findings")
VALIDATION_CASES = 100


def read_json(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path: Path, value) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, indent=2, ensure_ascii=False) + "\n"
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8", newline="\n")
    return path


def relative(path: Path) -> str:
    return Path(path).resolve().relative_to(PROJECT_ROOT).as_posix()


def require_linux() -> None:
    if not sys.platform.startswith("linux"):
        raise SystemExit("This step needs Linux with an NVIDIA GPU.")


def selected(argv: list[str]) -> list[str]:
    unknown = sorted(set(argv) - set(CONFIGS))
    if unknown:
        raise SystemExit(f"Unknown config: {', '.join(unknown)}. Configs: {', '.join(CONFIGS)}")
    return [config for config in CONFIGS if not argv or config in argv]


# ----- names (the same as our runs, so a fresh run lands in the same folders) -----

def dashed(config: str) -> str:
    return config.replace("_", "-")


def recipe(config: str) -> Path:
    return PROJECT_ROOT / f"configs/rq3/training/{config}.json"


def training_dir(config: str) -> Path:
    return PROJECT_ROOT / read_json(recipe(config))["run"]["output"]


def tokenized_dir(config: str) -> Path:
    return PROJECT_ROOT / read_json(recipe(config))["data"]["tokenized"]


def model_id(config: str, tag: str) -> str:
    return f"qwen35_9b_final_{config}_{tag}"


def export_dir(config: str, tag: str) -> Path:
    return PROJECT_ROOT / f"work/training/exports/{model_id(config, tag)}_merged_v001"


def validation_run_id(config: str) -> str:
    return f"rq3-final-{dashed(config)}-val100-001"


def test_run_id(config: str, tag: str) -> str:
    return f"rq3-final-{dashed(config)}-{tag}-test100-001"


def validation_run(config: str, tag: str) -> Path:
    return PROJECT_ROOT / f"runs/evaluation/{validation_run_id(config)}_{model_id(config, tag)}_01"


def test_run(config: str, tag: str) -> Path:
    return PROJECT_ROOT / f"runs/evaluation/{test_run_id(config, tag)}_{model_id(config, tag)}_01"


def choice_file(config: str) -> Path:
    return training_dir(config) / "checkpoint_choice.json"


# ----- state -----

def training_done(config: str) -> bool:
    status = training_dir(config) / "status.json"
    return status.is_file() and read_json(status).get("status") == "completed"


def export_done(config: str, tag: str) -> bool:
    manifest = export_dir(config, tag) / "export_manifest.json"
    return manifest.is_file() and read_json(manifest).get("status") == "complete"


def run_finished(folder: Path) -> bool:
    summary = folder / "summary.json"
    if not summary.is_file():
        return False
    saved = read_json(summary)
    return (saved.get("status") in ("completed", "failed")
            and not saved.get("unfinished_packet_ids")
            and not saved.get("active_packet_ids")
            and not saved.get("not_run_packet_ids"))


def validation_done(config: str) -> bool:
    return all(run_finished(validation_run(config, tag)) for tag in CHECKPOINTS)


def started_tests(config: str) -> list[str]:
    return [tag for tag in CHECKPOINTS if test_run(config, tag).exists()]


# ----- generated configs -----

def serving_profile(config: str, tag: str) -> Path:
    """The base Qwen3.5-9B server, serving the merged export of one checkpoint."""
    manifest = export_dir(config, tag) / "export_manifest.json"
    profile = read_json(BASE_PROFILE)
    profile["model"]["served_name"] = f"spo-qwen35-9b-final-{dashed(config)}-{tag}"
    profile["model"]["local_export"] = {
        "path": relative(export_dir(config, tag)),
        "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
    }
    return write_json(GENERATED / f"serving/{model_id(config, tag)}.json", profile)


def experiment(config: str, tag: str, role: str) -> Path:
    """The config's translation settings for one checkpoint and one case list."""
    value = read_json(PROJECT_ROOT / f"configs/rq3/translate/{config}.json")
    split = {"val100": "validation_100", "test100": "test_100"}[role]
    value["experiment_id"] = f"rq3_{model_id(config, tag)}_{role}"
    value["manifest"] = f"data/nl_packets/theft/v1/splits/{split}.csv"
    value["model"]["name"] = f"spo-qwen35-9b-final-{dashed(config)}-{tag}"
    value["model"]["connection_config"] = f"work/serving/connections/rq3/{model_id(config, tag)}.json"
    return write_json(GENERATED / f"experiments/{model_id(config, tag)}_{role}.json", value)


def plan(config: str, role: str, tags: list[str]) -> Path:
    workflow = WORKFLOW[config[:2]]
    name = {"val100": "validation_100 inputs", "test100": "test_100"}[role]
    value = {
        "format_version": 1,
        "name": f"RQ3 {config}: checkpoints {', '.join(tags)}, {workflow}, {name}",
        "workspace": "work/serving",
        "continuable": True,
        "models": [{
            "id": model_id(config, tag),
            "serving_config": relative(serving_profile(config, tag)),
            "experiments": [relative(experiment(config, tag, role))],
        } for tag in tags],
    }
    suffix = role if role == "val100" else f"{tags[0]}_{role}"
    return write_json(GENERATED / f"plans/{config}_{suffix}.json", value)


def run_plan(plan_file: Path, run_id: str) -> int:
    """Start the plan's servers and translations; the same call resumes it."""
    if not VLLM_PYTHON.is_file():
        print("The vLLM environment is missing: run scripts/rq/01_install.py first.")
        return 2
    command = [str(VLLM_PYTHON), "-X", "utf8", "-B", str(PROJECT_ROOT / "scripts/run_experiment_plan.py"),
               "--config", relative(plan_file), "--run-id", run_id, "--progress", "plain"]
    print("Running: " + " ".join(command[4:]), flush=True)
    return subprocess.call(command, cwd=PROJECT_ROOT)


# ----- checkpoint choice -----

def choose(config: str) -> dict:
    """Fewest broken SRs on validation_100; on a tie the earlier checkpoint.

    The rule was fixed on 2 December, before any result. A case is broken when it has
    no valid final SR. No judge and no loss are used.
    """
    result = {}
    for tag in CHECKPOINTS:
        run = validation_run(config, tag)
        summary = read_json(run / "summary.json")
        cases = summary["cases"]
        if len(cases) != VALIDATION_CASES:
            raise SystemExit(f"{relative(run)}: {len(cases)} of {VALIDATION_CASES} cases")
        outcomes, per_case = {}, {}
        for case in cases:
            record = read_json(run / case["run_path"] / "run.json")
            outcome = (record.get("translation_report") or {}).get("outcome")
            if record.get("status") not in ("completed", "failed") or outcome is None:
                raise SystemExit(f"{relative(run)}/{case['run_path']}: not finished")
            outcomes[outcome] = outcomes.get(outcome, 0) + 1
            per_case[case["case_label"]] = outcome
        result[tag] = {
            "cases": len(cases),
            "sr": sum(outcomes.get(o, 0) for o in SR_OUTCOMES),
            "broken": sum(n for o, n in outcomes.items() if o not in SR_OUTCOMES),
            "outcomes": outcomes,
            "per_case": per_case,
        }
    chosen = min(CHECKPOINTS, key=lambda tag: (result[tag]["broken"], tag))
    return {
        "config": config,
        "rule": "fewest_broken_sr_on_validation_100_then_earlier_checkpoint",
        "chosen": chosen,
        "epoch": CHECKPOINTS[chosen],
        "validation_runs": {tag: relative(validation_run(config, tag)) for tag in CHECKPOINTS},
        "checkpoints": result,
    }


def all_done() -> bool:
    """Every config has its four validation runs and the chosen checkpoint's test run."""
    return all(validation_done(config) and run_finished(test_run(config, choose(config)["chosen"]))
               for config in CONFIGS)


def finish(code: int) -> None:
    raise SystemExit(code)


def environment_for_training() -> dict:
    # Unsloth keeps activation copies in host memory; pinned copies are rounded up and
    # never shrink, and the GB10 shares that memory with the GPU. Unpinned copies hold
    # the same bytes. Set for every run after 3 December (w1_zs trained before that).
    return {**os.environ, "UNSLOTH_DISABLE_PINNED_MEMORY": "1"}
