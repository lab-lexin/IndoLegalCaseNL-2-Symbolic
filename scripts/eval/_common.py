"""Shared setup for the evaluation step scripts in this folder.

Per condition (configs/evaluation/conditions.json): its translation run -> one
reconstruction run -> one SubQ judge run, all in runs/evaluation/. Reconstruction
configs that are not ours are written under work/eval/, never into configs/.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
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

SETTINGS = PROJECT_ROOT / "configs/evaluation"
# EVAL_CONDITIONS can name another condition list in configs/evaluation/;
# default: the 14 conditions of Chapter 4.
import os
CONDITIONS_FILE = SETTINGS / os.environ.get("EVAL_CONDITIONS", "conditions.json")
RUNS = PROJECT_ROOT / "runs/evaluation"
OUR_CONFIGS = PROJECT_ROOT / "configs/experiments/evaluation"   # the configs of our runs
GENERATED = PROJECT_ROOT / "work/eval"
ENV_FILE = PROJECT_ROOT / ".env.local"


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path: Path, value, indent: int = 2) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, indent=indent, ensure_ascii=False) + "\n"
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8", newline="\n")
    return path


def relative(path: Path) -> str:
    return Path(path).resolve().relative_to(PROJECT_ROOT).as_posix()


def same_bytes(path: Path, sha256: str) -> bool:
    """The file's hash, allowing for a checkout that changed LF and CRLF."""
    raw = Path(path).read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    return sha256 in {hashlib.sha256(b).hexdigest() for b in (raw, lf, lf.replace(b"\n", b"\r\n"))}


# ----- conditions -----

def conditions() -> list[dict]:
    return read_json(CONDITIONS_FILE)["conditions"]


def selected(argv: list[str]) -> list[dict]:
    """All conditions, or the ones named by code (Q9-a0) or prefix (rq2-q9b-a0)."""
    every = conditions()
    names = {c["code"] for c in every} | {c["prefix"] for c in every}
    unknown = sorted(set(argv) - names)
    if unknown:
        raise SystemExit(f"Unknown condition: {', '.join(unknown)}. "
                         f"Conditions: {', '.join(c['code'] for c in every)}")
    return [c for c in every if not argv or c["code"] in argv or c["prefix"] in argv]


def recon_id(condition: dict) -> str:
    return f"{condition['prefix']}-{read_json(SETTINGS / 'reconstruction.json')['run_suffix']}"


def judge_id(condition: dict) -> str:
    return f"{condition['prefix']}-{read_json(SETTINGS / 'judge.json')['run_suffix']}"


# ----- runs -----

def run_finished(folder: Path) -> bool:
    """A run whose every case reached an end (failed cases count)."""
    summary = folder / "summary.json"
    if not summary.is_file():
        return False
    saved = read_json(summary)
    return (saved.get("status") in ("completed", "failed")
            and not saved.get("unfinished_packet_ids")
            and not saved.get("active_packet_ids")
            and not saved.get("not_run_packet_ids"))


_rq3 = None


def rq3_steps():
    """scripts/rq3/_common.py, for the run names and the checkpoint choice."""
    global _rq3
    if _rq3 is None:
        spec = importlib.util.spec_from_file_location("rq3_common", PROJECT_ROOT / "scripts/rq3/_common.py")
        _rq3 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_rq3)
    return _rq3


def translation_run(condition: dict) -> Path | None:
    """The finished translation run of a condition: ours if it is there, else a fresh one."""
    question, name = condition["translation"].split("/")
    if question == "run":   # a run folder in runs/evaluation/ named directly (extra runs)
        run = RUNS / name
        return run if run_finished(run) else None
    if question == "rq3":
        rq3 = rq3_steps()
        if not rq3.validation_done(name):
            return None
        run = rq3.test_run(name, rq3.choose(name)["chosen"])
        return run if run_finished(run) else None
    item = read_json(PROJECT_ROOT / f"configs/{question}/runs.json")["conditions"][name]
    for kind in ("published", "fresh", "single"):
        if run_finished(PROJECT_ROOT / item[kind]):
            return PROJECT_ROOT / item[kind]
    return None


def env_file_args() -> list[str]:
    return ["--env-file", str(ENV_FILE)] if ENV_FILE.is_file() else []


def secret(name: str) -> str | None:
    """A key from the environment or from .env.local; never printed."""
    import os
    if os.environ.get(name):
        return os.environ[name]
    if ENV_FILE.is_file():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            if line.startswith(name + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'") or None
    return None


def finish(code: int) -> None:
    raise SystemExit(code)


# ----- reconstruction inputs and judge pairs -----

def collect(run: Path) -> tuple[list[dict], list[dict], int]:
    """Entries for completed cases with a final SR; the rest are listed as excluded."""
    summary = read_json(run / "summary.json")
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
        raise SystemExit(f"duplicate packet_id in {run}; stopping")
    return entries, excluded, len(summary["cases"])


def build_pairs(case: Path, packet_file: Path) -> dict | None:
    """The judge's input for one reconstructed case, or None if it has no reconstruction."""
    from spo_legal.evaluation.units import align_reconstruction, source_elements

    final = case / "05_final"
    parts = [packet_file, final / "representation.json", final / "reconstruction.json"]
    if not all(path.is_file() for path in parts):
        return None
    packet, representation, reconstruction = (json.loads(p.read_text(encoding="utf-8")) for p in parts)
    return {"elements": align_reconstruction(source_elements(packet, representation), reconstruction)}
