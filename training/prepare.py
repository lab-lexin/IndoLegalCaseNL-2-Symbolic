"""Freeze original-packet/direct-prompt and final-SR pairs from teacher runs."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from spo_legal.checks.final_sr.structure import validate
from spo_legal.representation.schema import read_json
from spo_legal.storage import atomic_write
from spo_legal.translation.prompting import compile_translator
from spo_legal.checks.final_sr.sections import section_errors
from spo_legal.inputs.prepared import select_prepared_input
from training.common import (
    config,
    fingerprint,
    fresh_directory,
    now,
    path,
    read_csv,
    read_lines,
    relative,
    require,
    sha256,
    write_json,
    write_lines,
)


TARGET_POLICIES = ("any_valid", "clean_only")


def _memberships(plan: dict) -> tuple[dict, dict, dict]:
    """Split role, split row and split position of every planned packet."""
    roles, records, order, judgments, sources = {}, {}, {}, set(), set()
    for role_index, role in enumerate(("train", "validation", "test")):
        source = plan["sources"][role]
        file = path(source["path"])
        require(sha256(file) == source["sha256"], f"Split changed: {role}")
        rows = read_csv(file)
        require(len(rows) == source["cases"], f"Split count changed: {role}")
        for row_index, row in enumerate(rows):
            identifier = row["packet_id"]
            require(
                identifier not in roles, f"Duplicate/cross-split packet: {identifier}"
            )
            require(row["case_id"] not in judgments, "Duplicate/cross-split judgment")
            require(
                row["source_sha256"] not in sources,
                "Duplicate/cross-split source bytes",
            )
            judgments.add(row["case_id"])
            sources.add(row["source_sha256"])
            roles[identifier], records[identifier] = role, row
            order[identifier] = (role_index, row_index)
    return roles, records, order


def _require_clean(run: dict, run_dir: Path) -> None:
    """Accept only a teacher run that no check repaired or flagged.

    Runs saved since the 22 November check redesign carry ``translation_report``:
    clean means ``succeeded`` (no repair, no diagnostic). Older runs (theft_v026)
    stopped the case on any finding, so clean means ``first_pass_valid`` with every
    stage ``passed_structure`` and no correction. For both, the Labels handoff is
    rechecked as the current Labels step does (no missing, unused or redeclared
    label), because the older checks did not report unused labels.
    """
    report = run.get("translation_report")
    if report is not None:
        require(
            report.get("outcome") == "succeeded"
            and report.get("repair_count") == 0
            and report.get("diagnostic_count") == 0,
            f"teacher_not_clean:{report.get('outcome')}",
        )
    else:
        require(
            run.get("translation_outcome") == "first_pass_valid",
            f"teacher_not_clean:{run.get('translation_outcome')}",
        )
        statuses = run.get("translation_stage_statuses") or {}
        require(
            bool(statuses) and set(statuses.values()) == {"passed_structure"},
            "teacher_stage_not_clean",
        )
        require(not run.get("corrections"), "teacher_corrected")
    final = read_json(run_dir / "05_final/validation.json")
    require(not final.get("repairs"), "teacher_final_sr_repaired")
    encoding = run_dir / "02_translation/05_encoding"
    if encoding.is_dir():
        handoff = read_json(encoding / "input.json")
        added = set(read_json(encoding / "output.json")["new_objects"])
        require(
            added == set(handoff["pending_objects"])
            and not added & set(handoff["referents"]),
            "teacher_labels_not_clean",
        )


def _reviews(file: str | None) -> dict:
    if file is None:
        return {}
    result = {}
    for row in read_lines(path(file)):
        key = (row["packet_id"], row["sr_sha256"])
        require(key not in result, "Duplicate review for the same packet and SR hash")
        require(row["decision"] in ("accepted", "rejected"), "Invalid review decision")
        require(
            bool(row.get("reviewer")) and bool(row.get("reason")),
            "Review needs reviewer/reason",
        )
        result[key] = row
    return result


def _pair(
    batch: Path, case: dict, role: str, member: dict, cfg: dict, reviews: dict
) -> tuple[dict, dict, dict | None, dict | None]:
    run_dir = path(case["run_path"], batch)
    require(run_dir.is_relative_to(batch.resolve()), "Case path escapes its batch")
    require(case["status"] == "completed", "case_not_completed")
    run = read_json(run_dir / "run.json")
    require(run.get("status") == "completed", "case_not_terminal_completed")
    packet_file = run_dir / "01_inputs/packet.json"
    sr_file = run_dir / "05_final/representation.json"
    packet, sr = read_json(packet_file), read_json(sr_file)
    identifier = case["packet_id"]
    require(packet.get("packet_id") == identifier, "packet_id_mismatch")
    original_file = path(member["packet_path"])
    require(
        sha256(original_file) == member["packet_sha256"], "canonical_packet_changed"
    )
    require(read_json(original_file) == packet, "saved_packet_differs_from_canonical")
    require(
        packet.get("source", {}).get("sha256") == member["source_sha256"],
        "source_hash_mismatch",
    )
    require(packet.get("case_id") == member["case_id"], "case_id_mismatch")
    report = read_json(run_dir / "05_final/validation.json")
    require(
        report.get("valid") is True and not report.get("errors"),
        "saved_validation_failed",
    )
    if cfg.get("target_policy", "any_valid") == "clean_only":
        _require_clean(run, run_dir)
    current = validate(sr, expected_version="0.2")
    require(current["valid"], "final_sr_structure_invalid")
    selected = select_prepared_input(packet)
    require(not section_errors(sr, selected), "source_target_sections_differ")
    sr_hash = sha256(sr_file)
    review = reviews.get((identifier, sr_hash))
    require(not review or review["decision"] != "rejected", "review_rejected")
    # Unreviewed validation targets are silver: they only monitor the loss.
    policy = (
        cfg.get("validation_review_policy", "reviewed_only")
        if role == "validation"
        else cfg["train_review_policy"]
    )
    if policy == "reviewed_only":
        require(
            review is not None and review["decision"] == "accepted", "review_required"
        )
    prompt = compile_translator(packet, style=cfg["prompt_style"])
    completion = json.dumps(
        sr, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    example = {
        "packet_id": identifier,
        "prompt": [
            {"role": "system", "content": prompt.instructions},
            {"role": "user", "content": prompt.user_payload},
        ],
        "completion": [{"role": "assistant", "content": completion}],
    }
    provenance = {
        "packet_id": identifier,
        "case_id": packet["case_id"],
        "split": role,
        # The data root above silver_generation/<batch>, e.g. theft_v026.
        "teacher_cohort": batch.parent.parent.name,
        "batch": relative(batch),
        "run": relative(run_dir),
        "packet_snapshot": relative(packet_file),
        "packet_snapshot_sha256": sha256(packet_file),
        "sr": relative(sr_file),
        "sr_sha256": sr_hash,
        "run_record_sha256": sha256(run_dir / "run.json"),
        "validation_sha256": sha256(run_dir / "05_final/validation.json"),
        "teacher_models": run.get("requested_models"),
        "teacher_prompts": run.get("prompt_versions"),
        "student_prompt": prompt.metadata(),
        "review_status": "manually_accepted" if review else "unreviewed_silver",
        "review": review,
        "meaning_certified": False,
    }
    if not cfg.get("compiled_output"):
        return example, provenance, None, None

    from training.tree_targets import tree_target

    target, tree_prompt, evidence = tree_target(
        run_dir, packet, selected, sr, cfg["prompt_style"]
    )
    tree_example = {
        "packet_id": identifier,
        "prompt": [
            {"role": "system", "content": tree_prompt.instructions},
            {"role": "user", "content": tree_prompt.user_payload},
        ],
        "completion": [
            {
                "role": "assistant",
                "content": json.dumps(
                    target, ensure_ascii=False, separators=(",", ":"), allow_nan=False
                ),
            }
        ],
    }
    return (
        example,
        provenance,
        tree_example,
        {
            **provenance,
            "student_prompt": tree_prompt.metadata(),
            "tree_target": evidence,
        },
    )


def prepare(config_file: str) -> Path:
    cfg = config(
        config_file,
        {
            "format_version",
            "plan",
            "batches",
            "output",
            "prompt_style",
            "train_review_policy",
            "reviews",
            "compiled_output",
            "target_policy",
            "validation_review_policy",
        },
        {
            "format_version",
            "plan",
            "batches",
            "output",
            "prompt_style",
            "train_review_policy",
        },
    )
    require(cfg["prompt_style"] in ("zero-shot", "few-shot"), "Invalid prompt_style")
    require(
        cfg["train_review_policy"] in ("allow_unreviewed", "reviewed_only"),
        "Invalid review policy",
    )
    require(
        cfg.get("validation_review_policy", "reviewed_only")
        in ("allow_unreviewed", "reviewed_only"),
        "Invalid validation review policy",
    )
    require(
        cfg.get("target_policy", "any_valid") in TARGET_POLICIES,
        f"target_policy must be one of {TARGET_POLICIES}",
    )
    require(
        isinstance(cfg["batches"], list) and bool(cfg["batches"]),
        "Select explicit teacher batches",
    )
    require(
        len(set(cfg["batches"])) == len(cfg["batches"]), "A batch is listed twice"
    )
    plan_file = path(cfg["plan"])
    plan = read_json(plan_file)
    roles, members, order = _memberships(plan)
    reviews = _reviews(cfg.get("reviews"))
    output = path(cfg["output"])
    require(
        not output.exists(), "Prepared dataset already exists; choose a new version"
    )
    compiled_output = path(cfg["compiled_output"]) if "compiled_output" in cfg else None
    if compiled_output is not None:
        require(
            not compiled_output.exists()
            and not compiled_output.is_relative_to(output)
            and not output.is_relative_to(compiled_output),
            "Paired outputs must be distinct fresh directories",
        )
    rows = {"train": [], "validation": []}
    tree_rows = {"train": [], "validation": []}
    tree_provenance = []
    provenance, excluded, case_seen, cohorts = [], [], set(), []
    # Every attempt per packet, in batch order. A packet may be retried in a later
    # batch (e.g. after an HTTP 403); only one attempt may become the target.
    attempts: dict[str, list[dict]] = {}
    for name in cfg["batches"]:
        batch = path(name)
        summary_file = batch / "summary.json"
        summary = read_json(summary_file)
        cohorts.append(
            {
                "path": relative(batch),
                "teacher_cohort": batch.parent.parent.name,
                "summary_sha256": sha256(summary_file),
                "teacher_settings": summary.get("settings"),
            }
        )
        in_batch = set()
        for case in summary["cases"]:
            identifier = case["packet_id"]
            require(
                identifier not in in_batch, f"Repeated packet in {name}: {identifier}"
            )
            in_batch.add(identifier)
            role = roles.get(identifier)
            require(
                role in ("train", "validation"),
                f"Unknown/test packet cannot be exported: {identifier}",
            )
            attempt = {
                "batch": relative(batch),
                "role": role,
                "pair": None,
                "reason": None,
            }
            try:
                attempt["pair"] = _pair(
                    batch, case, role, members[identifier], cfg, reviews
                )
            except (ValueError, OSError, KeyError) as error:
                # Preserve reasons; never turn malformed candidates into targets.
                attempt["reason"] = str(error)
            attempts.setdefault(identifier, []).append(attempt)
    teacher_cohorts: dict[str, dict] = {}
    for identifier in sorted(attempts, key=order.__getitem__):
        tried = attempts[identifier]
        usable = [attempt for attempt in tried if attempt["pair"] is not None]
        require(
            len(usable) <= 1,
            f"Several usable runs for {identifier} "
            f"({', '.join(attempt['batch'] for attempt in usable)}); list only one batch",
        )
        if not usable:
            excluded.extend(
                {
                    "packet_id": identifier,
                    "split": attempt["role"],
                    "batch": attempt["batch"],
                    "reason": attempt["reason"],
                }
                for attempt in tried
            )
            continue
        chosen = usable[0]
        role = chosen["role"]
        example, record, tree_example, tree_record = chosen["pair"]
        case_id = members[identifier]["case_id"]
        require(case_id not in case_seen, f"Duplicate judgment: {case_id}")
        case_seen.add(case_id)
        others = [
            {"batch": attempt["batch"], "reason": attempt["reason"]}
            for attempt in tried
            if attempt is not chosen
        ]
        record["other_attempts"] = others
        # Cohorts are merged on purpose, but each target keeps its teacher protocol:
        # the translation prompts only (a disabled correction prompt is not teaching).
        protocol = {
            "models": record["teacher_models"],
            "translation_prompts": {
                stage: version
                for stage, version in (record["teacher_prompts"] or {}).items()
                if stage.startswith("translation_")
            },
        }
        identity = fingerprint(protocol)
        record["teacher_identity_sha256"] = identity
        entry = teacher_cohorts.setdefault(identity, {**protocol, "pairs": {}})
        entry["pairs"][role] = entry["pairs"].get(role, 0) + 1
        rows[role].append(example)
        provenance.append(record)
        if tree_example is not None:
            tree_record["other_attempts"] = others
            tree_record["teacher_identity_sha256"] = identity
            tree_rows[role].append(tree_example)
            tree_provenance.append(tree_record)
    require(
        bool(rows["train"]), "No eligible training pairs; inspect run/review policy"
    )
    metadata = {
        "plan_sha256": sha256(plan_file),
        "sources": plan["sources"],
        "cohorts": cohorts,
        "teacher_protocols": teacher_cohorts,
        "target_policy": cfg.get("target_policy", "any_valid"),
    }
    _write_dataset(
        output, rows, provenance, excluded, cfg, metadata, "direct_final_sr_v02"
    )
    if compiled_output is not None:
        _write_dataset(
            compiled_output,
            tree_rows,
            tree_provenance,
            excluded,
            cfg,
            metadata,
            "single_call_trees_v1",
        )
    return output


def _write_dataset(output, rows, provenance, excluded, cfg, metadata, contract):
    fresh_directory(output)
    write_json(output, "config.json", cfg)
    for role in rows:
        write_lines(output, role + ".jsonl", rows[role])
    write_lines(output, "provenance.jsonl", provenance)
    write_lines(output, "exclusions.jsonl", excluded)
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(
        buffer, fieldnames=["packet_id", "split", "batch", "reason"]
    )
    writer.writeheader()
    writer.writerows(excluded)
    atomic_write(output / "exclusions.csv", buffer.getvalue().encode("utf-8"))
    # Persist actual compiled instructions/contracts, including response schema.
    first = rows["train"][0]
    write_json(
        output,
        "student_prompt.json",
        {
            "instructions": first["prompt"][0]["content"],
            "style": cfg["prompt_style"],
            "contract": contract,
            "serialization": "compact_json_preserve_strings_and_order",
            "input": "original_prepared_sections_external_context_excluded",
        },
    )
    files = {f.name: sha256(f) for f in output.iterdir() if f.is_file()}
    write_json(
        output,
        "manifest.json",
        {
            "format_version": 1,
            "status": "ready",
            "created_at": now(),
            "counts": {role: len(values) for role, values in rows.items()},
            "excluded_count": len(excluded),
            "files": files,
            **metadata,
            "review_policy": cfg["train_review_policy"],
            "validation_policy": cfg.get("validation_review_policy", "reviewed_only"),
            "semantic_gold": False,
        },
    )
