"""Explicit CLI operations for packet checks, translation, and reconstruction."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from spo_legal.diagnostics import failure_hint
from spo_legal.errors import InputError
from spo_legal.execution.runners.case import execute
from spo_legal.models.contracts import DEFAULT_REQUEST_TIMEOUT, DEFAULT_TEMPERATURE
from spo_legal.models.generation import read_generation_controls
from spo_legal.models.runtime import MODEL_PROVIDERS
from spo_legal.packets import check_manifest, check_packet, read_manifest
from spo_legal.prompts.common import PROMPT_STYLES
from spo_legal.representation.schema import read_json, validate
from spo_legal.translation.registry import TRANSLATION_SYSTEMS


def main(argv: list[str] | None = None) -> int:
    """Parse one explicit operation and return a machine-usable success/failure code."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description="Explicit judicial reasoning → SPO → source-free reconstruction"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    checker = commands.add_parser("validate", help="Structural checks only")
    checker.add_argument("file", type=Path)

    packet_checker = commands.add_parser(
        "check-packets",
        help="Verify source hashes, exact line/column slices, and manifest consistency",
    )
    selection = packet_checker.add_mutually_exclusive_group(required=True)
    selection.add_argument("--manifest", type=Path)
    selection.add_argument("--packet", type=Path)
    packet_checker.add_argument("--project-root", type=Path, default=Path("."))

    runner = commands.add_parser(
        "run", help="Translate one packet, validate, then verbalize"
    )
    translator = commands.add_parser(
        "translate", help="Translate one packet, validate/repair, and save SR only"
    )
    for command in (runner, translator):
        command.add_argument("--packet", type=Path, required=True)
        command.add_argument(
            "--representation",
            type=Path,
            help="Required supplied representation for fixture runs",
        )
        command.add_argument("--translator-model")
        command.add_argument(
            "--translation-system",
            choices=TRANSLATION_SYSTEMS,
            default="direct",
            help="Translation procedure: direct SR, direct_compiled trees, or five-call staged",
        )
        command.add_argument(
            "--prompt-style",
            choices=PROMPT_STYLES,
            default="few-shot",
            help="Translator demonstrations; default few-shot",
        )
        command.add_argument(
            "--validation-mode", choices=("strict", "observe"), default="strict",
            help="Staged inspection: retain usable validation failures and attempt final SR",
        )
        command.add_argument(
            "--output-mode",
            choices=("schema", "json"),
            default="schema",
            help="Constrained schema output or explicit legacy JSON mode; default schema",
        )
        command.add_argument(
            "--reference-corrections",
            type=int,
            choices=(0, 1, 2),
            default=None,
            help="Final-SR reference repair budget; defaults: direct 2, direct_compiled/staged 0",
        )
        command.add_argument(
            "--correction",
            dest="enable_correction",
            action=argparse.BooleanOptionalAction,
            default=None,
            help="Enable/disable final-SR reference repair; staged defaults to disabled",
        )

    verbalizer = commands.add_parser(
        "verbalize", help="Verbalize a supplied representation without translation"
    )
    verbalizer.add_argument("--representation", type=Path, required=True)

    for command in (runner, translator, verbalizer):
        command.add_argument(
            "--provider", choices=("fixture", *MODEL_PROVIDERS), required=True
        )
        command.add_argument(
            "--env-file",
            type=Path,
            help="Load this env file explicitly; never auto-discovered",
        )
        command.add_argument(
            "--request-timeout",
            type=float,
            default=DEFAULT_REQUEST_TIMEOUT,
            help="Request deadline in seconds; default 90, Gemini maximum 120, endpoint maximum 86400",
        )
        command.add_argument(
            "--temperature",
            type=float,
            default=DEFAULT_TEMPERATURE,
            help="Sampling temperature for all model stages; default 1.0, range 0–2",
        )
        command.add_argument(
            "--output-dir",
            type=Path,
            default=Path("runs/development"),
            help="Experiment directory for a new timestamped run; default runs/development",
        )
        command.add_argument(
            "--max-output-tokens",
            type=int,
            default=None,
            help="Output ceiling per call; defaults: staged 24576, other modes 8192",
        )
        command.add_argument(
            "--connection-config",
            type=Path,
            help="Explicit connection/routing settings for chat_endpoint or openrouter",
        )
        command.add_argument(
            "--generation-config",
            type=Path,
            help="Optional thinking/sampling controls JSON; unsupported controls are rejected",
        )
    for command in (runner, verbalizer):
        command.add_argument("--verbalizer-model")
    args = parser.parse_args(argv)
    try:
        if args.command == "check-packets":
            if args.packet:
                report = check_packet(read_json(args.packet), args.project_root)
            else:
                report = check_manifest(
                    read_manifest(args.manifest, args.project_root), args.project_root
                )
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0 if report["valid"] else 2
        if args.command == "validate":
            try:
                report = validate(read_json(args.file))
            except InputError as exc:
                report = {
                    "valid": False,
                    "schema_version": None,
                    "errors": [{"path": "$", "code": str(exc)}],
                    "meaning_assessed": False,
                }
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0 if report["valid"] else 2
        result = execute(
            provider=args.provider,
            output_dir=args.output_dir,
            packet_file=getattr(args, "packet", None),
            representation_file=args.representation,
            env_file=args.env_file,
            translator_model=getattr(args, "translator_model", None),
            verbalizer_model=getattr(args, "verbalizer_model", None),
            verbalize_only=args.command == "verbalize",
            translation_only=args.command == "translate",
            request_timeout=args.request_timeout,
            prompt_style=getattr(args, "prompt_style", "few-shot"),
            output_mode=getattr(args, "output_mode", "schema"),
            temperature=args.temperature,
            max_output_tokens=args.max_output_tokens,
            reference_corrections=getattr(args, "reference_corrections", 0),
            enable_correction=getattr(args, "enable_correction", None),
            translation_system=getattr(args, "translation_system", "direct"),
            validation_mode=getattr(args, "validation_mode", "strict"),
            connection_file=args.connection_config,
            generation_controls=read_generation_controls(args.generation_config),
        )
        summary = {"status": result.status, "output_dir": str(result.output_dir)}
        if result.usage is not None:
            summary["usage"] = result.usage
        if getattr(result, "translation_outcome", None):
            summary["translation_outcome"] = result.translation_outcome
        if getattr(result, "failure_category", None):
            summary.update(category=result.failure_category, hint=result.failure_hint)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return result.exit_code
    except InputError as exc:
        print(
            json.dumps(
                {
                    "status": "failed",
                    "category": str(exc),
                    "hint": failure_hint(str(exc)),
                }
            )
        )
        return 2
    except (OSError, UnicodeError, ValueError, TypeError):
        print(json.dumps({"status": "failed", "category": "io_or_processing_failure"}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
