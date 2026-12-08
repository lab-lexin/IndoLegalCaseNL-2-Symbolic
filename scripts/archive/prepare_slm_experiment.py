"""Bind an SLM template to an exported serving connection without calling a model."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from spo_legal.errors import InputError  # noqa: E402
from spo_legal.serving.config import load_profile  # noqa: E402
from spo_legal.serving.records import EngineError, fingerprint  # noqa: E402


def prepare(config: Path, connection: Path, identifier: str) -> Path:
    """Save a new run config; preserve both the template and connection evidence."""
    root = PROJECT_ROOT
    template_root = root / "configs/archive/experiments/slm-default"
    template = (root / config).resolve()
    if not template.is_relative_to(template_root.resolve()):
        raise InputError("slm_template_outside_config_folder")
    relative = template.relative_to(template_root.resolve())
    if len(relative.parts) != 2 or template.suffix != ".json":
        raise InputError("select_current_model_pipeline_template")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", identifier):
        raise InputError("invalid_experiment_id")
    model = relative.parts[0]
    value = json.loads(template.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise InputError("invalid_slm_template")
    translation = value.get("translation")
    system = translation.get("system") if isinstance(translation, dict) else None
    if not isinstance(system, str) or not (
        template.stem == system or template.stem.startswith(f"{system}_")
    ):
        raise InputError("slm_pipeline_filename_does_not_match_translation_system")
    endpoint_path = (root / connection).resolve()
    if not endpoint_path.is_relative_to(root):
        raise InputError("connection_must_be_inside_project")
    endpoint = json.loads(endpoint_path.read_text(encoding="utf-8"))
    if not isinstance(endpoint, dict) or not isinstance(
        endpoint.get("model_identity"), dict
    ):
        raise InputError("invalid_exported_slm_connection")
    profile = load_profile(root / "configs/archive/serving/slm-default" / f"{model}.json")
    identity = endpoint.get("model_identity", {})
    expected = profile["model"]
    if (
        endpoint.get("model") != expected["served_name"]
        or endpoint.get("backend") != "vllm"
    ):
        raise InputError("connection_model_does_not_match_template")
    if any(
        identity.get(key) != expected[key]
        for key in ("repository", "revision", "dtype")
    ):
        raise InputError("connection_checkpoint_does_not_match_profile")
    if identity.get("profile_sha256") != fingerprint(profile):
        raise InputError(
            "connection_serving_profile_mismatch_start_selected_slm_profile"
        )
    if endpoint.get("context_capacity") != profile["server"]["max_model_len"]:
        raise InputError("connection_context_does_not_match_profile")
    execution = value.get("execution", {})
    if not isinstance(execution, dict):
        raise InputError("invalid_slm_execution_settings")
    if execution.get("concurrency", 1) > profile["server"]["max_num_seqs"]:
        raise InputError("slm_concurrency_exceeds_selected_serving_capacity")
    # Keep the public canonical work path instead of replacing a symlink with its
    # legacy cache backing path. Validation above checked the resolved target.
    lexical_connection = Path(root / connection).absolute()
    value["model"]["connection_config"] = lexical_connection.relative_to(
        root
    ).as_posix()
    value["experiment_id"] = identifier
    destination = root / "work/experiments/slm-default" / model / f"{identifier}.json"
    output = (
        root
        / value.get("output_root", "runs")
        / value.get("purpose", "development")
        / identifier
    )
    if output.exists():
        raise InputError("experiment_output_exists_choose_new_id")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(value, indent=2) + "\n")
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--connection", type=Path, required=True)
    parser.add_argument("--experiment-id", required=True)
    args = parser.parse_args()
    try:
        path = prepare(args.config, args.connection, args.experiment_id)
    except (InputError, EngineError) as error:
        print(json.dumps({"status": "failed", "category": str(error)}), file=sys.stderr)
        return 2
    except FileExistsError:
        print(
            json.dumps(
                {"status": "failed", "category": "prepared_config_exists_choose_new_id"}
            ),
            file=sys.stderr,
        )
        return 2
    except (OSError, ValueError, TypeError, KeyError):
        # Paths may be supplied by external launch scripts; never print file contents
        # or credential-related exception text. The checks above are also documented.
        print(
            "Preparation failed: verify template, fresh ID and matching exported connection.",
            file=sys.stderr,
        )
        return 2
    print(path.relative_to(PROJECT_ROOT).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
