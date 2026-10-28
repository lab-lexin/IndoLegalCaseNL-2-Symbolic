"""Join exported packets to supplied audit categories and reference counts."""

from __future__ import annotations

import csv
import hashlib
import io
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .collection import DEFAULT_AUDIT, UNKNOWN_LABELS, source_key
from .paths import PROJECT_ROOT, resolve_project_path

CATEGORY_COLUMN = "meta_sub_klasifikasi"
THEFT_CATEGORY = "pencurian"
UNKNOWN_CATEGORY = "unknown"
INDEX_COLUMNS = [
    "packet_id", "case_id", "packet_path", "corpus_source_path", "source_sha256",
    "category", "category_group", "supplied_category", "review_status",
]


def category_info(label: str) -> tuple[str, str]:
    category = label.strip().casefold()
    if category in UNKNOWN_LABELS:
        return UNKNOWN_CATEGORY, "unknown"
    return category, "theft" if category == THEFT_CATEGORY else "other_known"


@dataclass(frozen=True)
class AuditCatalog:
    by_source: dict[str, dict[str, str]]
    counts: dict[str, int]
    provenance: dict

    def describe(self, source: str, source_sha256: str) -> dict[str, str]:
        key = source_key(source).casefold()
        row = self.by_source.get(key)
        if row is None:
            raise ValueError(f"Source is missing from the audit: {source}")
        if row["source_sha256"] != source_sha256:
            raise ValueError(f"Packet source differs from its audited bytes: {source}")
        return {
            "corpus_source_path": row["source_path"], "category": row["category"],
            "category_group": row["category_group"],
            "supplied_category": row["supplied_category"],
        }


def read_catalog(path: Path = DEFAULT_AUDIT) -> AuditCatalog:
    path = resolve_project_path(path)
    if not path.is_relative_to(PROJECT_ROOT):
        raise ValueError("The reference audit must be inside the project.")
    raw = path.read_bytes()
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    required = {"source_path", "source_sha256", "audit_status", CATEGORY_COLUMN}
    fields = reader.fieldnames or []
    if len(fields) != len(set(fields)) or not required.issubset(fields):
        raise ValueError(f"Audit CSV needs columns {sorted(required)}.")
    sources, counts, seen = {}, Counter(), set()
    for row in reader:
        if None in row or None in row.values():
            raise ValueError("Reference audit contains an incomplete or extra field.")
        source = source_key(row["source_path"])
        key = source.casefold()
        if key in seen:
            raise ValueError(f"Repeated source in reference audit: {source}")
        seen.add(key)
        if row["audit_status"] != "parsed":
            continue
        digest = row["source_sha256"]
        if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise ValueError(f"Invalid audited source fingerprint: {source}")
        category, group = category_info(row[CATEGORY_COLUMN])
        sources[key] = {
            "source_path": source, "source_sha256": digest,
            "category": category, "category_group": group,
            "supplied_category": row[CATEGORY_COLUMN],
        }
        counts[category] += 1
    if not sources:
        raise ValueError("Reference audit contains no parsed XML sources.")
    return AuditCatalog(sources, dict(sorted(counts.items())), {
        "path": path.relative_to(PROJECT_ROOT).as_posix(),
        "sha256": hashlib.sha256(raw).hexdigest(), "category_column": CATEGORY_COLUMN,
        "rows": len(seen), "parsed_sources": len(sources),
        "category_counts": dict(sorted(counts.items())),
        "interpretation": "Supplied audit metadata, not reviewed legal classifications.",
    })


def index_row(entry: dict) -> dict:
    return {
        **{key: entry.get(key, "") for key in INDEX_COLUMNS},
        "review_status": entry.get("preparation", {}).get("review_status", "pending"),
    }
