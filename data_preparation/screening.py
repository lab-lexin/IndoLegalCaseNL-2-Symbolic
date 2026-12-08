"""Filter exported packets with the same input checks used before translation."""

from __future__ import annotations

import argparse
import csv
import io
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from spo_legal.errors import InputError
from spo_legal.checks.inputs.packet import check_packet
from spo_legal.inputs.packets import translator_input
from spo_legal.storage import atomic_json, atomic_write
from spo_legal.inputs.prepared import select_prepared_input
from spo_legal.checks.policy import validation_scope

from .catalog import read_catalog
from .export import PROJECT_ROOT, fingerprint, json_object, project_path, relative

VERSION = "2.1.0"
COLUMNS = ["packet_id", "packet_path", "packet_sha256", "decision", "errors"]
VALIDATORS = ("check_packet", "translator_input", "select_prepared_input")
# The files that hold the three validators above, at their post-refactor locations.
DEPENDENCIES = (
    "spo_legal/checks/inputs/packet.py",
    "spo_legal/checks/inputs/prepared.py",
    "spo_legal/checks/policy.py",
    "spo_legal/inputs/packets.py",
    "spo_legal/inputs/prepared.py",
    "data_preparation/paths.py",
)


def implementation() -> dict[str, str]:
    """Pin both this wrapper and the actual checks; never duplicate their rules."""
    paths = [Path(__file__), *(PROJECT_ROOT / name for name in DEPENDENCIES)]
    return {relative(path): fingerprint(path.read_bytes()) for path in paths}


def validate_input(packet: dict[str, Any]) -> list[dict]:
    """Stop at the first failed layer, retaining its original diagnostic records."""
    validator = VALIDATORS[0]
    try:
        checked = check_packet(packet, PROJECT_ROOT)
        if not checked["valid"]:
            return [{"validator": validator, **error} for error in checked["errors"]]
        validator = VALIDATORS[1]
        translator_input(packet)
        validator = VALIDATORS[2]
        # Always use strict input checks, independently of later model-output policy.
        # This calls no prompt compiler, generation service or model.
        with validation_scope("strict"):
            select_prepared_input(packet)
    except InputError as error:
        errors = getattr(error, "errors", [{"code": str(error), "path": "$"}])
        return [{"validator": validator, **item} for item in errors]
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        # Keep unexpected exceptions distinguishable from a known validation rule.
        return [{"validator": validator, "code": type(error).__name__,
                 "kind": "validator_exception", "message": str(error)}]
    return []


def screen(manifest_path: Path, replace: bool) -> dict:
    """Record included/excluded cases without rewriting or deleting original packets."""
    from .splits import load_pool

    manifest_path = project_path(manifest_path)
    base = manifest_path.parent
    if (base / "splits").exists():
        raise ValueError("Screen the unsplit export. Restore its exported layout first.")
    rows, pool = load_pool(manifest_path, read_catalog())
    code = implementation()
    output = project_path(base / "screening")
    if output.parent != base:
        raise ValueError("Screening output must remain in its own packet collection.")
    if output.exists() and not replace:
        raise ValueError("Screening already exists; use --replace explicitly before allocating splits.")
    if output.exists() and any(path.name not in {"packets.csv", "summary.json"} for path in output.iterdir()):
        raise ValueError("Screening directory contains unexpected files; preserve them before replacing.")
    results, counts = [], Counter()
    for row in rows:
        raw = project_path(row["packet_path"]).read_bytes()
        if fingerprint(raw) != row["packet_sha256"]:
            raise ValueError(f"Packet changed during screening: {row['packet_id']}")
        errors = validate_input(json_object(raw))
        counts.update({item["validator"] + ":" + item["code"] for item in errors})
        results.append({
            "packet_id": row["packet_id"], "packet_path": row["packet_path"],
            "packet_sha256": row["packet_sha256"],
            "decision": "excluded" if errors else "included",
            "errors": json.dumps(errors, ensure_ascii=False),
        })
    if (fingerprint(manifest_path.read_bytes()) != pool["sha256"]
            or fingerprint((base / "summary.json").read_bytes()) != pool["summary_sha256"]):
        raise ValueError("Pool metadata changed during screening.")
    if implementation() != code:
        raise ValueError("Input validation code changed during screening; rerun with stable code.")
    text = io.StringIO(newline="")
    writer = csv.DictWriter(text, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(results)
    raw = text.getvalue().encode("utf-8-sig")
    decisions = dict(Counter(row["decision"] for row in results))
    summary = {
        "version": VERSION, "status": "complete", "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "filter", "criterion": "translation_input_compatibility", "pool": pool,
        "validators": list(VALIDATORS), "validation_mode": "strict", "code_sha256": code,
        "packets": len(results), "decisions": decisions,
        "error_packet_counts": dict(sorted(counts.items())),
        "report": {"path": relative(output / "packets.csv"), "sha256": fingerprint(raw)},
        "content_review_performed": False,
        "limitations": "Passing establishes current input compatibility, not correct legal divisions or successful model output.",
    }
    output.mkdir(exist_ok=True)
    atomic_json(output / "summary.json", {**summary, "status": "building"})
    atomic_write(output / "packets.csv", raw)
    atomic_json(output / "summary.json", summary)
    return {"output_dir": relative(output), "packets": len(results), "decisions": decisions,
            "error_packet_counts": summary["error_packet_counts"]}


def eligible_ids(manifest_path: Path, rows: list[dict]) -> tuple[set[str], dict | None]:
    """Check the completed preflight's membership and fingerprints before splitting."""
    path = manifest_path.parent / "screening/summary.json"
    if not path.exists():
        return {row["packet_id"] for row in rows}, None
    raw = path.read_bytes()
    summary = json_object(raw)
    if (summary.get("version") != VERSION or summary.get("status") != "complete"
            or summary.get("mode") != "filter"
            or summary.get("criterion") != "translation_input_compatibility"):
        raise ValueError("Run current input-validator screening before splitting.")
    if summary.get("code_sha256") != implementation():
        raise ValueError("Input validation code changed after screening; screen the unsplit pool again.")
    if (summary["pool"]["sha256"] != fingerprint(manifest_path.read_bytes())
            or summary["pool"]["summary_sha256"] != fingerprint((manifest_path.parent / "summary.json").read_bytes())):
        raise ValueError("Screening refers to a changed pool; screen it again before splitting.")
    report_path = project_path(summary["report"]["path"])
    if report_path != path.parent / "packets.csv":
        raise ValueError("Screening report must belong to this pool.")
    report_raw = report_path.read_bytes()
    if fingerprint(report_raw) != summary["report"]["sha256"]:
        raise ValueError("Screening report changed after completion.")
    records = list(csv.DictReader(io.StringIO(report_raw.decode("utf-8-sig"))))
    by_id = {row["packet_id"]: row for row in rows}
    if len(records) != len(by_id) or {row["packet_id"] for row in records} != set(by_id):
        raise ValueError("Screening membership differs from the pool.")
    allowed = set()
    for item in records:
        expected = by_id[item["packet_id"]]
        if any(item[key] != expected[key] for key in ("packet_path", "packet_sha256")):
            raise ValueError("Screening packet identity differs from the pool.")
        errors = json.loads(item["errors"])
        if not isinstance(errors, list):
            raise ValueError("Invalid screening error list.")
        decision = "excluded" if errors else "included"
        if item["decision"] != decision:
            raise ValueError("Screening decision does not match its validation errors.")
        if decision == "included":
            allowed.add(item["packet_id"])
    return allowed, {"path": relative(path), "sha256": fingerprint(raw),
                     "criterion": summary["criterion"], "included": len(allowed),
                     "excluded": len(rows) - len(allowed), "report": summary["report"],
                     "validators": summary["validators"], "code_sha256": summary["code_sha256"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool-manifest", type=Path, required=True)
    parser.add_argument("--replace", action="store_true", help="Replace existing screening before splitting.")
    args = parser.parse_args(argv)
    try:
        result = screen(args.pool_manifest, args.replace)
    except (OSError, UnicodeError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
