"""Shared manifest-based batch execution and aggregate experiment records."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from .correction.prompts import REFERENCE_CORRECTION_PROMPT_VERSION
from .models.contracts import (
    DEFAULT_MAX_OUTPUT_TOKENS,
    DEFAULT_TEMPERATURE,
    validate_max_output_tokens,
    validate_temperature,
)
from .models.runtime import MODEL_PROVIDERS
from .packets import check_manifest, read_manifest
from .pipeline import execute, write_json
from .reconstruction.prompts import VERBALIZER_PROMPT_VERSION
from .schema import InputError, read_json
from .translation.contracts import correction_limit
from .translation.registry import TRANSLATION_SYSTEMS, get_translation_system
from .usage import combine_usage, summarize_usage

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    """Verify prepared packets, then retain every run and a batch summary."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--manifest", type=Path, required=True
    )
    parser.add_argument("--env-file", type=Path)
    parser.add_argument("--provider", choices=MODEL_PROVIDERS, default="gemini")
    parser.add_argument(
        "--translation-system", choices=TRANSLATION_SYSTEMS, default="direct"
    )
    parser.add_argument("--translator-model")
    parser.add_argument("--verbalizer-model")
    parser.add_argument(
        "--translation-only",
        action="store_true",
        help="Save validated SRs without reconstruction or a verbalizer model",
    )
    parser.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE)
    parser.add_argument(
        "--max-output-tokens",
        type=int,
        default=None,
        help="Output ceiling per call; defaults: staged 24576, direct 8192",
    )
    parser.add_argument(
        "--prompt-style", choices=("zero-shot", "few-shot"), default="few-shot"
    )
    parser.add_argument(
        "--reference-corrections", type=int, choices=(0, 1, 2), default=None
    )
    parser.add_argument(
        "--correction",
        dest="enable_correction",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Final-SR reference repair; staged defaults to disabled",
    )
    parser.add_argument(
        "--stop-on-failure",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Stop the batch after a failed case; defaults: staged yes, direct no",
    )
    args = parser.parse_args(argv)

    try:
        system = get_translation_system(args.translation_system)
        max_output_tokens = args.max_output_tokens
        if max_output_tokens is None:
            max_output_tokens = getattr(
                system, "default_max_output_tokens", DEFAULT_MAX_OUTPUT_TOKENS
            )
        validate_max_output_tokens(max_output_tokens)
        repairs = correction_limit(
            args.translation_system, args.reference_corrections, args.enable_correction
        )
        stop_on_failure = (
            args.translation_system == "staged"
            if args.stop_on_failure is None
            else args.stop_on_failure
        )
        validate_temperature(args.temperature)
        manifest = read_manifest(args.manifest, PROJECT_ROOT)
        provenance = check_manifest(manifest, PROJECT_ROOT)
        output = args.output_dir.resolve()
        output.mkdir(parents=True, exist_ok=False)
        write_json(output / "packet_validation.json", provenance)
        if not provenance["valid"]:
            print("Packet verification failed; inspect packet_validation.json.")
            return 2

        summary = {
            "started_at": datetime.now(timezone.utc).isoformat(),
            "split": manifest.get("split", "unspecified"),
            "selection_name": manifest.get("selection_name"),
            "selection_input": {
                "path": str(args.manifest),
                "sha256": hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
            },
            "independent_semantic_evaluation": False,
            "settings": {
                "provider": args.provider,
                "translation_system": args.translation_system,
                "mode": "translate_only"
                if args.translation_only
                else "translate_then_verbalize",
                "translator_model_override": args.translator_model,
                "verbalizer_model_override": None
                if args.translation_only
                else args.verbalizer_model,
                "temperature": args.temperature,
                "max_output_tokens": max_output_tokens,
                "translator_prompt": system.prompt_versions.get("translator"),
                "translation_prompt_versions": system.prompt_versions,
                "reference_correction_prompt": REFERENCE_CORRECTION_PROMPT_VERSION,
                "verbalizer_prompt": None
                if args.translation_only
                else VERBALIZER_PROMPT_VERSION,
                "prompt_style": args.prompt_style,
                "output_mode": "schema",
                "reference_corrections": repairs,
                "enable_correction": repairs > 0,
                "stop_on_failure": stop_on_failure,
            },
            "cases": [],
            "usage": combine_usage([]),
            "not_run_packet_ids": [entry["packet_id"] for entry in manifest["entries"]],
        }
        write_json(output / "summary.json", summary)

        for entry in manifest["entries"]:
            print("START " + entry["packet_id"], flush=True)
            result = execute(
                provider=args.provider,
                translation_system=args.translation_system,
                packet_file=PROJECT_ROOT / entry["packet_path"],
                output_dir=output / entry["packet_id"],
                env_file=args.env_file,
                translator_model=args.translator_model,
                verbalizer_model=args.verbalizer_model,
                temperature=args.temperature,
                max_output_tokens=max_output_tokens,
                prompt_style=args.prompt_style,
                reference_corrections=repairs,
                translation_only=args.translation_only,
            )
            run = read_json(result.output_dir / "run.json")
            row = {
                "packet_id": entry["packet_id"],
                "case_label": entry["case_label"],
                "run_path": result.output_dir.relative_to(output).as_posix(),
                "status": result.status,
                "mode": run.get("mode"),
                "translation_system": run.get("translation_system"),
                "schema_version": run.get("schema_version"),
                "translation_outcome": result.translation_outcome,
                "reconstruction_outcome": run.get("reconstruction_outcome"),
                "requested_models": run.get("requested_models"),
                "failure_category": result.failure_category,
                "corrections": run["corrections"],
                "accepted_representation": run["validation"]["accepted_representation"],
                "artifacts": run.get("artifacts", {}),
                "usage": run.get("usage") or summarize_usage(run.get("stages", {})),
            }
            summary["cases"].append(row)
            summary["not_run_packet_ids"].remove(entry["packet_id"])
            summary["usage"] = combine_usage(
                case["usage"] for case in summary["cases"]
            )
            write_json(output / "summary.json", summary)
            print(json.dumps(row, ensure_ascii=False), flush=True)
            if stop_on_failure and result.exit_code != 0:
                summary["stopped_after_packet_id"] = entry["packet_id"]
                break

        summary["finished_at"] = datetime.now(timezone.utc).isoformat()
        write_json(output / "summary.json", summary)
        complete = not summary["not_run_packet_ids"] and all(
            row["status"] == "completed" for row in summary["cases"]
        )
        return 0 if complete else 2
    except (InputError, OSError) as error:
        category = str(error) if isinstance(error, InputError) else "batch_io_failure"
        print(json.dumps({"status": "failed", "category": category}))
        return 2
