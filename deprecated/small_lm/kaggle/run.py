"""Run one Qwen 4B setup case, then five development cases on the same model."""

# ruff: noqa: E402 -- direct script execution needs the checkout on sys.path first.

from __future__ import annotations

import argparse
import csv
import json
import platform
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError

EXPERIMENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = EXPERIMENT_DIR.parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from spo_legal.execution.layout import ARTIFACT_LAYOUT_VERSION, stage_file
from spo_legal.packets import check_manifest
from spo_legal.translation.direct.prompts import (
    TRANSLATOR_SCHEMA_VERSION,
    compile_translator,
)
from spo_legal.packets import (
    translator_input,
)
from spo_legal.errors import InputError
from spo_legal.representation.schema import parse_json, read_json, validate
from spo_legal.small_lm.kaggle.engine import (
    Server,
    digest,
    gpu_snapshot,
    prepare_engine,
    prepare_model,
    write_json,
)


def safe_failure(error: Exception) -> dict:
    """Retain useful categories without signed download URLs or credentials."""
    category = type(error).__name__
    if isinstance(error, (RuntimeError, InputError)) and re.fullmatch(
        r"[a-z0-9_]+", str(error)
    ):
        category = str(error)
    result = {"category": category}
    if isinstance(error, HTTPError):
        result["http_status"] = error.code
    if isinstance(error, subprocess.CalledProcessError):
        result["returncode"] = error.returncode
    return result


def validate_settings(settings: dict) -> None:
    """Reject unsupported policy changes instead of silently ignoring them."""
    expected_policy = {
        "thinking": False,
        "reference_corrections": 0,
        "verbalization": False,
        "constrained_decoding": False,
        "cache_prompt": False,
        "automatic_generation_retries": 0,
        "silent_prompt_truncation": False,
    }
    if settings.get("policy") != expected_policy:
        raise RuntimeError("unsupported_pilot_policy")
    if settings.get("schema_version") != TRANSLATOR_SCHEMA_VERSION:
        raise RuntimeError("prompt_schema_version_mismatch")
    if settings.get("prompt_style") not in ("few-shot", "zero-shot"):
        raise RuntimeError("invalid_prompt_style")
    model, engine = settings["model"], settings["engine"]
    for value, length in (
        (model["revision"], 40),
        (model["sha256"], 64),
        (engine["commit"], 40),
    ):
        if not isinstance(value, str) or not re.fullmatch(
            r"[a-f0-9]{" + str(length) + r"}", value
        ):
            raise RuntimeError("invalid_pinned_revision_or_hash")
    if Path(model["filename"]).name != model["filename"] or not model[
        "filename"
    ].endswith(".gguf"):
        raise RuntimeError("invalid_model_filename")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", model["repository"]):
        raise RuntimeError("invalid_model_repository")
    if engine["name"] != "llama.cpp" or engine["visible_devices"] != "0":
        raise RuntimeError("unsupported_pilot_device_profile")
    for key in (
        "context_size",
        "batch_size",
        "micro_batch_size",
        "build_jobs",
        "request_timeout_seconds",
        "startup_timeout_seconds",
    ):
        if type(engine[key]) is not int or engine[key] <= 0:
            raise RuntimeError("invalid_engine_limit")
    generation = settings["generation"]
    if (
        type(generation["n_predict"]) is not int
        or not 0 < generation["n_predict"] < engine["context_size"]
    ):
        raise RuntimeError("invalid_output_budget")
    if not 0 <= generation["temperature"] <= 2 or not 0 < generation["top_p"] <= 1:
        raise RuntimeError("invalid_sampling_settings")


class MemorySampler:
    """Sample device-wide GPU usage once a second during a single generation."""

    def __init__(self):
        self.done = threading.Event()
        self.samples = []
        self.errors = 0
        self.thread = threading.Thread(target=self._sample, daemon=True)

    def _sample(self):
        while not self.done.is_set():
            try:
                self.samples.append(
                    {
                        "elapsed_seconds": time.monotonic() - self.started,
                        "gpus": gpu_snapshot(),
                    }
                )
            except (OSError, ValueError, subprocess.SubprocessError):
                self.errors += 1
            self.done.wait(1)

    def __enter__(self):
        self.started = time.monotonic()
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.done.set()
        self.thread.join(timeout=20)

    def report(self) -> dict:
        peaks = {}
        for sample in self.samples:
            for device in sample["gpus"]:
                key = str(device["index"])
                peaks[key] = max(peaks.get(key, 0), device["used_mib"])
        return {
            "measurement": "sampled_device_wide_used_mib",
            "sampling_interval_seconds": 1,
            "includes_model_and_other_device_processes": True,
            "peak_used_mib_by_gpu": peaks,
            "samples": self.samples,
            "sampling_errors": self.errors,
        }


def run_case(server: Server, entry: dict, settings: dict, directory: Path) -> dict:
    """Preserve one initial response; structural errors do not trigger a repair."""
    directory.mkdir(parents=True, exist_ok=False)
    outcome = {
        "packet_id": entry["packet_id"],
        "status": "started",
        "mechanically_completed": False,
        "structurally_valid": False,
        "generation_attempted": False,
        "meaning_assessed": False,
        "artifact_layout_version": ARTIFACT_LAYOUT_VERSION,
        "schema_version": settings["schema_version"],
    }
    memory = None
    try:
        packet = read_json(PROJECT_ROOT / entry["packet_path"])
        prompt = compile_translator(packet, style=settings["prompt_style"])
        write_json(directory / stage_file("input", "packet.json"), packet)
        write_json(
            directory / stage_file("input", "translator_input.json"),
            translator_input(packet),
        )
        translation = directory / "02_translation"
        translation.mkdir()
        (translation / "system.txt").write_text(prompt.instructions, encoding="utf-8")
        (translation / "user.txt").write_text(prompt.user_payload, encoding="utf-8")
        (translation / "prompt.txt").write_text(prompt.readable(), encoding="utf-8")
        outcome["prompt"] = prompt.metadata()
        write_json(directory / "run.json", outcome)
        messages = [
            {"role": "system", "content": prompt.instructions},
            {"role": "user", "content": prompt.user_payload},
        ]
        # The server uses the embedded GGUF template and its fixed thinking-off setting.
        write_json(translation / "messages.json", {"messages": messages})
        rendered = server.request("/apply-template", {"messages": messages})
        text = rendered.get("prompt")
        if not isinstance(text, str) or not text:
            raise RuntimeError("empty_rendered_chat_template")
        (translation / "rendered_prompt.txt").write_text(text, encoding="utf-8")
        tokenization = server.request(
            "/tokenize", {"content": text, "add_special": False, "parse_special": True}
        )
        tokens = tokenization.get("tokens")
        if (
            not isinstance(tokens, list)
            or not tokens
            or any(type(token) is not int for token in tokens)
        ):
            raise RuntimeError("invalid_tokenization_response")
        write_json(translation / "prompt_tokens.json", tokenization)
        outcome["input_tokens"] = len(tokens)
        if (
            len(tokens) + settings["generation"]["n_predict"] + 8
            > settings["engine"]["context_size"]
        ):
            raise RuntimeError("prompt_and_output_budget_exceed_context")
        request = {
            **settings["generation"],
            "prompt": tokens,
            "stream": False,
            "cache_prompt": False,
            "return_tokens": True,
            "n_keep": -1,
        }
        write_json(translation / "request.json", request)
        started = time.monotonic()
        outcome["generation_attempted"] = True
        write_json(directory / "run.json", outcome)
        memory = MemorySampler()
        try:
            with memory:
                response = server.request(
                    "/completion", request, translation / "response.json"
                )
        finally:
            outcome["generation_wall_seconds"] = time.monotonic() - started
        content = response.get("content")
        if not isinstance(content, str):
            raise RuntimeError("missing_completion_content")
        (translation / "response.txt").write_text(content, encoding="utf-8")
        outcome["stop_type"] = response.get("stop_type")
        outcome["timings"] = response.get("timings", {})
        outcome["context_truncated"] = response.get("truncated")
        outcome["mechanically_completed"] = (
            bool(content.strip())
            and response.get("stop_type") in ("eos", "word")
            and response.get("truncated") is False
        )
        try:
            representation = parse_json(content)
            report = validate(
                representation, expected_version=settings["schema_version"]
            )
            write_json(translation / "representation.json", representation)
        except (InputError, ValueError) as error:
            report = {
                "valid": False,
                "meaning_assessed": False,
                "errors": [{"code": str(error)}],
            }
        write_json(translation / "validation.json", report)
        outcome["structurally_valid"] = report["valid"]
        if outcome["mechanically_completed"] and report["valid"]:
            final = directory / "05_final"
            final.mkdir()
            for filename in ("representation.json", "validation.json"):
                shutil.copyfile(translation / filename, final / filename)
            outcome["status"] = "completed"
        else:
            outcome["status"] = (
                "invalid_structure"
                if outcome["mechanically_completed"]
                else "incomplete_generation"
            )
    except Exception as error:
        outcome["status"] = "failed"
        outcome["failure"] = safe_failure(error)
        write_json(directory / "failure.json", outcome["failure"])
    finally:
        if memory is not None:
            write_json(directory / "02_translation" / "memory.json", memory.report())
            outcome["peak_used_mib_by_gpu"] = memory.report()["peak_used_mib_by_gpu"]
        write_json(directory / "run.json", outcome)
    print(
        json.dumps({"packet_id": outcome["packet_id"], "status": outcome["status"]}),
        flush=True,
    )
    return outcome


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--settings", type=Path, default=EXPERIMENT_DIR / "settings.json"
    )
    parser.add_argument("--stage", choices=("first", "five", "first-then-five"))
    parser.add_argument("--work-dir", type=Path, default=EXPERIMENT_DIR / "work")
    parser.add_argument("--cache-dir", type=Path)
    arguments = parser.parse_args()
    settings = read_json(arguments.settings)
    validate_settings(settings)
    stage = arguments.stage or settings["stage"]
    if stage not in ("first", "five", "first-then-five"):
        raise RuntimeError("invalid_stage")
    settings["stage"] = stage
    work = arguments.work_dir.resolve()
    cache = arguments.cache_dir.resolve() if arguments.cache_dir else work / "cache"
    stamp = (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        + "_"
        + uuid.uuid4().hex[:8]
    )
    output = work / "runs" / stamp
    output.mkdir(parents=True, exist_ok=False)
    summary = {
        "experiment_version": settings["experiment_version"],
        "stage": stage,
        "status": "preparing",
        "model": settings["model"],
        "source_settings_sha256": digest(arguments.settings),
        "cases": [],
        "meaning_assessed": False,
    }
    write_json(output / "settings.json", settings)
    summary["settings_sha256"] = digest(output / "settings.json")
    write_json(output / "summary.json", summary)
    try:
        manifest = read_json(PROJECT_ROOT / settings["manifest"])
        report = check_manifest(manifest, PROJECT_ROOT)
        write_json(output / "packet_validation.json", report)
        write_json(output / "selection_manifest.json", manifest)
        if not report["valid"] or len(manifest["entries"]) != 5:
            raise RuntimeError("invalid_five_case_manifest")
        entries = manifest["entries"]
        pilot = next(
            (
                entry
                for entry in entries
                if entry["packet_id"] == settings["first_packet_id"]
            ),
            None,
        )
        if pilot is None:
            raise RuntimeError("first_packet_not_in_manifest")
        devices = gpu_snapshot()
        if (
            not devices
            or settings["engine"]["required_gpu_name"] not in devices[0]["name"]
        ):
            raise RuntimeError("unexpected_gpu_for_t4_profile")
        evidence = output / "engine"
        evidence.mkdir()
        write_json(
            output / "environment.json",
            {
                "python": sys.version,
                "platform": platform.platform(),
                "gpus_before_loading": devices,
                "precision_note": "Q8_0 model weights; f16 attention KV cache; internal operation datatypes are engine-managed, not uniformly 8-bit or FP16.",
            },
        )
        started = time.monotonic()
        print("Preparing pinned CUDA engine; see engine/build.log.", flush=True)
        binary = prepare_engine(settings, cache, evidence)
        summary["engine_build_wall_seconds"] = time.monotonic() - started
        started = time.monotonic()
        print("Preparing pinned Q8_0 weights (download/hash verification).", flush=True)
        model = prepare_model(settings, cache)
        summary["model_preparation_wall_seconds"] = time.monotonic() - started
        started = time.monotonic()
        with Server(binary, model, settings, evidence) as server:
            summary["model_startup_wall_seconds"] = time.monotonic() - started
            summary["status"] = "running"
            write_json(
                output / "environment_after_loading.json", {"gpus": gpu_snapshot()}
            )
            if stage in ("first", "first-then-five"):
                result = run_case(
                    server, pilot, settings, output / "first" / pilot["packet_id"]
                )
                summary["cases"].append({"phase": "first", **result})
                write_json(output / "summary.json", summary)
                if not result["mechanically_completed"]:
                    raise RuntimeError("first_generation_did_not_complete")
            if stage in ("five", "first-then-five"):
                for entry in entries:
                    result = run_case(
                        server, entry, settings, output / "five" / entry["packet_id"]
                    )
                    summary["cases"].append({"phase": "five", **result})
                    write_json(output / "summary.json", summary)
                    # A transport/server failure may leave a generation running; do not resubmit.
                    if result["status"] == "failed":
                        raise RuntimeError("case_execution_failed_batch_stopped")
        summary["status"] = (
            "completed"
            if all(case["status"] == "completed" for case in summary["cases"])
            else "completed_with_translation_failures"
        )
    except Exception as error:
        summary["status"] = "failed"
        summary["failure"] = safe_failure(error)
        write_json(output / "failure.json", summary["failure"])
    finally:
        summary["attempted_generations"] = sum(
            case["generation_attempted"] for case in summary["cases"]
        )
        summary["requested_cases"] = {"first": 1, "five": 5, "first-then-five": 6}[
            stage
        ]
        summary["recorded_cases"] = len(summary["cases"])
        summary["phase_counts"] = {}
        for phase in ("first", "five"):
            cases = [case for case in summary["cases"] if case["phase"] == phase]
            summary["phase_counts"][phase] = {
                "recorded_cases": len(cases),
                "generation_attempts": sum(
                    case["generation_attempted"] for case in cases
                ),
                "complete_responses": sum(
                    case["mechanically_completed"] for case in cases
                ),
                "structurally_valid_responses": sum(
                    case["structurally_valid"] for case in cases
                ),
            }
        write_json(output / "summary.json", summary)
        with (output / "review.csv").open("w", encoding="utf-8", newline="") as handle:
            fields = [
                "phase",
                "packet_id",
                "status",
                "input_tokens",
                "output_tokens",
                "generation_wall_seconds",
                "decode_tokens_per_second",
                "gpu0_sampled_peak_mib",
                "source_passage_ids",
                "statement_ids",
                "omissions",
                "additions",
                "changed_meaning_or_referents",
                "qualifications_and_grounds",
                "reviewer",
                "notes",
            ]
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            for case in summary["cases"]:
                row = {key: case.get(key, "") for key in fields}
                row["output_tokens"] = case.get("timings", {}).get("predicted_n", "")
                row["decode_tokens_per_second"] = case.get("timings", {}).get(
                    "predicted_per_second", ""
                )
                row["gpu0_sampled_peak_mib"] = case.get("peak_used_mib_by_gpu", {}).get(
                    "0", ""
                )
                writer.writerow(row)
    print(json.dumps({"status": summary["status"], "output": str(output)}), flush=True)
    return 0 if summary["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
