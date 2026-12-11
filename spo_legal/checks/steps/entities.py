"""Entities call (a3, b1, c1; a2 inside Entities+References): a flat ID → label inventory.

Read top to bottom:

1. 🛑 the response has ``entities`` (and optional ``issues``);
2. each entry of ``entities``: 🔧 ID spelling normalised, 🔧 empty label made
   from the ID, 🔧 unusable entry dropped (see ``fields.object_labels``).

Whether the inventory is complete, or two IDs name the same person, is not
checked: duplicate referents are allowed, and meaning is judged by the evaluation.
"""

from __future__ import annotations

from typing import Any

from spo_legal.checks.fields import object_labels, record


def check_entities_output(output: Any) -> dict[str, str]:
    """Returns the clean entity dictionary."""
    record(output, {"entities"}, {"issues"}, "$")
    return object_labels(output["entities"], "$.entities")


def check_entities_and_references_output(output: Any) -> None:
    """a2's combined call; its parts are then checked as Entities, then References."""
    record(output, {"entities", "passages"}, {"issues"}, "$")
