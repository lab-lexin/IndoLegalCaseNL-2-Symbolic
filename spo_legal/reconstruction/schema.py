"""The verbalizer's response schema: element-owned sentence blocks.

The response check lives in ``checks/reconstruction.py``.
"""

from __future__ import annotations


RECONSTRUCTION_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["blocks"],
    "properties": {"blocks": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["element_id", "sentences"],
        "properties": {"element_id": {"type": "string"},
                       "sentences": {"type": "array", "items": {"type": "string"}}},
    }}},
}
