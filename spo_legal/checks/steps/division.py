"""Division call (a2, a3, b1, c1): split each fixed section into ordered descriptions.

Read top to bottom:

1. 🛑 the response has ``sections``, one per prepared section, same IDs and order;
2. each section: 🛑 a non-empty ``descriptions`` list;
3. each description: 🛑 a non-empty ``description`` text; 📝 ``source_fragments``
   missing (the unit still works; its source position is then unknown).

Code assigns the unit IDs ``d_<section>_<n>``. The quoted excerpts are checked
in ``source_alignment.py`` (all 📝).
"""

from __future__ import annotations

from typing import Any

from spo_legal.checks.fields import record, string
from spo_legal.checks.policy import diagnose, require


def check_division_output(output: Any, expected: list[dict]) -> None:
    record(output, {"sections"}, {"issues"}, "$")
    require(isinstance(output["sections"], list) and len(output["sections"]) == len(expected),
            "changed_section_count", "$.sections")
    for section_index, (section, fixed) in enumerate(zip(output["sections"], expected)):
        path = f"$.sections[{section_index}]"
        record(section, {"id", "descriptions"}, set(), path)
        require(section["id"] == fixed["id"], "changed_section_order_or_id",
                path + ".id", expected=fixed["id"])
        descriptions = section["descriptions"]
        require(isinstance(descriptions, list) and bool(descriptions),
                "empty_description_list", path + ".descriptions")
        for index, description in enumerate(descriptions, 1):
            where = f"{path}.descriptions[{index - 1}]"
            record(description, {"description"}, {"source_fragments"}, where)
            string(description["description"], where + ".description")
            diagnose("source_fragments" in description, "missing_fields", where,
                        missing_fields=["source_fragments"])
