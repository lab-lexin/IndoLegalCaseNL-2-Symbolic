"""Prepare explicit model groups without services, credentials or model calls."""

from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path

from spo_legal.config_values import boolean, require_fields, unique_fields
from spo_legal.errors import InputError
from spo_legal.execution.resume import source_hashes
from spo_legal.models.generation import read_generation_controls
from spo_legal.checks.inputs.packet import check_manifest
from spo_legal.inputs.packets import read_manifest
from spo_legal.serving.config import load_profile
from spo_legal.storage import storage_path


def read_config(path: Path) -> dict:
    value = json.loads(
        path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields
    )
    if not isinstance(value, dict):
        raise InputError("plan_config_must_be_object")
    return value


def inside(root: Path, value: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise InputError("invalid_plan_path")
    path = storage_path(root / value)
    if not path.is_relative_to(storage_path(root)):
        raise InputError("plan_path_outside_project")
    return path


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare_plan(path: Path, run_id: str, root: Path) -> dict:
    """Check all selections and destinations before allocating a model server."""
    root, path = storage_path(root), storage_path(path)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", run_id):
        raise InputError("invalid_plan_run_id")
    config = require_fields(
        read_config(path),
        required={"format_version", "name", "models"},
        optional={"workspace", "continuable"},
    )
    if type(config["format_version"]) is not int or config["format_version"] != 1:
        raise InputError("unsupported_experiment_plan_version")
    if not isinstance(config["name"], str) or not config["name"].strip():
        raise InputError("invalid_experiment_plan_name")
    groups = config["models"]
    if not isinstance(groups, list) or not groups:
        raise InputError("experiment_plan_requires_models")
    output = inside(root, f"work/experiment_plans/{run_id}")
    continuable = boolean(config.get("continuable", False))
    if output.exists() and not continuable:
        raise InputError("experiment_plan_output_exists")
    workspace = inside(root, config.get("workspace", "work/serving"))
    dependencies = {str(path): digest(path)}
    selections, prepared, identifiers, outputs = {}, [], set(), set()
    for number, group in enumerate(groups, 1):
        require_fields(
            group, required={"id", "serving_config", "experiments"}, optional=set()
        )
        identifier = group["id"]
        if (
            not isinstance(identifier, str)
            or not re.fullmatch(r"[a-z][a-z0-9_]*", identifier)
            or identifier in identifiers
        ):
            raise InputError("invalid_or_duplicate_plan_model_id")
        identifiers.add(identifier)
        profile_path = inside(root, group["serving_config"])
        profile = load_profile(profile_path)
        dependencies[str(profile_path)] = digest(profile_path)
        configs = group["experiments"]
        if (
            not isinstance(configs, list)
            or not configs
            or any(not isinstance(item, str) for item in configs)
            or len(set(configs)) != len(configs)
        ):
            raise InputError("plan_model_requires_distinct_experiment_configs")
        directory = output / "models" / f"{number:02d}_{identifier}"
        experiments = []
        for index, name in enumerate(configs, 1):
            source = inside(root, name)
            value = read_config(source)
            require_fields(
                value,
                required={
                    "format_version",
                    "experiment_id",
                    "manifest",
                    "translation",
                    "model",
                },
                optional={"purpose", "reconstruction", "execution", "output_root"},
            )
            if type(value["format_version"]) is not int or value["format_version"] != 1:
                raise InputError("unsupported_plan_experiment_version")
            if not isinstance(value["translation"], dict):
                raise InputError("invalid_plan_translation_settings")
            if value.get("reconstruction", False) is not False:
                raise InputError("plan_requires_translation_only_experiments")
            model = value["model"]
            if (
                not isinstance(model, dict)
                or model.get("provider") != "chat_endpoint"
                or model.get("name") != profile["model"]["served_name"]
            ):
                raise InputError("plan_experiment_model_does_not_match_server")
            execution = value.get("execution", {})
            if not isinstance(execution, dict):
                raise InputError("invalid_plan_execution_settings")
            concurrency = execution.get("concurrency", 1)
            if (
                type(concurrency) is not int
                or not 1 <= concurrency <= profile["server"]["max_num_seqs"]
            ):
                raise InputError("plan_concurrency_exceeds_serving_capacity")
            dependencies[str(source)] = digest(source)
            generation = model.get("generation_config")
            stages = model.get("stage_generation_configs", {})
            if not isinstance(stages, dict):
                raise InputError("invalid_plan_stage_generation_settings")
            paths = ([generation] if generation else []) + list(stages.values())
            for reference in paths:
                generation_path = inside(root, reference)
                read_generation_controls(generation_path)
                dependencies[str(generation_path)] = digest(generation_path)
            manifest = inside(root, value["manifest"])
            dependencies[str(manifest)] = digest(manifest)
            if str(manifest) not in selections:
                selection = read_manifest(manifest, root)
                if not check_manifest(selection, root)["valid"]:
                    raise InputError("plan_packet_selection_invalid")
                selections[str(manifest)] = len(selection["entries"])
                for entry in selection["entries"]:
                    packet_path = inside(root, entry["packet_path"])
                    dependencies[str(packet_path)] = digest(packet_path)
            bound = copy.deepcopy(value)
            bound.setdefault("execution", {})["continuable"] = continuable
            bound["experiment_id"] = f"{run_id}_{identifier}_{index:02d}"
            bound["model"]["connection_config"] = (
                (directory / "connection.json").relative_to(root).as_posix()
            )
            purpose = bound.get("purpose", "development")
            if purpose not in ("development", "evaluation", "silver_generation"):
                raise InputError("invalid_plan_experiment_purpose")
            destination = (
                inside(root, bound.get("output_root", "runs"))
                / purpose
                / bound["experiment_id"]
            )
            if (destination.exists() and not (continuable and output.exists())) or str(
                destination.resolve()
            ) in outputs:
                raise InputError("plan_experiment_output_exists_or_repeated")
            outputs.add(str(destination.resolve()))
            experiments.append(
                {
                    "source": source,
                    "config": bound,
                    "path": directory / "experiments" / f"{index:02d}.json",
                    "output": destination,
                    "cases": selections[str(manifest)],
                }
            )
        prepared.append(
            {
                "id": identifier,
                "profile": profile,
                "directory": directory,
                "experiments": experiments,
            }
        )
    # Detect executable code and prompt/config edits without treating README-only
    # edits as a different inference setup.
    dependencies.update(
        {str(root / name): value for name, value in source_hashes(root).items()}
    )
    return {
        "name": config["name"],
        "run_id": run_id,
        "output": output,
        "workspace": workspace,
        "models": prepared,
        "dependencies": dependencies,
        "continuable": continuable,
    }


def assert_unchanged(plan: dict) -> None:
    for name, expected in plan["dependencies"].items():
        if digest(Path(name)) != expected:
            raise InputError("experiment_plan_source_or_config_changed")


def preview(plan: dict) -> dict:
    return {
        "name": plan["name"],
        "run_id": plan["run_id"],
        "continuable": plan["continuable"],
        "output": str(plan["output"]),
        "models": [
            {
                "id": group["id"],
                "model": group["profile"]["model"]["repository"],
                **(
                    {"local_export": group["profile"]["model"]["local_export"]}
                    if "local_export" in group["profile"]["model"]
                    else {}
                ),
                "context": group["profile"]["server"]["max_model_len"],
                "serving_sequences": group["profile"]["server"]["max_num_seqs"],
                "experiments": [
                    {
                        "source": str(item["source"]),
                        "output": str(item["output"]),
                        "cases": item["cases"],
                        "translation": item["config"]["translation"],
                        "concurrency": item["config"]
                        .get("execution", {})
                        .get("concurrency", 1),
                    }
                    for item in group["experiments"]
                ],
            }
            for group in plan["models"]
        ],
    }
