"""The handoff passed from one staged call to the next, and which step adds each key.

Workflows pass a plain dict; each consume function returns a deep-copied dict
with its own keys added. This type documents that dict. Saved ``input.json``
files contain only the projection chosen in ``rendering.py``, never all of it.
"""

from __future__ import annotations

from typing import Any, TypedDict


class Handoff(TypedDict, total=False):
    # inputs/prepared.py: the prepared selection
    passages: list[dict]           # [{id, text}]; text is rewritten by References
    context: list[dict]            # always [] for translation
    analyses: list[dict]           # article/charge analyses with element membership

    # Entities (or Entities+References)
    referents: dict[str, str]      # entity ID -> label
    issues: list[str]              # model-reported issues, carried forward

    # Division
    division: dict                 # {"sections": [{id, units: [{id, description, source_fragments}]}]}
    source_audit: dict             # checks/steps/source_alignment.py report, reused later
    unresolved_source_units: list[str]

    # Unpack (and every unpacking variant)
    unpacking: dict                # {"trees": {unit_id: tree or None}, "issues": [...]}; checked copy
    unit_sections: dict[str, str]  # unit -> section after matching trees (extra trees kept)
    pending_objects: dict[str, Any]  # tree IDs that still need labels -> their paths
    unpacking_draft: dict          # c1 draft trees before expansion
    pending_targets: dict          # c1 {pending_id: {unit_id, source_fragment}}
    merged_tree_inspection: dict   # b1 whole-tree check after the last section

    # Labels (and a1's single step): the compiled SR
    assembled: dict                # final SR core
    assembly_mappings: dict        # unit -> record mappings plus compile-time final_structure
