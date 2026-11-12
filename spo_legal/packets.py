"""Verify exact normalized-source slices; no corpus search or PDF claims."""

from __future__ import annotations

import csv
import hashlib
import io
from pathlib import Path
from typing import Any

from data_preparation.paths import resolve_project_path

from spo_legal.errors import InputError
from spo_legal.representation.schema import read_json


def read_manifest(path: Path, project_root: Path) -> dict[str, Any]:
    """Read an existing JSON manifest or materialize one from a single-split CSV list."""
    if path.suffix.casefold() != ".csv":
        return read_json(path)
    try:
        reader = csv.DictReader(io.StringIO(path.read_text(encoding="utf-8-sig")))
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)) or not {"packet_id", "case_id", "packet_path"}.issubset(fields):
            raise InputError("invalid_packet_selection_csv")
        if "selected" in fields:
            raise InputError("use_single_split_csv_instead_of_membership_table")
        entries = []
        for row in reader:
            if None in row or None in row.values() or not all(row[key].strip() for key in (
                "packet_id", "case_id", "packet_path",
            )):
                raise InputError("invalid_packet_selection_csv")
            packet_path = resolve_project_path(row["packet_path"], project_root)
            if not packet_path.is_relative_to(project_root.resolve()):
                raise InputError("packet_selection_path_outside_project")
            packet_raw = packet_path.read_bytes()
            if row.get("packet_sha256") and hashlib.sha256(packet_raw).hexdigest() != row["packet_sha256"]:
                raise InputError("packet_selection_hash_mismatch")
            packet = read_json(packet_path)
            if not isinstance(packet, dict):
                raise InputError("invalid_packet")
            source, selection = packet.get("source", {}), packet.get("selection", {})
            if not isinstance(source, dict) or not isinstance(selection, dict):
                raise InputError("invalid_packet")
            entries.append({
                **row, "packet_path": packet_path.relative_to(project_root.resolve()).as_posix(),
                "source_path": source.get("path"),
                "source_sha256": row.get("source_sha256") or source.get("sha256"),
                "start_line": selection.get("start_line"), "end_line": selection.get("end_line"),
            })
    except (OSError, UnicodeError, csv.Error) as error:
        raise InputError("packet_selection_unavailable_or_invalid") from error
    if not entries:
        raise InputError("empty_packet_selection")
    name = path.stem
    role = next((value for value in ("train", "validation", "test")
                 if name == value or name.startswith(value + "_")), name)
    if name.startswith("remaining_after_"):
        role = "train"
    return {"version": "packet-selection-csv-v1", "split": role,
            "selection_name": name, "entries": entries}


def check_packet(packet: Any, project_root: Path) -> dict[str, Any]:
    errors: list[dict[str, Any]] = []

    def fail(code: str, passage_id: str | None = None) -> None:
        error: dict[str, Any] = {"code": code}
        if passage_id is not None:
            error["passage_id"] = passage_id
        errors.append(error)

    if not isinstance(packet, dict):
        return {"valid": False, "errors": [{"code": "invalid_packet"}]}
    source = packet.get("source")
    if (
        not isinstance(source, dict)
        or not isinstance(source.get("path"), str)
        or not isinstance(source.get("sha256"), str)
    ):
        return {"valid": False, "errors": [{"code": "invalid_source_descriptor"}]}
    try:
        path = resolve_project_path(source["path"], project_root)
        raw = path.read_bytes()
        lines = raw.decode("utf-8-sig").splitlines()
    except (OSError, UnicodeError):
        return {"valid": False, "errors": [{"code": "source_unavailable"}]}
    if hashlib.sha256(raw).hexdigest() != source["sha256"]:
        fail("source_hash_mismatch")
    passage_count = 0
    seen: set[str] = set()
    for category in ("passages", "context"):
        items = packet.get(category, [] if category == "context" else None)
        if not isinstance(items, list) or (category == "passages" and not items):
            fail("invalid_packet_passages")
            continue
        for item in items:
            if not isinstance(item, dict):
                fail("invalid_passage")
                continue
            identifier = item.get("id")
            if not isinstance(identifier, str) or not identifier or identifier in seen:
                fail("invalid_or_duplicate_passage_id")
                continue
            seen.add(identifier)
            line, start, end = (
                item.get("line"),
                item.get("column_start"),
                item.get("column_end"),
            )
            if any(type(value) is not int for value in (line, start, end)):
                fail("invalid_slice_coordinates", identifier)
                continue
            if not 1 <= line <= len(lines) or not 0 <= start < end <= len(
                lines[line - 1]
            ):
                fail("slice_out_of_range", identifier)
                continue
            if lines[line - 1][start:end] != item.get("text"):
                fail("source_text_mismatch", identifier)
            passage_count += 1
    return {
        "packet_id": packet.get("packet_id"),
        "valid": not errors,
        "errors": errors,
        "slices_checked": passage_count,
        "source_representation": source.get("representation"),
        "original_pdf_verified": source.get("original_pdf_verified") is True,
        "meaning_assessed": False,
    }


def check_manifest(manifest: Any, project_root: Path) -> dict[str, Any]:
    if (
        not isinstance(manifest, dict)
        or not isinstance(manifest.get("entries"), list)
        or not manifest["entries"]
    ):
        raise InputError("invalid_selection_manifest")
    reports = []
    seen: set[str] = set()
    for entry in manifest["entries"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("packet_path"), str):
            reports.append(
                {"valid": False, "errors": [{"code": "invalid_manifest_entry"}]}
            )
            continue
        try:
            packet = read_json(project_root / entry["packet_path"])
            report = check_packet(packet, project_root)
        except InputError as exc:
            reports.append({"valid": False, "errors": [{"code": str(exc)}]})
            continue
        if not isinstance(packet, dict):
            reports.append(report)
            continue
        identifier = entry.get("packet_id")
        if not isinstance(identifier, str) or not identifier or identifier in seen:
            report["errors"].append({"code": "invalid_or_duplicate_manifest_id"})
        else:
            seen.add(identifier)
        source, selection = packet.get("source", {}), packet.get("selection", {})
        if not isinstance(source, dict):
            source = {}
        if not isinstance(selection, dict):
            selection = {}
        comparisons = (
            (entry.get("packet_id"), packet.get("packet_id")),
            (entry.get("case_id"), packet.get("case_id")),
            (entry.get("source_path"), source.get("path")),
            (entry.get("source_sha256"), source.get("sha256")),
            (entry.get("start_line"), selection.get("start_line")),
            (entry.get("end_line"), selection.get("end_line")),
        )
        if any(left != right for left, right in comparisons):
            report["errors"].append({"code": "manifest_packet_mismatch"})
        report["valid"] = not report["errors"]
        reports.append(report)
    return {
        "valid": all(report["valid"] for report in reports),
        "packets": reports,
        "meaning_assessed": False,
    }


def translator_input(packet: Any) -> dict[str, Any]:
    """Select only passage/context IDs and text, retaining explicit conclusions."""
    if not isinstance(packet, dict):
        raise InputError("invalid_packet")

    def select(items: Any, required: bool) -> list[dict[str, str]]:
        if not isinstance(items, list) or (required and not items):
            raise InputError("invalid_packet_passages")
        result = []
        seen: set[str] = set()
        for item in items:
            if not isinstance(item, dict):
                raise InputError("invalid_packet_passages")
            identifier, text = item.get("id"), item.get("text")
            if (
                not isinstance(identifier, str)
                or not identifier.strip()
                or identifier in seen
            ):
                raise InputError("invalid_packet_passage_id")
            if not isinstance(text, str) or not text.strip():
                raise InputError("invalid_packet_passage_text")
            seen.add(identifier)
            result.append({"id": identifier, "text": text})
        return result

    return {
        "passages": select(packet.get("passages"), True),
        "context": select(packet.get("context", []), False),
    }
