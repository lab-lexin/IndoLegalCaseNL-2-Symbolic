"""One standard BF16 LoRA run, with loss selection and full-state resume."""

from __future__ import annotations

import importlib.metadata
import json
import math
import os
import platform
import re
import signal
from pathlib import Path

from spo_legal.representation.schema import read_json
from training.common import (
    fingerprint,
    fresh_directory,
    now,
    path,
    read_lines,
    relative,
    require,
    sha256,
    verify_files,
    write_json,
)
from training.formatting import milestones, tokenizer_identity, training_config
from training.guard import configure_allocator


def load_base(cfg: dict, *, training: bool = False):
    """Retain the native multimodal checkpoint layout, but train text layers only."""
    import torch
    from transformers import Qwen3_5ForConditionalGeneration

    model = cfg["model"]
    if training and cfg["execution"].get("backend") == "unsloth":
        from huggingface_hub import snapshot_download
        from unsloth import FastModel

        # Unsloth's initial config probe does not consistently forward cache_dir.
        # Resolve our pinned cached snapshot first, without changing model weights.
        snapshot = snapshot_download(
            model["repository"],
            revision=model["revision"],
            cache_dir=str(path(model["cache_dir"])),
            local_files_only=True,
            allow_patterns=["*.json", "*.safetensors", "*.jinja", "*.txt", "*.model"],
        )

        base, _ = FastModel.from_pretrained(
            model_name=snapshot,
            revision=model["revision"],
            cache_dir=str(path(model["cache_dir"])),
            local_files_only=model["local_files_only"],
            max_seq_length=cfg["data"]["max_length"],
            dtype=torch.bfloat16,
            load_in_4bit=False,
            load_in_8bit=False,
            load_in_16bit=True,
            full_finetuning=False,
            auto_model=Qwen3_5ForConditionalGeneration,
            trust_remote_code=False,
            fast_inference=False,
            fix_tokenizer=False,
            use_gradient_checkpointing="unsloth"
            if cfg["execution"]["gradient_checkpointing"]
            else False,
        )
        return base
    return Qwen3_5ForConditionalGeneration.from_pretrained(
        model["repository"],
        revision=model["revision"],
        dtype=torch.bfloat16,
        trust_remote_code=False,
        low_cpu_mem_usage=True,
        cache_dir=str(path(model["cache_dir"])) if model.get("cache_dir") else None,
        local_files_only=model.get("local_files_only", True),
        attn_implementation=cfg["execution"]["attention_implementation"],
    )


def _environment(cfg: dict) -> dict:
    import torch

    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "packages": {
            name: importlib.metadata.version(name)
            for name in (
                "torch",
                "transformers",
                "trl",
                "peft",
                "datasets",
                "accelerate",
            )
            + (
                ("unsloth", "unsloth_zoo")
                if cfg["execution"].get("backend") == "unsloth"
                else ()
            )
        },
        "cuda": torch.version.cuda,
        "gpu": torch.cuda.get_device_name(0),
        "training_code": {
            file.name: sha256(file) for file in Path(__file__).parent.glob("*.py")
        },
    }


def _adapter_identity(directory: str | None, cfg: dict) -> dict | None:
    if not directory:
        return None
    source = path(directory)
    record = read_json(source / "adapter_config.json")
    require(
        record.get("base_model_name_or_path") == cfg["model"]["repository"],
        "Adapter belongs to another base model",
    )
    require(
        record.get("revision") == cfg["model"]["revision"], "Adapter revision mismatch"
    )
    require(
        record.get("r") == cfg["lora"]["r"]
        and record.get("lora_alpha") == cfg["lora"]["lora_alpha"]
        and record.get("lora_dropout") == cfg["lora"]["lora_dropout"],
        "New-stage LoRA settings must match the initial adapter",
    )
    return {
        "path": relative(source),
        "files": {
            name: sha256(source / name)
            for name in ("adapter_config.json", "adapter_model.safetensors")
        },
    }


def _load_parent_adapter(model, directory: Path) -> int:
    """Copy a saved adapter into freshly built LoRA modules of the same layout.

    Used by the Unsloth backend so a new stage keeps the first stage's exact LoRA
    construction (kernels and gradient checkpointing). Every saved tensor must land
    on a LoRA parameter, and every LoRA parameter must receive one.
    """
    from peft import set_peft_model_state_dict
    from safetensors.torch import load_file

    state = load_file(str(directory / "adapter_model.safetensors"))
    lora = [name for name, _ in model.named_parameters() if "lora_" in name]
    result = set_peft_model_state_dict(model, state)
    require(not result.unexpected_keys, "Initial adapter has tensors the LoRA layout lacks")
    require(
        not [key for key in result.missing_keys if "lora_" in key],
        "Initial adapter lacks LoRA tensors of this layout",
    )
    require(len(state) == len(lora), "Initial adapter and LoRA layout differ in size")
    return len(state)


def trainer_arguments(cfg: dict, *, evaluate_on_start: bool = False):
    """Validate the installed trainer API before loading model weights."""
    from dataclasses import fields

    from trl import SFTConfig

    evaluating = cfg["validation"]["strategy"] == "steps"
    optimization = dict(cfg["optimization"])
    # Transformers 5 accepts a fractional warmup_steps instead of warmup_ratio.
    if "warmup_ratio" not in {field.name for field in fields(SFTConfig)}:
        optimization["warmup_steps"] = optimization.pop("warmup_ratio")
    return SFTConfig(
        **optimization,
        output_dir=str(path(cfg["run"]["output"]) / "checkpoints"),
        bf16=True,
        fp16=False,
        seed=cfg["seed"],
        data_seed=cfg["seed"],
        gradient_checkpointing=cfg["execution"]["gradient_checkpointing"],
        gradient_checkpointing_kwargs={"use_reentrant": False},
        packing=False,
        max_length=None,
        loss_type="nll",
        dataset_kwargs={"skip_prepare_dataset": True},
        remove_unused_columns=False,
        prediction_loss_only=True,
        per_device_eval_batch_size=1,
        eval_strategy="steps" if evaluating else "no",
        eval_steps=cfg["validation"]["interval"] if evaluating else None,
        save_strategy="steps",
        save_steps=cfg["checkpoint"]["interval"],
        save_total_limit=cfg["checkpoint"]["keep"],
        save_only_model=False,
        load_best_model_at_end=evaluating,
        # per_epoch validation: RunRecords asks for the checks, loss selects nothing.
        eval_on_start=evaluate_on_start,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        report_to="none",
        dataloader_num_workers=0,
    )


def train(config_file: str) -> Path:
    cfg = training_config(config_file)
    # Unsloth must patch the training stack before importing Transformers/TRL.
    if cfg["execution"].get("backend") == "unsloth":
        import unsloth  # noqa: F401

    import torch
    from datasets import Dataset
    from peft import LoraConfig, PeftModel, get_peft_model
    from transformers import (
        AutoTokenizer,
        DataCollatorForSeq2Seq,
        TrainerCallback,
        set_seed,
    )
    from trl import SFTTrainer

    require(
        int(os.environ.get("WORLD_SIZE", "1")) == 1,
        "Distributed training is outside this initial implementation",
    )
    require(torch.cuda.is_available(), "Training requires a CUDA device")
    require(
        torch.cuda.device_count() == 1,
        "Initial implementation supports one visible GPU",
    )
    require(torch.cuda.is_bf16_supported(), "BF16 is unavailable on this device")
    allocator = configure_allocator(cfg)
    data_dir = path(cfg["data"]["tokenized"])
    manifest = read_json(data_dir / "manifest.json")
    verify_files(data_dir, manifest)
    require(
        manifest["model"] == cfg["model"], "Profile and training model settings differ"
    )
    require(
        manifest["data_policy"] == cfg["data"],
        "Data policy changed; create a fresh profile",
    )
    sets = {
        role: read_lines(data_dir / (role + ".jsonl"))
        for role in ("train", "validation")
    }
    require(bool(sets["train"]), "Training split is empty")
    per_epoch = cfg["validation"]["strategy"] == "per_epoch"
    evaluating = cfg["validation"]["strategy"] != "none"
    best_by_loss = evaluating and not per_epoch
    require(
        not evaluating or bool(sets["validation"]),
        "Validation examples are required",
    )
    validation_ids = read_json(data_dir / "validation_ids.json")
    for rows in sets.values():
        for row in rows:
            size = len(row["input_ids"])
            require(
                0 < size <= cfg["data"]["max_length"],
                "Training example exceeds declared length",
            )
            require(
                size == len(row["labels"]) == len(row["attention_mask"]),
                "Token fields differ in length",
            )
            require(
                any(x != -100 for x in row["labels"]),
                "Example has no supervised tokens",
            )
    output = path(cfg["run"]["output"])
    resume = cfg["run"].get("resume_from_checkpoint")
    parent = _adapter_identity(cfg["run"].get("initialize_adapter"), cfg)
    marks, total_updates, evaluate_on_start = {}, None, False
    if per_epoch:
        total_updates = cfg["optimization"]["num_train_epochs"] * math.ceil(
            math.ceil(
                len(sets["train"]) / cfg["optimization"]["per_device_train_batch_size"]
            )
            / cfg["optimization"]["gradient_accumulation_steps"]
        )
        marks = milestones(total_updates, cfg)
        # A fresh run starts with the loss before training. A resume adds a check only
        # when a stop saved its milestone but skipped the evaluation.
        evaluate_on_start = resume is None
        if resume is not None:
            step = int(path(resume).name.rsplit("-", 1)[1])
            summary = output / "eval_summary.jsonl"
            done = (
                {row["step"] for row in read_lines(summary)}
                if summary.exists()
                else set()
            )
            evaluate_on_start = step in marks and step not in done
    arguments = trainer_arguments(cfg, evaluate_on_start=evaluate_on_start)
    contract_cfg = json.loads(json.dumps(cfg))
    contract_cfg["run"]["resume_from_checkpoint"] = None
    contract = {
        "configuration": contract_cfg,
        "tokenized_manifest_sha256": sha256(data_dir / "manifest.json"),
        "initial_adapter": parent,
    }
    environment = _environment(cfg)
    contract["training_code"] = environment["training_code"]
    identity = fingerprint(contract)
    if resume:
        checkpoint = path(resume)
        require(
            checkpoint.is_relative_to(output / "checkpoints"),
            "Resume must use this run's checkpoint",
        )
        for name in (
            "trainer_state.json",
            "optimizer.pt",
            "scheduler.pt",
            "adapter_model.safetensors",
        ):
            require(
                (checkpoint / name).is_file(), f"Incomplete resume checkpoint: {name}"
            )
        require(
            any(checkpoint.glob("rng_state*.pth")),
            "Resume checkpoint has no random state",
        )
        saved = read_json(output / "run_manifest.json")
        require(
            saved["contract_sha256"] == identity,
            "Resume contract changed; use a new training stage",
        )
        old_environment = read_json(output / "environment.json")
        require(
            old_environment["packages"] == environment["packages"],
            "Resume software versions changed",
        )
        # Preserve each resumed session's resolved request, including the resume path.
        write_json(output, "resume_" + now().replace(":", "-") + ".json", cfg)
    else:
        fresh_directory(output)
        write_json(
            output,
            "run_manifest.json",
            {
                "format_version": 1,
                "created_at": now(),
                "contract_sha256": identity,
                "contract": contract,
                "purpose": cfg["run"]["purpose"],
            },
        )
        write_json(output, "environment.json", environment)
        write_json(output, "resolved_config.json", cfg)
        write_json(output, "dataset_manifest.json", manifest)
        if per_epoch:
            write_json(
                output,
                "milestones.json",
                {
                    "total_updates": total_updates,
                    "epochs_by_update": {
                        str(step): value for step, value in marks.items()
                    },
                },
            )
    write_json(output, "status.json", {"status": "initializing", "updated_at": now()})
    write_json(
        output, "resource_policy.json", {"limits": cfg["resources"], **allocator}
    )
    trainer = None
    previous_handlers = {}
    stopping = {"requested": False}
    try:
        set_seed(cfg["seed"])
        tokenizer = AutoTokenizer.from_pretrained(
            data_dir / "tokenizer", local_files_only=True
        )
        tokenizer.padding_side = "right"
        identity_record = read_json(data_dir / "tokenizer_identity.json")
        require(
            tokenizer_identity(tokenizer, cfg)["sha256"] == identity_record["sha256"],
            "Tokenizer/template changed after profiling",
        )
        print("Loading pinned BF16 base weights...", flush=True)
        base = load_base(cfg, training=True)
        base.config.use_cache = False
        base.config.text_config.use_cache = False
        targets = [
            name
            for name, module in base.named_modules()
            if isinstance(module, torch.nn.Linear)
            and name.startswith("model.language_model.")
        ]
        require(
            bool(targets),
            "No language-model linear modules found; inspect checkpoint architecture",
        )
        print("Initializing language-only LoRA adapters...", flush=True)
        lora = cfg["lora"]
        if parent and cfg["execution"].get("backend") != "unsloth":
            model = PeftModel.from_pretrained(
                base, path(cfg["run"]["initialize_adapter"]), is_trainable=True
            )
            require(
                set(model.peft_config["default"].target_modules) == set(targets),
                "Initial adapter targets differ from the declared language-only policy",
            )
        elif cfg["execution"].get("backend") == "unsloth":
            from unsloth import FastModel

            model = FastModel.get_peft_model(
                base,
                r=lora["r"],
                lora_alpha=lora["lora_alpha"],
                lora_dropout=lora["lora_dropout"],
                target_modules="(?:"
                + "|".join(re.escape(name) for name in targets)
                + ")",
                finetune_vision_layers=False,
                finetune_language_layers=True,
                use_gradient_checkpointing="unsloth"
                if cfg["execution"]["gradient_checkpointing"]
                else False,
                random_state=cfg["seed"],
                max_seq_length=cfg["data"]["max_length"],
                temporary_location=str(path("work/training/unsloth-buffers")),
                bias="none",
            )
            if parent:
                loaded = _load_parent_adapter(model, path(cfg["run"]["initialize_adapter"]))
                print(f"Initialized from adapter {parent['path']} ({loaded} tensors)", flush=True)
        else:
            model = get_peft_model(
                base,
                LoraConfig(
                    task_type="CAUSAL_LM",
                    r=lora["r"],
                    lora_alpha=lora["lora_alpha"],
                    lora_dropout=lora["lora_dropout"],
                    target_modules=targets,
                    bias="none",
                    base_model_name_or_path=cfg["model"]["repository"],
                    revision=cfg["model"]["revision"],
                ),
            )
        model.peft_config["default"].base_model_name_or_path = cfg["model"][
            "repository"
        ]
        model.peft_config["default"].revision = cfg["model"]["revision"]
        if cfg["execution"]["gradient_checkpointing"]:
            model.enable_input_require_grads()
        trained_names = [
            name
            for name, parameter in model.named_parameters()
            if parameter.requires_grad
        ]
        require(
            trained_names
            and all(
                "lora_" in name and "language_model" in name for name in trained_names
            ),
            "Unexpected non-language or non-LoRA trainable parameters",
        )
        trainable, total = model.get_nb_trainable_parameters()
        write_json(
            output,
            "adapter_modules.json",
            {
                "targets": targets,
                "trainable_parameter_names": trained_names,
                "trainable_parameters": trainable,
                "total_parameters": total,
            },
        )

        eval_cases = []

        class RunRecords(TrainerCallback):
            """Record metrics and defer requested stops to a completed optimizer update."""

            def on_train_begin(self, args, state, control, **kwargs):
                require(
                    not per_epoch or state.max_steps == total_updates,
                    f"Planned {total_updates} updates, the trainer has {state.max_steps}",
                )

            def on_evaluate(self, args, state, control, metrics=None, **kwargs):
                # Per-case losses for later analysis. eval_loss is a mean over cases;
                # token_loss weights by answer tokens, as the training loss does.
                if not per_epoch:
                    return
                cases = list(eval_cases)
                eval_cases.clear()
                require(
                    len(cases) == len(validation_ids),
                    f"Evaluated {len(cases)} cases, expected {len(validation_ids)}",
                )
                stamp = {"step": state.global_step, "time": now()}
                tokens = sum(count for _, count in cases)
                with (output / "eval_cases.jsonl").open("a", encoding="utf-8") as handle:
                    for identifier, (loss, count) in zip(validation_ids, cases):
                        row = {
                            **stamp,
                            "packet_id": identifier,
                            "loss": loss,
                            "answer_tokens": count,
                        }
                        handle.write(json.dumps(row) + "\n")
                row = {
                    **stamp,
                    "epoch": marks.get(state.global_step, 0.0),
                    "cases": len(cases),
                    "answer_tokens": tokens,
                    "case_loss": sum(loss for loss, _ in cases) / len(cases),
                    "token_loss": sum(loss * count for loss, count in cases) / tokens,
                    "metrics": metrics,
                }
                with (output / "eval_summary.jsonl").open(
                    "a", encoding="utf-8"
                ) as handle:
                    handle.write(json.dumps(row) + "\n")

            def on_log(self, args, state, control, logs=None, **kwargs):
                with (output / "metrics.jsonl").open("a", encoding="utf-8") as handle:
                    handle.write(
                        json.dumps(
                            {"step": state.global_step, "time": now(), **(logs or {})}
                        )
                        + "\n"
                    )

            def on_step_end(self, args, state, control, **kwargs):
                if stopping["requested"] or state.global_step >= state.max_steps:
                    control.should_save = True
                    control.should_evaluate = evaluating
                if state.global_step in marks:
                    control.should_save = True
                    control.should_evaluate = True
                if stopping["requested"]:
                    control.should_training_stop = True
                    # The trainer evaluates before it saves. A check takes minutes and
                    # the stop grace is seconds, so a stop saves without evaluating.
                    if per_epoch:
                        control.should_evaluate = False

            def on_substep_end(self, args, state, control, **kwargs):
                # A long accumulation group should show real backward-pass progress.
                self.microbatches = getattr(self, "microbatches", 0) + 1
                write_json(
                    output,
                    "progress.json",
                    {
                        "optimizer_step": state.global_step,
                        "accumulation_substeps_completed": self.microbatches,
                        "updated_at": now(),
                    },
                )
                print(
                    f"Accumulation substep completed; optimizer step {state.global_step}",
                    flush=True,
                )

            def on_save(self, args, state, control, **kwargs):
                write_json(
                    output,
                    "latest_checkpoint.json",
                    {
                        "checkpoint": str(
                            Path(args.output_dir) / f"checkpoint-{state.global_step}"
                        ),
                        "step": state.global_step,
                        "updated_at": now(),
                    },
                )

        # TRL's standard NLL uses its fused LM head, retaining response masks and
        # accumulation normalization without materializing all vocabulary logits.
        print("Initializing standard SFTTrainer with fused NLL...", flush=True)
        trainer = SFTTrainer(
            model=model,
            args=arguments,
            processing_class=tokenizer,
            train_dataset=Dataset.from_list(sets["train"]),
            eval_dataset=Dataset.from_list(sets["validation"]) if evaluating else None,
            data_collator=DataCollatorForSeq2Seq(
                tokenizer, padding=True, label_pad_token_id=-100
            ),
            callbacks=[RunRecords()],
        )

        if per_epoch:
            predict = trainer.prediction_step

            def recorded_prediction_step(
                model, inputs, prediction_loss_only, ignore_keys=None
            ):
                # Batch size 1 in dataset order, so cases line up with validation_ids.
                count = int((inputs["labels"] != -100).sum())
                result = predict(
                    model, inputs, prediction_loss_only, ignore_keys=ignore_keys
                )
                eval_cases.append((float(result[0].detach().float().mean()), count))
                return result

            trainer.prediction_step = recorded_prediction_step

        def request_stop(signum, frame):
            if stopping["requested"]:
                raise KeyboardInterrupt
            stopping["requested"] = True
            print(
                "Stop requested; saving at the next completed optimizer update.",
                flush=True,
            )

        for signum in (signal.SIGINT, signal.SIGTERM):
            previous_handlers[signum] = signal.signal(signum, request_stop)
        torch.cuda.reset_peak_memory_stats()
        write_json(output, "status.json", {"status": "training", "updated_at": now()})
        result = trainer.train(
            resume_from_checkpoint=str(path(resume)) if resume else None
        )
        status = "interrupted" if stopping["requested"] else "completed"
        write_json(
            output,
            "selection.json",
            {
                "rule": "lowest_validation_loss"
                if best_by_loss
                else "pending_generation_on_validation"
                if per_epoch
                else (
                    "last_checkpoint_no_validation"
                    if cfg["run"]["purpose"] == "training"
                    else "last_checkpoint_diagnostic_only"
                ),
                "checkpoint": trainer.state.best_model_checkpoint
                if best_by_loss
                else None
                if per_epoch
                else str(
                    output / "checkpoints" / f"checkpoint-{trainer.state.global_step}"
                ),
                "validation_loss": trainer.state.best_metric if best_by_loss else None,
                "global_step": trainer.state.global_step,
                "status": status,
            },
        )
        write_json(
            output,
            "status.json",
            {
                "status": status,
                "updated_at": now(),
                "metrics": result.metrics,
                "peak_allocated_bytes": torch.cuda.max_memory_allocated(),
                "peak_reserved_bytes": torch.cuda.max_memory_reserved(),
            },
        )
    except BaseException as error:
        write_json(
            output,
            "status.json",
            {
                "status": "interrupted"
                if isinstance(error, KeyboardInterrupt)
                else "failed",
                "updated_at": now(),
                "error_type": type(error).__name__,
                "global_step": trainer.state.global_step if trainer else None,
                "resume": "Use the latest complete checkpoint; unsaved work is not recoverable.",
            },
        )
        raise
    finally:
        for signum, handler in previous_handlers.items():
            signal.signal(signum, handler)
    return output
