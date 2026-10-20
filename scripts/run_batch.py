"""Run one manifest-based development batch in a new, explicitly named directory."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Direct script execution uses this checkout, without sibling-project imports.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from spo_legal.gemini import DEFAULT_TEMPERATURE, validate_temperature  # noqa: E402
from spo_legal.packets import check_manifest  # noqa: E402
from spo_legal.pipeline import execute, write_json  # noqa: E402
from spo_legal.prompts import (  # noqa: E402
    REFERENCE_CORRECTION_PROMPT_VERSION,
    TRANSLATOR_PROMPT_VERSION,
    VERBALIZER_PROMPT_VERSION,
)
from spo_legal.schema import InputError, read_json  # noqa: E402
from spo_legal.usage import combine_usage, summarize_usage  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    """Verify prepared packets, then retain every run and a batch summary."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--manifest", type=Path, default=PROJECT_ROOT / "data/selection_manifest.json"
    )
    parser.add_argument("--env-file", type=Path)
    parser.add_argument("--translator-model")
    parser.add_argument("--verbalizer-model")
    parser.add_argument(
        "--translation-only",
        action="store_true",
        help="Save validated SRs without reconstruction or a verbalizer model",
    )
    parser.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE)
    parser.add_argument(
        "--prompt-style", choices=("zero-shot", "few-shot"), default="few-shot"
    )
    parser.add_argument(
        "--reference-corrections", type=int, choices=(0, 1, 2), default=2
    )
    args = parser.parse_args(argv)

    try:
        validate_temperature(args.temperature)
        manifest = read_json(args.manifest)
        provenance = check_manifest(manifest, PROJECT_ROOT)
        output = args.output_dir.resolve()
        output.mkdir(parents=True, exist_ok=False)
        write_json(output / "packet_validation.json", provenance)
        if not provenance["valid"]:
            print("Packet verification failed; inspect packet_validation.json.")
            return 2

        summary = {
            "started_at": datetime.now(timezone.utc).isoformat(),
            "split": "development",
            "independent_semantic_evaluation": False,
            "settings": {
                "mode": "translate_only"
                if args.translation_only
                else "translate_then_verbalize",
                "translator_model_override": args.translator_model,
                "verbalizer_model_override": None
                if args.translation_only
                else args.verbalizer_model,
                "temperature": args.temperature,
                "translator_prompt": TRANSLATOR_PROMPT_VERSION,
                "reference_correction_prompt": REFERENCE_CORRECTION_PROMPT_VERSION,
                "verbalizer_prompt": None
                if args.translation_only
                else VERBALIZER_PROMPT_VERSION,
                "prompt_style": args.prompt_style,
                "output_mode": "schema",
                "reference_corrections": args.reference_corrections,
            },
            "cases": [],
            "usage": combine_usage([]),
        }
        write_json(output / "summary.json", summary)

        for entry in manifest["entries"]:
            print("START " + entry["packet_id"], flush=True)
            result = execute(
                provider="gemini",
                packet_file=PROJECT_ROOT / entry["packet_path"],
                output_dir=output / entry["packet_id"],
                env_file=args.env_file,
                translator_model=args.translator_model,
                verbalizer_model=args.verbalizer_model,
                temperature=args.temperature,
                prompt_style=args.prompt_style,
                reference_corrections=args.reference_corrections,
                translation_only=args.translation_only,
            )
            run = read_json(result.output_dir / "run.json")
            row = {
                "packet_id": entry["packet_id"],
                "case_label": entry["case_label"],
                "run_path": result.output_dir.relative_to(output).as_posix(),
                "status": result.status,
                "mode": run.get("mode"),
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
            summary["usage"] = combine_usage(
                case["usage"] for case in summary["cases"]
            )
            write_json(output / "summary.json", summary)
            print(json.dumps(row, ensure_ascii=False), flush=True)

        summary["finished_at"] = datetime.now(timezone.utc).isoformat()
        write_json(output / "summary.json", summary)
        return 0 if all(row["status"] == "completed" for row in summary["cases"]) else 2
    except (InputError, OSError) as error:
        category = str(error) if isinstance(error, InputError) else "batch_io_failure"
        print(json.dumps({"status": "failed", "category": category}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
