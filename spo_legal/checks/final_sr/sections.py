"""Fixed SR sections: the model must keep the prepared section IDs, order and headings."""

from __future__ import annotations

from typing import Any

from spo_legal.inputs.prepared import section_layout


def section_errors(value: Any, selected: dict[str, Any]) -> list[dict]:
    """Check fixed SR containers; the shared SR validator checks malformed shapes."""
    if not isinstance(value, dict) or not isinstance(value.get("sections"), list):
        return []
    expected = section_layout(selected)
    sections = value["sections"]
    errors = []
    if len(sections) != len(expected):
        errors.append({"path": "$.sections", "code": "changed_section_count",
                       "expected": len(expected), "actual": len(sections)})
    for index, (section, fixed) in enumerate(zip(sections, expected)):
        if not isinstance(section, dict):
            continue
        for field in ("id", "heading"):
            if section.get(field) != fixed[field]:
                errors.append({"path": f"$.sections[{index}].{field}",
                               "code": "changed_prepared_section_" + field,
                               "expected": fixed[field], "actual": section.get(field)})
    return errors
