"""🔧 Final-SR repairs: applied at acceptance, before the one verdict, for every workflow.

Each repair is something code can do exactly, so no model call is needed:

- ``undeclared_reference``: a statement names something that no object,
  statement or group declares.

  - another spelling of a declared ID (``"Barang Bukti"`` for ``barang_bukti``)
    → the declared ID is used (``reference_respelled``);
  - a readable ID (``barang_bukti``) → declared as an object labelled from
    the ID, "barang bukti" (``declared_as_object``);
  - free text (a0's ``"2 dua bagian"``) → declared as a literal object, the
    same way Unpack's ``{"value": text}`` targets are: ``value_2_dua_bagian``
    with label "2 dua bagian" (``declared_as_literal``).

  Never merges two declared things. A group member must be a statement or a
  group, so an undeclared member is left for the verdict to reject.
- ``changed_prepared_section_heading``: a0 rewrote a section heading; code puts
  back the prepared heading when the section ID and position still match
  (``prepared_heading_restored``). A changed section ID or count is not repaired.

Strict mode applies none of these: the verdict then reports the original errors.
"""

from __future__ import annotations

import re
import unicodedata
from copy import deepcopy
from typing import Any

from spo_legal.checks.fields import READABLE_ID, label_from_id, normalized_id
from spo_legal.checks.policy import ContractError, repair
from spo_legal.inputs.prepared import section_layout


def literal_object_id(label: str, reserved: set[str]) -> str:
    """A fresh ``value_<slug>`` ID for a literal; ``reserved`` is updated."""
    ascii_text = unicodedata.normalize("NFKD", label).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "_", ascii_text.lower()).strip("_")[:48].rstrip("_")
    base = "value_" + (slug or "unknown")
    identifier, suffix = base, 2
    while identifier in reserved:
        identifier = f"{base}_{suffix}"
        suffix += 1
    reserved.add(identifier)
    return identifier


def repair_final_sr(value: Any, selected: dict | None) -> Any:
    """Return a repaired copy, or ``value`` itself when nothing applies or in strict mode."""
    if not isinstance(value, dict) or not isinstance(value.get("sections"), list) \
            or not isinstance(value.get("objects"), dict):
        return value
    repaired = deepcopy(value)
    try:
        if selected is not None:
            _restore_headings(repaired, selected)
        _declare_references(repaired)
    except ContractError:
        return value  # strict mode: repair() refused, so keep the SR exactly as written
    return repaired


def _restore_headings(core: dict, selected: dict) -> None:
    layout = section_layout(selected)
    if len(core["sections"]) != len(layout):
        return
    for index, (section, fixed) in enumerate(zip(core["sections"], layout)):
        expected = fixed["heading"]
        if (isinstance(section, dict) and section.get("id") == fixed["id"]
                and isinstance(expected, str) and expected.strip()
                and section.get("heading") != expected):
            repair("changed_prepared_section_heading", f"$.sections[{index}].heading",
                   action="prepared_heading_restored", expected=expected,
                   actual=section.get("heading"))
            section["heading"] = expected


def _declare_references(core: dict) -> None:
    objects = core["objects"]
    records = [item for section in core["sections"] if isinstance(section, dict)
               for kind in ("statements", "groups")
               if isinstance(section.get(kind), list) for item in section[kind]]
    declared = set(objects) | {item["id"] for item in records
                               if isinstance(item, dict) and isinstance(item.get("id"), str)}
    reserved = set(declared)
    replacements: dict[str, str] = {}
    for index, section in enumerate(core["sections"]):
        if not isinstance(section, dict) or not isinstance(section.get("statements"), list):
            continue
        for offset, statement in enumerate(section["statements"]):
            triple = statement.get("spo") if isinstance(statement, dict) else None
            if not isinstance(triple, list) or len(triple) != 3:
                continue
            for position in (0, 2):
                reference = triple[position]
                if not isinstance(reference, str) or not reference.strip() \
                        or reference in declared:
                    continue
                if reference not in replacements:
                    path = f"$.sections[{index}].statements[{offset}].spo[{position}]"
                    replacements[reference] = _declare(reference, objects, declared,
                                                       reserved, path)
                triple[position] = replacements[reference]


def _declare(reference: str, objects: dict, declared: set, reserved: set, path: str) -> str:
    respelled = normalized_id(reference)
    if respelled is not None and respelled != reference and respelled in declared:
        repair("undeclared_reference", path, action="reference_respelled",
               reference=reference, object_id=respelled)
        return respelled
    if READABLE_ID.fullmatch(reference):
        repair("undeclared_reference", path, action="declared_as_object",
               reference=reference, object_id=reference)
        objects[reference] = label_from_id(reference)
        declared.add(reference)
        reserved.add(reference)
        return reference
    identifier = literal_object_id(reference, reserved)
    repair("undeclared_reference", path, action="declared_as_literal",
           reference=reference, object_id=identifier)
    objects[identifier] = reference
    declared.add(identifier)
    return identifier
