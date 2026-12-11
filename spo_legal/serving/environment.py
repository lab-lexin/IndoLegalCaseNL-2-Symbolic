"""Install serving dependencies into a private environment, never the host Python."""

from __future__ import annotations

import os
import subprocess
import sys
import venv
from pathlib import Path

from spo_legal.serving.records import EngineError, linux_required, utc_now, write_json
from spo_legal.serving.resources import GIB
from spo_legal.serving.server import private_directory

PINNED_VLLM = "0.32.0"
PINNED_TORCH = "2.13.0"


def install(profile: dict, workspace: Path, destination: Path | None = None) -> Path:
    linux_required()
    os.umask(0o077)
    workspace = workspace.resolve()
    private_directory(workspace)
    destination = (destination or workspace / "environments" / "vllm032").resolve()
    if workspace not in destination.parents or destination.exists():
        raise EngineError("installation_requires_new_environment_inside_workspace")
    if sys.version_info < (3, 11) or sys.version_info >= (3, 15):
        raise EngineError("vllm032_requires_python_311_to_314")
    if profile["server"]["vllm_version"] != PINNED_VLLM:
        raise EngineError("installation_recipe_does_not_match_profile")
    import shutil

    if (
        shutil.disk_usage(workspace).free
        < profile["monitoring"]["min_disk_free_gib"] * GIB
    ):
        raise EngineError("disk_space_below_reserve")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.mkdir(mode=0o700)
    record = {
        "started_at": utc_now(),
        "status": "creating_environment",
        "python": sys.executable,
        "destination": str(destination),
        "vllm_version": PINNED_VLLM,
        "torch_version": PINNED_TORCH,
        "model_weights_downloaded": False,
    }
    write_json(destination / "installation.json", record)
    try:
        # Environment creation has no dependency on system-wide pip/driver changes.
        venv.EnvBuilder(with_pip=True).create(destination)
        interpreter = destination / "bin" / "python"
        child_env = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith(("PIP_", "UV_"))
        }
        child_env.update(
            {
                "CUDA_VISIBLE_DEVICES": "",
                "MAX_JOBS": "2",
                "OMP_NUM_THREADS": "2",
                "PIP_DISABLE_PIP_VERSION_CHECK": "1",
                "PIP_CACHE_DIR": str(workspace / "cache" / "pip"),
            }
        )
        command = [
            str(interpreter),
            "-m",
            "pip",
            "install",
            "--require-virtualenv",
            "--only-binary=:all:",
            "--index-url",
            "https://pypi.org/simple",
            "--extra-index-url",
            "https://download.pytorch.org/whl/cu130",
            "--report",
            str(destination / "pip-install-report.json"),
            "vllm==" + PINNED_VLLM,
            "torch==" + PINNED_TORCH,
        ]
        record.update(status="installing", command=command)
        write_json(destination / "installation.json", record)
        with (destination / "installation.log").open("xb") as log:
            result = subprocess.run(
                command, env=child_env, stdout=log, stderr=subprocess.STDOUT
            )
        if result.returncode:
            record["pip_exit_code"] = result.returncode
            raise EngineError(
                "binary_environment_installation_failed_see_installation_log"
            )
        with (destination / "resolved-requirements.txt").open("wb") as handle:
            result = subprocess.run(
                [str(interpreter), "-m", "pip", "freeze", "--all"],
                env=child_env,
                stdout=handle,
                stderr=subprocess.DEVNULL,
            )
        if result.returncode:
            raise EngineError("environment_inventory_failed")
        record["status"] = "installed_not_runtime_verified"
    except BaseException as error:
        record.update(
            status="failed",
            failure_category=str(error)
            if isinstance(error, EngineError)
            else "installation_" + type(error).__name__,
        )
        raise
    finally:
        record["finished_at"] = utc_now()
        write_json(destination / "installation.json", record)
    return destination
