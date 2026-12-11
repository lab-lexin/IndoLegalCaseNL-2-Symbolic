"""Read packet selections and project the passages a translator may see.

Source verification lives in ``checks/inputs/packet.py``.
"""

from __future__ import annotations

import csv
import hashlib
import io
from pathlib import Path
from typing import Any

from data_preparation.paths import resolve_project_path

from spo_legal.checks.inputs.packet import selected_items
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


def translator_input(packet: Any) -> dict[str, Any]:
    """Select only passage/context IDs and text, retaining explicit conclusions."""
    if not isinstance(packet, dict):
        raise InputError("invalid_packet")
    return {
        "passages": selected_items(packet.get("passages"), True),
        "context": selected_items(packet.get("context", []), False),
    }
