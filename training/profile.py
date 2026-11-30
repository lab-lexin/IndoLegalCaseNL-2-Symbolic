"""Materialize immutable, response-masked token records and overflow evidence."""

from __future__ import annotations

import math

from spo_legal.representation.schema import read_json
from training.common import (
    fingerprint,
    fresh_directory,
    now,
    path,
    read_lines,
    require,
    sha256,
    verify_files,
    write_json,
    write_lines,
)
from training.formatting import (
    encode,
    load_tokenizer,
    tokenizer_identity,
    training_config,
)


def _distribution(values: list[int]) -> dict:
    if not values:
        return {}
    values = sorted(values)
    return {
        name: values[max(0, math.ceil(len(values) * fraction) - 1)]
        for name, fraction in [
            ("min", 0),
            ("p50", 0.5),
            ("p90", 0.9),
            ("p95", 0.95),
            ("max", 1),
        ]
    }


def profile(config_file: str) -> object:
    cfg = training_config(config_file)
    prepared, output = path(cfg["data"]["prepared"]), path(cfg["data"]["tokenized"])
    manifest = read_json(prepared / "manifest.json")
    verify_files(prepared, manifest)
    require(
        not output.exists(), "Tokenized dataset already exists; choose a new version"
    )
    tokenizer = load_tokenizer(cfg)
    identity = tokenizer_identity(tokenizer, cfg)
    lengths, overflows, files, counts = [], [], {}, {}
    fresh_directory(output)
    write_json(output, "config.json", cfg)
    write_json(output, "tokenizer_identity.json", identity)
    for split in ("train", "validation"):
        examples = read_lines(prepared / (split + ".jsonl"))
        limit = cfg["data"].get(split + "_limit")
        if limit is not None:
            require(
                type(limit) is int and limit > 0, "Selection limits must be positive"
            )
            examples = examples[:limit]
        tokenized, identifiers = [], []
        for example in examples:
            record, size = encode(example, tokenizer)
            size["split"] = split
            lengths.append(size)
            if size["total_tokens"] > cfg["data"]["max_length"]:
                overflows.append(size)
                continue
            tokenized.append(record)
            identifiers.append(example["packet_id"])
        counts[split] = len(tokenized)
        write_lines(output, split + ".jsonl", tokenized)
        write_json(output, split + "_ids.json", identifiers)
    write_lines(output, "lengths.jsonl", lengths)
    write_lines(output, "overflows.jsonl", overflows)
    tokenizer.save_pretrained(output / "tokenizer")
    blocked = bool(overflows) and cfg["data"]["overflow_policy"] == "error"
    require(
        bool(counts["train"]), "No fitting training examples; inspect lengths.jsonl"
    )
    for file in output.rglob("*"):
        if file.is_file():
            files[file.relative_to(output).as_posix()] = sha256(file)
    write_json(
        output,
        "manifest.json",
        {
            "format_version": 1,
            "status": "blocked_overflow" if blocked else "ready",
            "created_at": now(),
            "files": files,
            "counts": counts,
            "prepared_manifest_sha256": sha256(prepared / "manifest.json"),
            "prepared_manifest": manifest,
            "tokenizer_sha256": identity["sha256"],
            "data_policy": cfg["data"],
            "model": cfg["model"],
            "overflow_count": len(overflows),
            "overflow_policy": cfg["data"]["overflow_policy"],
            "selection_sha256": fingerprint(
                {split: read_json(output / (split + "_ids.json")) for split in counts}
            ),
            "lengths": {
                split: _distribution(
                    [x["total_tokens"] for x in lengths if x["split"] == split]
                )
                for split in counts
            },
        },
    )
    require(
        not blocked, f"Overflow blocks training; inspect {output / 'overflows.jsonl'}"
    )
    return output
