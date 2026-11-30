"""Opt-in batch checkpoints, compatibility checks and exclusive ownership.

An attempt is immutable after it stops. A resumed attempt replays committed model
responses into a new folder, then calls the model only at the unfinished boundary.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
from contextlib import contextmanager
from pathlib import Path

from spo_legal.artifacts.layout import stage_directory
from spo_legal.errors import InputError
from spo_legal.execution.reports.usage import combine_usage, summarize_usage
from spo_legal.representation.schema import read_json
from spo_legal.storage import storage_path


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@contextmanager
def claim(output: Path):
    """Kernel lock survives stale lock files, but never a competing coordinator."""
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name("." + output.name + ".lock").open("a+b") as handle:
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0)
                if not handle.read(1):
                    handle.write(b"0")
                    handle.flush()
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise InputError("experiment_already_running") from None
        try:
            yield
        finally:
            if os.name == "nt":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def source_hashes(root: Path) -> dict:
    """Fingerprint code and prompt assets, excluding generated work and caches."""
    result = {}
    root = storage_path(root)
    for base in ("spo_legal", "scripts"):
        for directory, folders, files in os.walk(root / base, followlinks=False):
            folders[:] = [
                f
                for f in folders
                if f not in ("work", "__pycache__", ".venv")
                and not (Path(directory) / f).is_symlink()
            ]
            for name in files:
                path = Path(directory) / name
                if path.suffix in (".py", ".json", ".txt", ".sh"):
                    result[path.relative_to(root).as_posix()] = digest(path)
    for name in ("pyproject.toml", "requirements.txt"):
        if (root / name).is_file():
            result[name] = digest(root / name)
    return result


def setup_contract(root: Path, record: dict, manifest: dict, policy: dict) -> dict:
    """Server sessions may change; model, serving profile and inference settings may not."""
    policy = copy.deepcopy(policy)
    for key in ("connection_sha256", "endpoint"):
        policy.pop(key, None)
    identity = policy.get("model_identity", {})
    for key in ("server_id", "server_run"):
        identity.pop(key, None)
    # Our own vLLM servers must name a pinned checkpoint and serving profile. A hosted
    # gateway (backend chat_completions) cannot be pinned: its model name, every
    # request setting and the code are compared instead.
    if (record["model"]["provider"] == "chat_endpoint" and policy.get("backend") == "vllm"
            and not (identity.get("revision") and identity.get("profile_sha256"))):
        raise InputError("continuable_requires_pinned_endpoint_identity")
    config = read_json(Path(record["configuration"]["path"]))
    config = copy.deepcopy(config)
    config["model"].pop("connection_config", None)
    return {
        "format_version": 1,
        "configuration_sha256": fingerprint(config),
        "settings": record["settings"],
        "execution": record["execution"],
        "model": {
            "provider": record["model"]["provider"],
            "name": record["model"]["name"],
            "request_policy": policy,
        },
        "prompt_versions": record["translation_prompt_versions"],
        "generation_config_sha256": (
            record["model"].get("generation_config") or {}
        ).get("sha256"),
        "stage_generation_config_sha256": {
            stage: item["sha256"]
            for stage, item in record["model"]
            .get("stage_generation_configs", {})
            .items()
        },
        "source_sha256": source_hashes(root),
        "packets": {
            e["packet_id"]: digest(storage_path(root / e["packet_path"]))
            for e in manifest["entries"]
        },
        "manifest_sha256": record["manifest"]["sha256"],
    }


def verify_contract(path: Path, expected: dict) -> None:
    if not path.is_file():
        raise InputError("resume_contract_missing_use_new_experiment_id")
    if read_json(path) != expected:
        raise InputError("resume_setup_changed_use_new_experiment_id")


def attempts(case_directory: Path) -> list[tuple[Path, dict]]:
    rows = [(p.parent, read_json(p)) for p in case_directory.glob("*/run.json")]
    return sorted(
        rows,
        key=lambda row: (
            row[1].get("attempt_number", 1),
            row[1].get("started_at", ""),
            row[0].name,
        ),
    )


def terminal(run: dict) -> bool:
    return run.get("resume_terminal") is True and bool(run.get("finished_at"))


def attempt_usage(case_directory: Path) -> dict:
    return combine_usage(
        summarize_usage(r.get("stages", {})) for _, r in attempts(case_directory)
    )


def ensure_previous_requests_ended(rows: list[tuple[Path, dict]]) -> None:
    """Never replay an uncertain call while its old local engine may still run."""
    for directory, run in rows:
        for stage, metadata in run.get("stages", {}).items():
            completion = metadata.get("completion_metadata", metadata)
            if completion.get("request_state") != "uncertain":
                continue
            if (directory / stage_directory(stage) / "completion.json").is_file():
                continue
            server = (
                run.get("provider_settings", {})
                .get("model_identity", {})
                .get("server_run")
            )
            if not server or os.name != "posix":
                raise InputError(
                    "resume_uncertain_request_requires_confirmed_server_shutdown"
                )
            from spo_legal.serving.server import status

            current = status(Path(server))
            if current.get("supervisor_alive") or current.get("engine_alive"):
                raise InputError("resume_uncertain_request_stop_previous_server_first")


def queue_entries(entries: list[dict], case_root: Path, names: dict):
    """Recover from run.json, even when a crash preceded the batch summary update."""
    done, interrupted, untouched, sources = [], [], [], {}
    for entry in entries:
        identifier = entry["packet_id"]
        rows = attempts(case_root / names[identifier])
        if rows and terminal(rows[-1][1]):
            done.append((entry, *rows[-1]))
        elif rows:
            ensure_previous_requests_ended(rows)
            sources[identifier] = rows[-1][0]
            interrupted.append(entry)
        else:
            untouched.append(entry)
    return done, interrupted + untouched, sources


def fingerprint(value: dict) -> str:
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode()
    ).hexdigest()
