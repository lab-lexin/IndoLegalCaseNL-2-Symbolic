"""Explicit generation-prefix/response tokenization, without target truncation."""

from __future__ import annotations

import math
import re

from training.common import config, fingerprint, require


def training_config(file: str) -> dict:
    keys = {
        "format_version",
        "model",
        "data",
        "run",
        "lora",
        "optimization",
        "execution",
        "validation",
        "checkpoint",
        "seed",
        "resources",
    }
    cfg = config(file, keys, keys)
    fields = {
        "model": {"repository", "revision", "cache_dir", "local_files_only"},
        "resources": {
            "serving_workspace",
            "min_available_gib_before_start",
            "min_available_gib_while_running",
            "critical_available_gib",
            "min_disk_free_gib",
            "sample_interval_seconds",
            "low_memory_samples_before_stop",
            "stop_grace_seconds",
            "max_cuda_memory_fraction",
        },
        "data": {
            "prepared",
            "tokenized",
            "max_length",
            "overflow_policy",
            "train_limit",
            "validation_limit",
        },
        "run": {"output", "purpose", "resume_from_checkpoint", "initialize_adapter"},
        "lora": {"scope", "r", "lora_alpha", "lora_dropout"},
        "execution": {"attention_implementation", "gradient_checkpointing"},
        "validation": {"strategy", "interval"},
        "checkpoint": {"interval", "keep"},
        "optimization": {
            "learning_rate",
            "optim",
            "weight_decay",
            "lr_scheduler_type",
            "warmup_ratio",
            "max_grad_norm",
            "per_device_train_batch_size",
            "gradient_accumulation_steps",
            "num_train_epochs",
            "max_steps",
            "logging_steps",
        },
    }
    for name, expected in fields.items():
        actual = set(cfg[name]) if isinstance(cfg[name], dict) else set()
        if name == "execution":
            actual = actual - {"backend"}
        require(
            isinstance(cfg[name], dict) and actual == expected,
            f"Expected configuration fields for {name}: {sorted(expected)}",
        )
    require(
        cfg["execution"].get("backend", "transformers") in ("transformers", "unsloth"),
        "Unknown training backend",
    )
    for name in ("learning_rate", "num_train_epochs", "max_grad_norm"):
        value = cfg["optimization"][name]
        require(
            type(value) in (int, float) and math.isfinite(value) and value > 0,
            f"{name} must be finite and positive",
        )
    require(
        type(cfg["optimization"]["max_steps"]) is int
        and (
            cfg["optimization"]["max_steps"] == -1
            or cfg["optimization"]["max_steps"] > 0
        ),
        "max_steps must be -1 or a positive update budget",
    )
    require(0 <= cfg["optimization"]["warmup_ratio"] < 1, "Invalid warm-up ratio")
    require(
        type(cfg["execution"]["gradient_checkpointing"]) is bool,
        "gradient_checkpointing must be boolean",
    )
    require(
        type(cfg["model"]["local_files_only"]) is bool,
        "local_files_only must be boolean",
    )
    require(
        cfg["lora"]["lora_alpha"] > 0 and 0 <= cfg["lora"]["lora_dropout"] < 1,
        "Invalid LoRA alpha/dropout",
    )
    require(
        re.fullmatch(r"[0-9a-f]{40}", cfg["model"]["revision"]) is not None,
        "Pin an immutable model revision",
    )
    require(
        cfg["model"]["repository"] == "Qwen/Qwen3.5-9B",
        "This initial training implementation targets Qwen/Qwen3.5-9B",
    )
    require(
        cfg["run"]["purpose"] in ("pilot", "training", "experiment"),
        "Invalid run purpose",
    )
    require(type(cfg["seed"]) is int, "seed must be an integer")
    require(
        type(cfg["data"]["max_length"]) is int and cfg["data"]["max_length"] > 0,
        "max_length must be a positive integer",
    )
    require(
        cfg["data"]["overflow_policy"] in ("error", "exclude"),
        "Invalid overflow policy",
    )
    require(
        cfg["validation"]["strategy"] in ("none", "steps", "per_epoch"),
        "Invalid validation strategy",
    )
    require(
        cfg["run"]["purpose"] != "experiment"
        or cfg["validation"]["strategy"] == "steps",
        "An experiment requires validation-based checkpoint selection",
    )
    # A new stage (initialize_adapter) may also resume its own checkpoint: the resume
    # contract keeps initialize_adapter and the parent adapter hashes, and train()
    # requires the checkpoint to belong to this run's output directory.
    for name in ("per_device_train_batch_size", "gradient_accumulation_steps"):
        require(
            type(cfg["optimization"][name]) is int and cfg["optimization"][name] > 0,
            f"{name} must be a positive integer",
        )
    per_epoch = cfg["validation"]["strategy"] == "per_epoch"
    keep = cfg["checkpoint"]["keep"]
    require(
        cfg["checkpoint"]["interval"] > 0
        and ((keep is None) if per_epoch else (type(keep) is int and keep >= 2)),
        "Use a positive save interval and retain at least two checkpoints "
        "(per_epoch validation keeps all of them: keep null)",
    )
    if per_epoch:
        # The interval is the number of loss checks per epoch. The loss only monitors:
        # the checkpoint is chosen later, by generation on the validation inputs.
        require(
            type(cfg["validation"]["interval"]) is int
            and cfg["validation"]["interval"] > 0
            and type(cfg["optimization"]["num_train_epochs"]) is int
            and cfg["optimization"]["max_steps"] == -1,
            "per_epoch validation needs whole epochs, a positive number of checks "
            "per epoch and no max_steps",
        )
    if cfg["validation"]["strategy"] == "steps":
        require(
            cfg["validation"]["interval"] == cfg["checkpoint"]["interval"],
            "Use matching evaluation/save intervals for best-loss selection",
        )
    require("r" in cfg["lora"] and cfg["lora"]["r"] > 0, "LoRA rank must be positive")
    require(cfg["lora"]["scope"] == "language_linear", "Unsupported adapter scope")
    limits = cfg["resources"]
    for key, value in limits.items():
        if key != "serving_workspace":
            require(
                type(value) in (int, float) and math.isfinite(value) and value > 0,
                f"Resource limit must be finite and positive: {key}",
            )
    require(
        type(limits["serving_workspace"]) is str and bool(limits["serving_workspace"]),
        "Missing serving workspace",
    )
    require(
        0 < limits["max_cuda_memory_fraction"] <= 1, "Invalid CUDA allocator fraction"
    )
    require(
        limits["min_available_gib_before_start"]
        > limits["min_available_gib_while_running"]
        > limits["critical_available_gib"],
        "Require start reserve > running reserve > emergency reserve",
    )
    require(
        type(limits["low_memory_samples_before_stop"]) is int,
        "Low memory sample count must be an integer",
    )
    return cfg


def milestones(total_updates: int, cfg: dict) -> dict[int, float]:
    """Updates at which per_epoch validation runs and a checkpoint is saved."""
    epochs = cfg["optimization"]["num_train_epochs"]
    checks = cfg["validation"]["interval"] * epochs
    return {
        math.ceil(total_updates * index / checks): epochs * index / checks
        for index in range(1, checks + 1)
    }


def load_tokenizer(cfg: dict):
    """Load tokenizer assets only; model weights are not used during profiling."""
    from transformers import AutoTokenizer

    from training.common import path

    model = cfg["model"]
    tokenizer = AutoTokenizer.from_pretrained(
        model["repository"],
        revision=model["revision"],
        trust_remote_code=False,
        cache_dir=str(path(model["cache_dir"])) if model.get("cache_dir") else None,
        local_files_only=model.get("local_files_only", True),
    )
    require(bool(tokenizer.chat_template), "Pinned tokenizer has no chat template")
    tokenizer.padding_side = "right"
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    require(tokenizer.pad_token_id is not None, "Tokenizer needs a padding token")
    return tokenizer


def tokenizer_identity(tokenizer, cfg: dict) -> dict:
    value = {
        "repository": cfg["model"]["repository"],
        "revision": cfg["model"]["revision"],
        "chat_template": tokenizer.chat_template,
        "added_vocab": tokenizer.get_added_vocab(),
        "pad_token_id": tokenizer.pad_token_id,
        "end_turn_token": "<|im_end|>",
        "enable_thinking": False,
        "policy": "generation_prefix_then_response_then_end_turn_v1",
    }
    return {"sha256": fingerprint(value), **value}


def encode(example: dict, tokenizer) -> tuple[dict, dict]:
    """Use the same non-thinking generation prefix at training and inference.

    Encode prompt and continuation separately to make the loss boundary exact.
    No model reasoning trace is supervised. The end-of-turn token is supervised.
    """
    require(
        len(example["completion"]) == 1
        and example["completion"][0]["role"] == "assistant",
        "Expected one final-SR assistant completion",
    )
    prompt_ids = tokenizer.apply_chat_template(
        example["prompt"],
        tokenize=True,
        return_dict=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )
    require(
        isinstance(prompt_ids, list) and bool(prompt_ids),
        "Invalid chat-template token output",
    )
    text = example["completion"][0]["content"]
    response_ids = tokenizer.encode(text, add_special_tokens=False)
    end_id = tokenizer.convert_tokens_to_ids("<|im_end|>")
    require(
        isinstance(end_id, int) and end_id != tokenizer.unk_token_id,
        "Expected Qwen end-of-turn token",
    )
    require(
        bool(response_ids) and end_id not in response_ids,
        "Empty response or embedded end-of-turn token",
    )
    ids = prompt_ids + response_ids + [end_id]
    labels = [-100] * len(prompt_ids) + response_ids + [end_id]
    return {"input_ids": ids, "attention_mask": [1] * len(ids), "labels": labels}, {
        "packet_id": example["packet_id"],
        "prompt_tokens": len(prompt_ids),
        "response_tokens": len(response_ids) + 1,
        "total_tokens": len(ids),
    }
