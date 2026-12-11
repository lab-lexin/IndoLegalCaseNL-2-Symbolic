"""Labels call (a3, b1, c1; a2 inside Unpack+Label): a label for every pending tree ID.

Code collected the pending IDs: names used in the kept trees that no entity
declares yet. Read top to bottom:

1. 🛑 the response has ``new_objects`` (and optional ``issues``);
2. each entry: as ``fields.object_labels`` (🔧 spelling, empty label, bad entry);
3. against what is already known:

   - 🔧 ``redeclared_object``: a label for an existing entity is ignored and the
     Entities label kept (``terdakwa`` stays "Terdakwa Andi bin Sulaiman");
   - 🔧 ``changed_pending_object_ids``: a pending ID without a label gets one
     from its ID (``barang_bukti`` → "barang bukti");
   - 📝 ``unused_object_labels``: a label for an ID no tree uses (kept, harmless).
"""

from __future__ import annotations

from typing import Any

from spo_legal.checks.fields import label_from_id, object_labels, record
from spo_legal.checks.policy import diagnose, repair


def check_labels_output(output: Any, known: dict, pending: set[str]) -> dict[str, str]:
    """Returns the new labels to add: every pending ID labelled exactly once."""
    record(output, {"new_objects"}, {"issues"}, "$")
    return labels_for_pending(object_labels(output["new_objects"], "$.new_objects"),
                              known, pending, "$.new_objects")


def labels_for_pending(labels: dict, known: dict, pending: set[str], path: str) -> dict[str, str]:
    """Shared by Labels, Unpack+Label (a2) and Direct trees (a1)."""
    redeclared = sorted(known.keys() & labels.keys())
    if redeclared:
        repair("redeclared_object", path, action="existing_label_kept", object_ids=redeclared)
        labels = {key: value for key, value in labels.items() if key not in known}
    missing = sorted(pending - labels.keys())
    if missing:
        repair("changed_pending_object_ids", path, action="label_from_id", missing_ids=missing)
        labels = {**labels, **{identifier: label_from_id(identifier) for identifier in missing}}
    unused = sorted(labels.keys() - pending)
    diagnose(not unused, "unused_object_labels", path, extra_ids=unused)
    return labels


def check_unpacking_with_labels_output(output: Any) -> None:
    """a2's combined call; its trees and labels are then checked as Unpack, then Labels."""
    record(output, {"trees", "new_objects"}, {"issues"}, "$")
