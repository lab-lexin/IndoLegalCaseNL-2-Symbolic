"""Merge a finished retry run into the run whose failed cases it redid.

Two kinds of retry are supported:
  judge-only  an `evaluate` run on saved pairs (e.g. after HTTP 429): the retry's
              04_evaluation/ replaces the failed one inside the same case folder.
  full        a `reconstruct` run (e.g. after a returned-model mismatch): the retry's
              whole case folder replaces the failed one under the same cNNNN.

Only failed cases are replaced, and only by completed retry cases with the same
judge protocol (and, for full retries, the same reconstruction settings). Nothing
is deleted: each replaced attempt is moved to <main>/replaced_attempts/<cNNNN>/.
The main run's summary.json, run.json files and evaluation reports are then
rebuilt, and <main>/merge_log.json records what was done.

Dry run by default; add --apply to change files.
  python -B -X utf8 scripts/merge_retry_run.py --main runs/evaluation/<run> --retry runs/evaluation/<retry> [--apply]
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spo_legal.evaluation.aggregation import save_evaluation_reports  # noqa: E402
from spo_legal.execution.reports.usage import combine_usage  # noqa: E402


def L(path: Path) -> str:
    """Extended-length path: case folders nest past the Windows 260-character limit."""
    text = str(Path(path).resolve())
    if os.name == "nt" and not text.startswith(chr(92) * 2):
        return chr(92) * 2 + "?" + chr(92) + text
    return text


def rename(source: Path, destination: Path) -> None:
    """Rename, retrying briefly: antivirus or the indexer can hold new files for a moment."""
    for attempt in range(12):
        try:
            os.replace(L(source), L(destination))
            return
        except PermissionError:
            if attempt == 11:
                raise
            time.sleep(0.5 * (attempt + 1))


def read(path: Path):
    with open(L(path), encoding="utf-8") as handle:
        return json.load(handle)


def write(path: Path, value) -> None:
    temporary = path.with_name(path.name + ".merge.tmp")
    with open(L(temporary), "w", encoding="utf-8") as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    os.replace(L(temporary), L(path))


def project(path: str) -> Path:
    value = Path(path)
    return value if value.is_absolute() else ROOT / value


def usage_with_stages(stages: dict) -> dict:
    return {**combine_usage(stages.values()), "stages": stages}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--main", required=True)
    parser.add_argument("--retry", required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    main_dir, retry_dir = project(args.main).resolve(), project(args.retry).resolve()

    main_summary, retry_summary = read(main_dir / "summary.json"), read(retry_dir / "summary.json")
    main_records, retry_records = read(main_dir / "evaluation_records.json"), read(retry_dir / "evaluation_records.json")
    if main_records["protocol"]["protocol_sha256"] != retry_records["protocol"]["protocol_sha256"]:
        print("judge protocols differ; refusing to merge", file=sys.stderr)
        return 1
    main_rows = {row["run_path"]: row for row in main_records["cases"]}
    retry_rows = {row["run_path"]: row for row in retry_records["cases"]}
    by_packet = {case["packet_id"]: case for case in main_summary["cases"]}
    by_path = {case["run_path"]: case for case in main_summary["cases"]}

    plan = []
    for case in retry_summary["cases"]:
        retry_path = case["run_path"]
        retry_case = retry_dir / retry_path
        retry_run = read(retry_case / "run.json")
        judge_only = retry_run.get("mode") == "evaluate"
        if judge_only:
            origin = project(retry_run["evaluation_origin"]["origin_run"]).resolve()
            target = by_path.get(origin.relative_to(main_dir).as_posix()) if main_dir in origin.parents else None
        else:
            if retry_summary.get("settings") != main_summary.get("settings"):
                print("reconstruction settings differ; refusing to merge", file=sys.stderr)
                return 1
            target = by_packet.get(case["packet_id"])
        label = f"{retry_path} -> {target['run_path'] if target else '?'}"
        if target is None:
            print(f"skip {label}: no matching case in main run")
        elif case.get("status") != "completed" or retry_rows[retry_path]["status"] != "completed":
            print(f"skip {label}: retry case did not complete ({case.get('status')})")
        elif target.get("status") == "completed":
            print(f"skip {label}: main case already completed")
        else:
            plan.append((judge_only, case, target, retry_case))
            print(f"{'judge-only' if judge_only else 'full'} merge {label}")
    if not plan:
        print("nothing to merge")
        return 0
    if not args.apply:
        print(f"dry run: {len(plan)} case(s) would be replaced; add --apply")
        return 0

    stamp = datetime.now(timezone.utc).isoformat()
    source = retry_dir.relative_to(ROOT).as_posix()

    # Phase 1: copy every retry into the main run under names nothing uses yet.
    # Nothing in the main run is moved or overwritten here.
    jobs = []
    try:
        for judge_only, retry_case_row, target, retry_case in plan:
            old_path = target["run_path"]
            old_case = main_dir / old_path
            number, old_hash = Path(old_path).parts[-2], Path(old_path).parts[-1]
            backup = main_dir / "replaced_attempts" / number / old_hash
            if os.path.exists(L(backup)):
                raise RuntimeError(f"backup already exists: {backup}")
            old_run, retry_run = read(old_case / "run.json"), read(retry_case / "run.json")
            retry_row = retry_rows[retry_case_row["run_path"]]
            merge_note = {"source": source, "kind": "judge_only" if judge_only else "full",
                          "replaced_attempt": backup.relative_to(main_dir).as_posix(), "merged_at": stamp}
            if judge_only:
                new_path, copy = old_path, old_case / "04_evaluation.merge_new"
                shutil.copytree(L(retry_case / "04_evaluation"), L(copy))
                new_run = dict(old_run)
                new_run.pop("failure", None)
                for key in ("status", "evaluation", "semantic_fidelity_assessed", "semantic_evaluator", "finished_at"):
                    if key in retry_run:
                        new_run[key] = retry_run[key]
                for key in ("prompts", "stages"):
                    kept = {k: v for k, v in (old_run.get(key) or {}).items() if not k.startswith("evaluation")}
                    new_run[key] = {**kept, **(retry_run.get(key) or {})}
                stages = {k: v for k, v in old_run["usage"]["stages"].items() if not k.startswith("evaluation")}
                stages.update(retry_run["usage"]["stages"])
                new_run["usage"] = usage_with_stages(stages)
                new_run["retry_merge"] = merge_note
                write(copy / "run.json.merge_new", new_run)  # parked inside the copy until phase 2
                row = {**retry_row, "evaluation_id": main_rows[old_path]["evaluation_id"], "run_path": old_path}
                summary_row = {**target, "status": "completed", "failure_category": None, "usage": new_run["usage"]}
            else:
                new_path = f"cases/{number}/{Path(retry_case_row['run_path']).parts[-1]}"
                copy = main_dir / new_path
                if os.path.exists(L(copy)):
                    raise RuntimeError(f"target folder already exists: {copy}")
                shutil.copytree(L(retry_case), L(copy))  # final name directly: no rename of fresh files
                write(copy / "run.json", {**retry_run, "retry_merge": merge_note})
                row = {**retry_row, "run_path": new_path}
                summary_row = {**retry_case_row, "run_path": new_path}
            jobs.append({"judge_only": judge_only, "old_path": old_path, "old_case": old_case, "number": number,
                         "backup": backup, "copy": copy, "new_path": new_path, "row": row,
                         "summary_row": summary_row, "target": target})
    except BaseException:
        for job in jobs:
            shutil.rmtree(L(job["copy"]), ignore_errors=True)
        if "copy" in locals() and os.path.exists(L(copy)):
            shutil.rmtree(L(copy), ignore_errors=True)
        print("copy phase failed; main run left unchanged", file=sys.stderr)
        raise

    # Phase 2: swap old attempts out and copies in; undo everything if any step fails.
    undo = []
    try:
        for job in jobs:
            os.makedirs(L(job["backup"]))
            undo.append(("rmdir", job["backup"]))
            if job["judge_only"]:
                case = job["old_case"]
                for name in ("04_evaluation", "failure.json", "run.json"):
                    if os.path.exists(L(case / name)):
                        rename(case / name, job["backup"] / name)
                        undo.append(("rename", job["backup"] / name, case / name))
                rename(job["copy"] / "run.json.merge_new", case / "run.json")
                undo.append(("rename", case / "run.json", job["copy"] / "run.json.merge_new"))
                rename(job["copy"], case / "04_evaluation")
                undo.append(("rename", case / "04_evaluation", job["copy"]))
            else:
                os.rmdir(L(job["backup"]))
                undo.pop()
                rename(job["old_case"], job["backup"])
                undo.append(("rename", job["backup"], job["old_case"]))
    except BaseException:
        for step in reversed(undo):
            if step[0] == "rmdir":
                os.rmdir(L(step[1]))
            else:
                rename(step[1], step[2])
        for job in jobs:
            shutil.rmtree(L(job["copy"]), ignore_errors=True)
        print("swap phase failed; every change was undone and the main run is unchanged", file=sys.stderr)
        raise

    log = []
    for job in jobs:
        job["target"].clear()
        job["target"].update(job["summary_row"])
        main_rows[job["old_path"]] = job["row"]
        log.append({"packet_id": job["target"]["packet_id"], "case": job["number"],
                    "kind": "judge_only" if job["judge_only"] else "full", "replaced": job["old_path"],
                    "now": job["new_path"], "backup": job["backup"].relative_to(main_dir).as_posix()})

    if all(case.get("status") == "completed" for case in main_summary["cases"]):
        main_summary["status"] = "completed"
    main_summary["usage"] = combine_usage(case["usage"] for case in main_summary["cases"] if case.get("usage"))
    main_summary.setdefault("merged_retries", []).append(
        {"source": retry_dir.relative_to(ROOT).as_posix(), "merged_at": stamp, "cases": len(log)})
    write(main_dir / "summary.json", main_summary)
    rows = [main_rows[row["run_path"]] for row in main_records["cases"]]
    save_evaluation_reports(main_dir, rows, protocol=main_records["protocol"])
    merge_log = read(main_dir / "merge_log.json") if os.path.exists(L(main_dir / "merge_log.json")) else []
    merge_log.append({"source": retry_dir.relative_to(ROOT).as_posix(), "merged_at": stamp, "cases": log})
    write(main_dir / "merge_log.json", merge_log)
    print(f"merged {len(log)} case(s); reports rebuilt; log in {(main_dir / 'merge_log.json').relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
