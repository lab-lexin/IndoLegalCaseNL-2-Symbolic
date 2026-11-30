"""Run explicit experiment groups, owning only the servers this plan starts."""

from __future__ import annotations

import argparse
import json
import signal
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

from spo_legal.errors import InputError
from spo_legal.execution.configuration import PROJECT_ROOT, resolve_experiment
from spo_legal.execution.experiment import execute_experiment
from spo_legal.execution.plan_config import (
    assert_unchanged,
    inside,
    prepare_plan,
    preview,
)
from spo_legal.execution.progress.display import LiveProgress
from spo_legal.execution.resume import attempts, terminal
from spo_legal.serving.config import require_cached_model
from spo_legal.serving.records import (
    EngineError,
    RunLock,
    append_json,
    identity,
    linux_required,
    owned_identity,
    read_json,
    stop_owned,
    utc_now,
    write_json,
)
from spo_legal.serving.resources import pressure, snapshot
from spo_legal.serving.server import installed_versions, status, stop
from spo_legal.storage import ArtifactIOError, storage_path


def _wait_ready(process, birth: dict, group: dict) -> None:
    directory = group["server_directory"]
    deadline = (
        time.monotonic() + group["profile"]["server"]["startup_timeout_seconds"] + 30
    )
    last_print = 0.0
    while time.monotonic() < deadline:
        if process.poll() is not None:
            record = (
                read_json(directory / "server.json")
                if (directory / "server.json").exists()
                else {}
            )
            raise EngineError(
                record.get("failure_category") or "plan_server_exited_before_ready"
            )
        if (directory / "server.json").exists():
            record = status(directory)
            if record.get("supervisor") != birth:
                raise EngineError("plan_server_identity_mismatch")
            if record["status"] == "failed":
                raise EngineError(
                    record.get("failure_category") or "plan_server_failed"
                )
            if record["status"] == "ready" and record["engine_alive"]:
                if (group["directory"] / "connection.json").is_file():
                    return
        if time.monotonic() - last_print >= 10:
            print(
                f"Loading {group['id']}; server log: {group['supervisor_log']}",
                flush=True,
            )
            last_print = time.monotonic()
        time.sleep(1)
    raise EngineError("plan_server_readiness_deadline_exceeded")


def _shutdown(process, birth: dict, group: dict) -> None:
    """Never advance models until this launch's supervisor and engine are gone."""
    directory = group["server_directory"]
    grace = group["profile"]["server"]["shutdown_grace_seconds"] + 20
    if process.poll() is None:
        if not owned_identity(birth):
            raise EngineError("plan_server_shutdown_identity_unverified")
        stop_owned(birth)
        try:
            process.wait(timeout=grace)
        except subprocess.TimeoutExpired:
            raise EngineError("plan_server_shutdown_unconfirmed") from None
    if not (directory / "server.json").exists():
        return
    record = status(directory)
    if record.get("supervisor") != birth:
        raise EngineError("plan_server_shutdown_record_mismatch")
    if record["engine_alive"]:
        stop(directory)  # A dead supervisor may have left its verified child alive.
        deadline = time.monotonic() + grace
        while time.monotonic() < deadline:
            record = status(directory)
            if not record["engine_alive"] and not record["supervisor_alive"]:
                return
            time.sleep(1)
    record = status(directory)
    if record["engine_alive"] or record["supervisor_alive"]:
        raise EngineError("plan_server_shutdown_unconfirmed")


def _finished(item: dict) -> bool:
    """Do not equate a failed/ended coordinator with fully processed input."""
    output = item["output"]
    if not (output / "summary.json").is_file():
        return False
    summary = read_json(output / "summary.json")
    return (
        summary.get("continuable") is True
        and summary.get("status") in ("completed", "failed")
        and not summary.get("unfinished_packet_ids")
        and not summary.get("active_packet_ids")
        and not summary.get("not_run_packet_ids")
        and len(summary.get("cases", [])) == item["cases"]
        and all(
            terminal(rows[-1][1])
            if (rows := attempts(output / "cases" / name))
            else False
            for name in summary.get("case_directories", {}).values()
        )
    )


def _retire_old_servers(output: Path) -> None:
    """A resumed plan only cleans up servers recorded under its own directory."""
    for path in output.glob("models/*/servers/*/server.json"):
        directory = path.parent
        current = status(directory)
        if current.get("engine_alive") or current.get("supervisor_alive"):
            stop(directory)
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                current = status(directory)
                if not current.get("engine_alive") and not current.get(
                    "supervisor_alive"
                ):
                    break
                time.sleep(1)
            else:
                raise EngineError("resume_previous_plan_server_shutdown_unconfirmed")


def _workflow_handoff(plan: dict, previous: dict, root: Path, cases: list[str]) -> dict:
    """Leave an interrupted workflow intact and start later workflows on new code."""
    if previous.get("status") != "interrupted" or previous.get("workflow_handoff"):
        raise InputError("handoff_requires_interrupted_plan_without_handoff")
    items = [item for group in plan["models"] for item in group["experiments"]]
    first_pending = next((index for index, item in enumerate(items) if not _finished(item)), None)
    if first_pending is None or first_pending + 1 == len(items):
        raise InputError("handoff_requires_later_workflows")
    item = items[first_pending]
    if any(later["output"].exists() for later in items[first_pending + 1:]):
        raise InputError("handoff_requires_unstarted_later_workflows")
    summary = read_json(item["output"] / "summary.json")
    if (
        summary.get("status") != "interrupted"
        or summary.get("active_packet_ids")
        or summary.get("not_run_packet_ids")
    ):
        raise InputError("handoff_requires_stopped_workflow_with_no_unstarted_cases")
    names = list(summary["case_directories"].values())
    if len(set(names)) != item["cases"]:
        raise InputError("handoff_case_inventory_mismatch")
    unfinished = []
    for name in names:
        rows = attempts(item["output"] / "cases" / name)
        if not rows:
            raise InputError("handoff_case_has_no_attempt")
        if not terminal(rows[-1][1]):
            unfinished.append(name)
    if not unfinished or sorted(cases) != sorted(unfinished):
        raise InputError("handoff_must_name_all_unfinished_cases")
    old = previous["input_sha256"]
    new = plan["dependencies"]
    changes = {}
    for path in sorted(old.keys() | new.keys()):
        if old.get(path) == new.get(path):
            continue
        relative = Path(path).relative_to(root)
        if relative.parts[0] not in ("scripts", "spo_legal") or relative.suffix != ".py":
            raise InputError("handoff_requires_unchanged_configs_data_and_prompt_assets")
        changes[relative.as_posix()] = {
            "previous_sha256": old.get(path), "current_sha256": new.get(path),
        }
    return {
        "recorded_at": utc_now(),
        "output": str(item["output"]),
        "unresumed_cases": sorted(unfinished),
        "terminal_cases": len(names) - len(unfinished),
        "next_output": str(items[first_pending + 1]["output"]),
        "reason": "operator_requested_workflow_handoff",
        "runtime_changes": changes,
    }


def execute_plan(
    plan: dict,
    root: Path,
    *,
    progress_mode: str = "auto",
    leave_unfinished: list[str] | None = None,
) -> int:
    linux_required()
    root = storage_path(root)
    versions = installed_versions()
    for group in plan["models"]:
        if (versions["vllm"] or "").split("+")[0] != group["profile"]["server"][
            "vllm_version"
        ]:
            raise EngineError("plan_requires_pinned_vllm_python_environment")
        require_cached_model(group["profile"], plan["workspace"])
    plan["workspace"].mkdir(parents=True, exist_ok=True, mode=0o700)
    with RunLock(plan["workspace"] / "experiment_plan.lock"):
        output = plan["output"]
        resuming = output.exists()
        previous = {}
        handoff = None
        if resuming:
            if not plan["continuable"] or not (output / "summary.json").is_file():
                raise InputError("plan_resume_record_missing")
            previous = read_json(output / "summary.json")
            if leave_unfinished:
                handoff = _workflow_handoff(plan, previous, root, leave_unfinished)
            elif previous.get("input_sha256") != plan["dependencies"]:
                raise InputError("plan_resume_setup_changed_use_new_run_id")
            else:
                handoff = previous.get("workflow_handoff")
            _retire_old_servers(output)
        elif leave_unfinished:
            raise InputError("handoff_requires_existing_plan")

        def left_unfinished(item: dict) -> bool:
            return handoff is not None and handoff["output"] == str(item["output"])

        def finished(item: dict) -> bool:
            return left_unfinished(item) or _finished(item)

        pending_groups = [
            g
            for g in plan["models"]
            if not all(finished(item) for item in g["experiments"])
        ]
        if not pending_groups and resuming:
            failed = any(
                read_json(i["output"] / "summary.json")["status"] != "completed"
                for g in plan["models"]
                for i in g["experiments"]
            )
            previous.update(
                status="completed_with_case_failures" if failed else "completed",
                phase="finished",
                finished_at=utc_now(),
            )
            write_json(output / "summary.json", previous)
            return 2 if failed else 0
        # Existing unfinished groups precede models which have never been loaded.
        pending_groups.sort(
            key=lambda g: not any(i["output"].exists() for i in g["experiments"])
        )
        first = pending_groups[0]["profile"]
        category = pressure(
            snapshot(plan["workspace"], first["server"]["cuda_visible_devices"]),
            first,
            starting=True,
        )
        if category:
            raise EngineError(category)
        output.mkdir(parents=True, exist_ok=resuming, mode=0o700)
        if resuming:
            sessions = output / "sessions"
            sessions.mkdir(parents=True, exist_ok=True, mode=0o700)
            write_json(sessions / (uuid4().hex + ".json"), previous)
        summary = {
            "format_version": 1,
            "name": plan["name"],
            "run_id": plan["run_id"],
            "status": "running",
            "started_at": utc_now(),
            "phase": "checking_plan",
            "models": list(previous.get("models", [])),
            "input_sha256": plan["dependencies"],
            "continuable": plan["continuable"],
            "resume_count": previous.get("resume_count", 0) + int(resuming),
        }
        if handoff is not None:
            summary["workflow_handoff"] = handoff
        started = time.monotonic()
        prior_elapsed = previous.get("elapsed_seconds", 0) or 0

        def record(phase: str, **details) -> None:
            summary.update(
                phase=phase,
                elapsed_seconds=round(prior_elapsed + time.monotonic() - started, 3),
            )
            write_json(output / "summary.json", summary)
            append_json(
                output / "events.jsonl", {"at": utc_now(), "phase": phase, **details}
            )
            print(
                f"Plan {plan['run_id']} | {phase}"
                + (" | " + str(details) if details else ""),
                flush=True,
            )

        if leave_unfinished:
            record("workflow_handoff", **handoff)
        write_json(output / "plan.json", preview(plan))
        any_failed = handoff is not None or any(
            read_json(i["output"] / "summary.json").get("status") == "failed"
            for g in plan["models"]
            for i in g["experiments"]
            if _finished(i)
        )
        try:
            for group in pending_groups:
                assert_unchanged(plan)
                directory = group["directory"]
                (directory / "experiments").mkdir(
                    parents=True, exist_ok=resuming, mode=0o700
                )
                group["server_directory"] = directory / "servers" / uuid4().hex[:12]
                connection = directory / "connection.json"
                if connection.exists():
                    archived = directory / "connections" / (uuid4().hex + ".json")
                    archived.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                    write_json(archived, read_json(connection))
                    connection.unlink()
                profile_file = directory / "serving.json"
                write_json(profile_file, group["profile"])
                for item in group["experiments"]:
                    if not left_unfinished(item):
                        write_json(item["path"], item["config"])
                model_record = {
                    "id": group["id"],
                    "status": "loading",
                    "started_at": utc_now(),
                    "server_run": str(group["server_directory"]),
                    "experiments": [],
                }
                summary["models"].append(model_record)
                record("loading_model", model=group["id"])
                command = [
                    sys.executable,
                    "-m",
                    "spo_legal.serving",
                    "serve",
                    "--config",
                    str(profile_file),
                    "--workspace",
                    str(plan["workspace"]),
                    "--run-dir",
                    str(group["server_directory"]),
                    "--connection-output",
                    str(directory / "connection.json"),
                ]
                log_file = directory / (
                    group["server_directory"].name + "-supervisor.log"
                )
                group["supervisor_log"] = log_file
                with log_file.open("xb") as log:
                    process = subprocess.Popen(
                        command,
                        cwd=root,
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        start_new_session=True,
                    )
                    birth = identity(process.pid)
                    model_record["supervisor"] = birth
                    try:
                        _wait_ready(process, birth, group)
                        model_record["status"] = "ready"
                        record("checking_model_experiments", model=group["id"])
                        # Check the entire group against the actual ready connection
                        # before submitting the first experiment's requests.
                        for item in group["experiments"]:
                            if left_unfinished(item):
                                continue
                            resolved = resolve_experiment(
                                item["path"], project_root=root
                            )
                            if resolved.output_dir.exists() and not plan["continuable"]:
                                raise InputError("plan_experiment_output_exists")
                        pending = [i for i in group["experiments"] if not finished(i)]
                        pending.sort(key=lambda i: not i["output"].exists())
                        for item in pending:
                            assert_unchanged(plan)
                            if process.poll() is not None:
                                raise EngineError(
                                    "plan_server_exited_between_experiments"
                                )
                            job = {
                                "source_config": str(item["source"]),
                                "config": str(item["path"]),
                                "output": str(item["output"]),
                                "status": "running",
                                "started_at": utc_now(),
                            }
                            model_record["experiments"].append(job)
                            summary["active_experiment"] = job
                            record(
                                "running_experiment",
                                model=group["id"],
                                output=str(item["output"]),
                            )
                            monitor = LiveProgress(progress_mode)
                            try:
                                result = execute_experiment(
                                    item["path"], project_root=root, progress=monitor
                                )
                            except BaseException as error:
                                job.update(
                                    status="interrupted"
                                    if isinstance(error, KeyboardInterrupt)
                                    else "failed",
                                    finished_at=utc_now(),
                                    failure_category=type(error).__name__,
                                )
                                if isinstance(error, ArtifactIOError):
                                    job["storage"] = error.details
                                raise
                            finally:
                                monitor.close()
                            batch = result.summary or {}
                            job.update(
                                status=result.status,
                                finished_at=utc_now(),
                                elapsed_seconds=batch.get("elapsed_seconds"),
                                cases_finished=len(batch.get("cases", [])),
                                cases_accepted=sum(
                                    c["status"] == "completed"
                                    for c in batch.get("cases", [])
                                ),
                            )
                            record(
                                "experiment_finished",
                                model=group["id"],
                                status=result.status,
                            )
                            if (
                                result.summary is None
                                or batch.get("active_packet_ids")
                                or batch.get("not_run_packet_ids")
                                or batch.get("unfinished_packet_ids")
                                or batch.get("stop_reason")
                                or batch.get("status") not in ("completed", "failed")
                            ):
                                raise InputError("plan_experiment_not_fully_processed")
                            any_failed |= result.exit_code != 0
                            assert_unchanged(plan)
                        model_record["status"] = "experiments_finished"
                    except BaseException as error:
                        model_record.update(
                            status="interrupted"
                            if isinstance(error, KeyboardInterrupt)
                            else "failed",
                            finished_at=utc_now(),
                            failure_category=type(error).__name__,
                        )
                        raise
                    finally:
                        try:
                            record("stopping_model", model=group["id"])
                        finally:
                            _shutdown(process, birth, group)
                        model_record["server_stopped_at"] = utc_now()
                        record("model_stopped", model=group["id"])
                model_record.update(status="completed", finished_at=utc_now())
            summary["status"] = (
                "completed_with_case_failures" if any_failed else "completed"
            )
            return 2 if any_failed else 0
        except KeyboardInterrupt:
            summary.update(status="interrupted", failure_category="interrupted")
            raise
        except BaseException as error:
            summary.update(
                status="failed",
                failure_category=str(error)
                if isinstance(error, (EngineError, InputError))
                else type(error).__name__,
            )
            if isinstance(error, ArtifactIOError):
                summary["storage"] = error.details
            raise
        finally:
            summary.pop("active_experiment", None)
            summary["finished_at"] = utc_now()
            record("finished")


def _interrupt(_signal, _frame) -> None:
    raise KeyboardInterrupt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--project-root", type=Path, default=PROJECT_ROOT)
    parser.add_argument(
        "--plan-only",
        action="store_true",
        help="Check inputs and show order; no services or outputs.",
    )
    parser.add_argument("--progress", choices=("auto", "plain", "json"), default="auto")
    parser.add_argument(
        "--leave-unfinished",
        action="append",
        metavar="CASE",
        help="Explicit workflow handoff. Repeat for every unfinished case in the interrupted workflow.",
    )
    args = parser.parse_args(argv)
    previous = None
    try:
        root = storage_path(args.project_root)
        plan = prepare_plan(inside(root, str(args.config)), args.run_id, root)
        if args.plan_only:
            report = preview(plan)
            if args.leave_unfinished:
                summary = plan["output"] / "summary.json"
                if not summary.is_file() or not plan["continuable"]:
                    raise InputError("handoff_requires_existing_continuable_plan")
                report["workflow_handoff"] = _workflow_handoff(
                    plan, read_json(summary), root, args.leave_unfinished,
                )
            print(json.dumps(report, indent=2, ensure_ascii=False))
            return 0
        previous = signal.signal(signal.SIGTERM, _interrupt)
        return execute_plan(
            plan, root, progress_mode=args.progress, leave_unfinished=args.leave_unfinished,
        )
    except KeyboardInterrupt:
        print(json.dumps({"status": "interrupted"}))
        return 130
    except (InputError, EngineError, OSError, ValueError, TypeError, KeyError) as error:
        if isinstance(error, (InputError, EngineError)):
            category = str(error)
        elif isinstance(error, FileNotFoundError):
            category = "experiment_plan_file_not_found"
        elif isinstance(error, PermissionError):
            category = "experiment_plan_permission_denied"
        elif isinstance(error, OSError):
            category = "experiment_plan_io_error"
        elif isinstance(error, json.JSONDecodeError):
            category = "experiment_plan_invalid_json"
        else:
            category = "experiment_plan_configuration_or_io_error"
        diagnostic = {
            "status": "failed",
            "category": category,
            "exception_type": type(error).__name__,
        }
        if isinstance(error, OSError):
            diagnostic["errno"] = error.errno
            if isinstance(error, ArtifactIOError):
                diagnostic["storage"] = error.details
            if error.filename is not None:
                path = storage_path(error.filename)
                project = storage_path(args.project_root)
                diagnostic["path"] = (
                    path.relative_to(project).as_posix()
                    if path.is_relative_to(project)
                    else "<outside_project>"
                )
        print(json.dumps(diagnostic), file=sys.stderr)
        return 2
    finally:
        if previous is not None:
            signal.signal(signal.SIGTERM, previous)


if __name__ == "__main__":
    raise SystemExit(main())
