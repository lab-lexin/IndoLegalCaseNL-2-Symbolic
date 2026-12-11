"""Progressive unpacking (c1 only): the draft's pending slots and their one expansion.

The draft trees are checked exactly as a3's Unpack (``trees.inspect_trees``,
with unit recovery). A tree may leave ``{"pending": id}`` slots, declared in
``pending_targets`` with a source excerpt. Read top to bottom:

Draft declarations (``check_pending_declarations``):

1. 🔧 ``expected_pending_target_dictionary``: not a dictionary → treated as ``{}``.
2. 🔧 ``changed_pending_targets``: declarations must match the slots the kept
   trees use. An unused declaration is dropped (``unused_declarations_dropped``);
   a used slot without one is declared with no excerpt (``declared_without_excerpt``).
3. each declaration ``{unit_id, source_fragment}``:

   - 🔧 malformed → kept without its excerpt (``excerpt_dropped``);
   - 🔧 ``pending_target_in_other_unit`` → the unit using the slot is recorded
     (``unit_corrected``);
   - 📝 the excerpt: ``unknown_pending_source_passage``, ``source_quote_not_found``,
     ``invalid_occurrence``, ``pending_source_outside_unit``. As in Division, an
     excerpt that cannot be located is noted; the expansion still sees it.

Expansion (``check_expansion``):

1. 🛑 the response has ``expansions``; 🛑 ``expected_expansion_dictionary``.
2. 🔧 ``changed_expansion_targets``: an extra slot is ignored; a missing slot, or
   🔧 ``empty_expansion_target`` (``null``), drops the unit that uses it.

A node the draft already defined may be defined again by the expansion: a3's
trees allow one ID to appear as a node in several places, and so does c1.
"""

from __future__ import annotations

from typing import Any

from spo_legal.checks.fields import record
from spo_legal.checks.policy import (
    ContractError,
    diagnose,
    diagnose_failure,
    repair,
    repair_failure,
    require,
)
from spo_legal.checks.steps.source_alignment import locate


def check_draft_output(output: Any) -> None:
    record(output, {"trees", "pending_targets"}, {"issues"}, "$")


def check_pending_declarations(
    pending: Any, targets: dict, passages: dict[str, str], audit: dict,
) -> tuple[dict, dict[str, tuple[str, int, int]]]:
    """Returns the clean declarations (one per used slot) and each located excerpt."""
    path = "$.pending_targets"
    if not isinstance(pending, dict):
        repair("expected_pending_target_dictionary", path, action="declarations_dropped")
        pending = {}
    unused = sorted(pending.keys() - targets.keys())
    undeclared = sorted(targets.keys() - pending.keys())
    if unused:
        repair("changed_pending_targets", path, action="unused_declarations_dropped",
               extra_ids=unused)
    if undeclared:
        repair("changed_pending_targets", path, action="declared_without_excerpt",
               missing_ids=undeclared)
    clean, located = {}, {}
    for identifier, target in targets.items():
        owner = target["unit_id"]
        where = f"{path}.{identifier}"
        declaration = pending.get(identifier)
        source = None
        if declaration is not None:
            try:
                record(declaration, {"unit_id", "source_fragment"}, set(), where)
                record(declaration["source_fragment"], {"passage_id", "text"}, {"occurrence"},
                       where + ".source_fragment")
                source = declaration["source_fragment"]
            except ContractError as error:
                repair_failure(error, action="excerpt_dropped", slot_id=identifier)
            if isinstance(declaration, dict) and declaration.get("unit_id") != owner:
                repair("pending_target_in_other_unit", where + ".unit_id", action="unit_corrected",
                       declared_unit=declaration.get("unit_id"), unit_id=owner)
        clean[identifier] = {"unit_id": owner, "source_fragment": source}
        if source is not None:
            offsets = _locate(identifier, source, owner, passages, audit, where)
            if offsets is not None:
                located[identifier] = offsets
    return clean, located


def _locate(identifier, source, owner, passages, audit, where):
    passage = source["passage_id"]
    if not diagnose(isinstance(passage, str) and passage in passages,
                    "unknown_pending_source_passage", where + ".source_fragment.passage_id",
                    slot_id=identifier):
        return None
    try:
        start, end = locate(passages[passage], source["text"], source.get("occurrence", 1),
                            where + ".source_fragment")
    except ContractError as error:
        diagnose_failure(error)
        return None
    inside = any(link["passage_id"] == passage and type(link["start"]) is int
                 and link["start"] <= start < end <= link["end"]
                 for link in audit["source_locations"].get(owner, []))
    diagnose(inside, "pending_source_outside_unit", where + ".source_fragment",
             slot_id=identifier, unit_id=owner)
    return passage, start, end


def check_expansion(output: Any, pending: dict) -> tuple[dict, set[str]]:
    """Returns the usable expansions and the units whose slots stayed unfilled."""
    record(output, {"expansions"}, {"issues"}, "$")
    expansions = output["expansions"]
    require(isinstance(expansions, dict), "expected_expansion_dictionary", "$.expansions")
    extra = sorted(expansions.keys() - pending.keys())
    if extra:
        repair("changed_expansion_targets", "$.expansions", action="extra_ignored",
               extra_ids=extra)
    unfilled = {}
    for identifier, declaration in pending.items():
        if identifier not in expansions:
            repair("changed_expansion_targets", f"$.expansions.{identifier}",
                   action="unit_dropped", slot_id=identifier, unit_id=declaration["unit_id"])
            unfilled[identifier] = declaration["unit_id"]
        elif expansions[identifier] is None:
            repair("empty_expansion_target", f"$.expansions.{identifier}",
                   action="unit_dropped", slot_id=identifier, unit_id=declaration["unit_id"])
            unfilled[identifier] = declaration["unit_id"]
    usable = {key: value for key, value in expansions.items()
              if key in pending and key not in unfilled}
    return usable, set(unfilled.values())
