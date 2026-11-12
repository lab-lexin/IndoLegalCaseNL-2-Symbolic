"""Five staged response contracts and prompt versions."""

from __future__ import annotations

from typing import Any

from spo_legal.translation.contracts import TranslationStageError
from spo_legal.translation.shared.contracts import (
    LABELS,
    TEXT,
    TEXT_LIST,
    array,
    obj,
    unpacking_schema,
)

STAGED_VERSION = "0.26"
StagedTranslationError = TranslationStageError
STAGES = (
    "translation_entities",
    "translation_references",
    "translation_division",
    "translation_unpacking",
    "translation_encoding",
)
ASSEMBLY_STAGE = "translation_assembly"
PROMPT_VERSIONS = dict.fromkeys(STAGES, STAGED_VERSION)


def reference_schema() -> dict[str, Any]:
    passage = obj({"id": TEXT, "text": TEXT}, ["id", "text"])
    return obj(
        {
            "passages": array(passage),
            "issues": TEXT_LIST,
        },
        ["passages"],
    )


def entity_schema() -> dict[str, Any]:
    return obj({"entities": LABELS, "issues": TEXT_LIST}, ["entities"])


def fragment_schema() -> dict[str, Any]:
    return obj({"passage_id": TEXT, "text": TEXT,
                "occurrence": {"type": "integer", "minimum": 1}},
               ["passage_id", "text"])


def division_schema() -> dict[str, Any]:
    fragments = {**array(fragment_schema()), "minItems": 1}
    description = obj({"description": TEXT, "source_fragments": fragments},
                      ["description", "source_fragments"])
    section = obj({"id": TEXT, "descriptions": {**array(description), "minItems": 1}},
                  ["id", "descriptions"])
    return obj({"sections": {**array(section), "minItems": 1}, "issues": TEXT_LIST}, ["sections"])


def encoding_schema() -> dict[str, Any]:
    """The model labels pending IDs; code owns all SPO/group serialization."""
    return obj({"new_objects": LABELS, "issues": TEXT_LIST}, ["new_objects"])
