"""Export an adapter without loading weights, or explicitly merge on a GPU."""

from __future__ import annotations

import shutil
from pathlib import Path

from spo_legal.representation.schema import read_json
from training.common import (
    fresh_directory,
    now,
    path,
    require,
    sha256,
    verify_files,
    write_json,
)


def export(
    run_directory: str,
    output_directory: str,
    *,
    checkpoint: str | None = None,
    merge: bool = False,
) -> Path:
    run, output = path(run_directory), path(output_directory)
    cfg = read_json(run / "resolved_config.json")
    status = read_json(run / "status.json")
    require(
        status["status"] in ("completed", "interrupted"),
        "Export a terminal training run, not an active or failed run",
    )
    selection = read_json(run / "selection.json") if checkpoint is None else None
    require(
        checkpoint is not None or bool(selection.get("checkpoint")),
        "No checkpoint was selected",
    )
    source = path(checkpoint or selection["checkpoint"])
    require(
        source.is_relative_to(run / "checkpoints"),
        "Export a checkpoint belonging to this run",
    )
    require((source / "trainer_state.json").is_file(), "Incomplete training checkpoint")
    required = ("adapter_model.safetensors", "adapter_config.json")
    for name in required:
        require((source / name).is_file(), f"Missing adapter artifact: {name}")
    tokenized = path(cfg["data"]["tokenized"])
    token_manifest = read_json(tokenized / "manifest.json")
    verify_files(tokenized, token_manifest)
    contract = read_json(run / "run_manifest.json")["contract"]
    require(
        sha256(tokenized / "manifest.json") == contract["tokenized_manifest_sha256"],
        "Tokenized dataset differs from the training run",
    )
    prepared = path(cfg["data"]["prepared"])
    require(
        sha256(prepared / "manifest.json")
        == token_manifest["prepared_manifest_sha256"],
        "Prepared dataset differs from the profiled data",
    )
    verify_files(prepared, read_json(prepared / "manifest.json"))
    fresh_directory(output)
    if merge:
        import torch
        from peft import PeftModel
        from transformers import AutoTokenizer

        from training.train import load_base

        require(
            torch.cuda.is_available(),
            "Merged export requires an explicitly available CUDA device",
        )
        model = PeftModel.from_pretrained(load_base(cfg), source)
        model = model.merge_and_unload()
        model.save_pretrained(output, safe_serialization=True, max_shard_size="4GB")
        tokenizer = AutoTokenizer.from_pretrained(
            tokenized / "tokenizer", local_files_only=True
        )
        tokenizer.save_pretrained(output)
    else:
        for name in required:
            shutil.copy2(source / name, output / name)
        for file in (tokenized / "tokenizer").iterdir():
            if file.is_file():
                shutil.copy2(file, output / file.name)
    for name in ("resolved_config.json", "dataset_manifest.json", "environment.json"):
        shutil.copy2(run / name, output / name)
    for name in ("student_prompt.json",):
        shutil.copy2(prepared / name, output / name)
    files = {file.name: sha256(file) for file in output.iterdir() if file.is_file()}
    write_json(
        output,
        "export_manifest.json",
        {
            "status": "complete",
            "created_at": now(),
            "kind": "merged_bf16" if merge else "lora_adapter",
            "base_model": cfg["model"],
            "source_checkpoint": str(source),
            "selection": selection,
            "files": files,
            "inference_verified": False,
            "resume_training_from": "Original full training checkpoint, not this export.",
        },
    )
    return output
