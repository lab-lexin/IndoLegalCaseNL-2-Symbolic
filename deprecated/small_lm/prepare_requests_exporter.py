"""Export existing direct-translator prompts as a recorded inference request batch."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from ..errors import InputError
from ..packets import check_manifest, translator_input
from ..prompts.common import PROMPT_STYLES
from ..representation.schema import read_json
from ..translation.direct.prompts import compile_translator
from .recording import write_json

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = PROJECT_ROOT / "deprecated/data/selection_manifest_substantive.json"


def fingerprint(value: object) -> str:
    """Retain the diagnostic export's original canonical hash format."""
    encoded = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def prepare_requests(
    manifest: Path,
    output: Path,
    *,
    limit: int = 5,
    prompt_style: str = "few-shot",
) -> dict:
    """Verify the selected packets and reuse the main compiler without calling a model."""
    source = read_json(manifest)
    if not isinstance(source, dict) or not isinstance(source.get("entries"), list):
        raise InputError("invalid_selection_manifest")
    if not 1 <= limit <= len(source["entries"]):
        raise InputError("request_limit_outside_manifest")
    if prompt_style not in PROMPT_STYLES:
        raise InputError("invalid_prompt_style")
    selected = {**source, "entries": source["entries"][:limit]}
    output = output.resolve()
    previous_mask = os.umask(0o077)
    try:
        # A fresh directory preserves previous exports and their source identities.
        output.mkdir(parents=True, exist_ok=False, mode=0o700)
        record = {
            "kind": "spo_direct_request_preparation_v1",
            "status": "preparing",
            "started_at": datetime.now(timezone.utc).isoformat(),
            "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
            "selection_policy": "first_n_entries_in_manifest_order",
            "translation_system": "direct",
            "prompt_style": prompt_style,
            "generation_settings": "selected_by_inference_profile",
            "validation_and_correction": "not_run",
            "model_calls": 0,
            "requests": [],
        }
        write_json(output / "preparation.json", record)
        try:
            write_json(output / "selection_manifest.json", selected)
            provenance = check_manifest(selected, PROJECT_ROOT)
            write_json(output / "packet_validation.json", provenance)
            if not provenance["valid"]:
                raise InputError("selected_packet_verification_failed")
            prompts = output / "prompts"
            prompts.mkdir(mode=0o700)
            requests = []
            for entry in selected["entries"]:
                packet_path = PROJECT_ROOT / entry["packet_path"]
                packet = read_json(packet_path)
                request_id = packet["packet_id"] + "_translation"
                if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", request_id):
                    raise InputError("invalid_prepared_request_id")
                # These are the same input projection and compiler used by direct/.
                projected = translator_input(packet)
                compiled = compile_translator(projected, style=prompt_style)
                messages = [
                    {"role": "system", "content": compiled.instructions},
                    {"role": "user", "content": compiled.user_payload},
                ]
                requests.append(
                    {
                        "id": request_id,
                        "case_id": packet["case_id"],
                        "stage": "translator",
                        "messages": messages,
                    }
                )
                (prompts / (request_id + ".md")).write_text(
                    compiled.readable(), encoding="utf-8"
                )
                record["requests"].append(
                    {
                        "id": request_id,
                        "packet_id": packet["packet_id"],
                        "case_id": packet["case_id"],
                        "case_label": entry.get("case_label"),
                        "packet_path": entry["packet_path"],
                        "packet_sha256": hashlib.sha256(
                            packet_path.read_bytes()
                        ).hexdigest(),
                        "projected_input_sha256": fingerprint(projected),
                        "messages_sha256": fingerprint(messages),
                        "prompt": compiled.metadata(),
                        "instruction_characters": len(compiled.instructions),
                        "user_characters": len(compiled.user_payload),
                    }
                )
            bundle = {"requests": requests}
            write_json(output / "prepared_requests.json", bundle)
            record.update(
                status="prepared",
                request_count=len(requests),
                prepared_requests_sha256=fingerprint(bundle),
            )
        except BaseException as error:
            record.update(
                status="interrupted"
                if isinstance(error, KeyboardInterrupt)
                else "failed",
                failure_category=str(error)
                if isinstance(error, InputError)
                else "preparation_" + type(error).__name__,
            )
            raise
        finally:
            record["finished_at"] = datetime.now(timezone.utc).isoformat()
            write_json(output / "preparation.json", record)
    finally:
        os.umask(previous_mask)
    return record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--prompt-style", choices=PROMPT_STYLES, default="few-shot")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        record = prepare_requests(
            args.manifest,
            args.output_dir,
            limit=args.limit,
            prompt_style=args.prompt_style,
        )
    except KeyboardInterrupt:
        print("Request preparation interrupted.", file=sys.stderr)
        return 130
    except (InputError, OSError, ValueError, TypeError, KeyError) as error:
        category = (
            str(error)
            if isinstance(error, InputError)
            else "preparation_" + type(error).__name__
        )
        print("Request preparation failed: " + category, file=sys.stderr)
        return 2
    print(
        "Prepared requests: "
        + str(args.output_dir.resolve() / "prepared_requests.json")
    )
    print("Cases: " + ", ".join(row["packet_id"] for row in record["requests"]))
    print("Prompt style: " + record["prompt_style"] + "; model calls: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
