"""Field, identifier and label checks shared by every model response.

Every step reads its response top to bottom with these helpers:

- ``record``: 🛑 the object has its required fields and no unknown ones;
- ``string``: 🛑 a non-empty string;
- ``readable_id``: 🛑 a usable ID, or 🔧 the same ID with its spelling normalised
  (``"Terdakwa Andi"`` → ``"terdakwa_andi"``);
- ``object_labels``: an ``{id: label}`` dictionary; a bad entry is 🔧 fixed or
  dropped instead of stopping the step;
- ``issues``: the model's optional comments; malformed ones are 🔧 dropped.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from spo_legal.checks.policy import ContractError, repair, repair_failure, require

ID_PATTERN = r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$"
READABLE_ID = re.compile(ID_PATTERN)


def record(value: Any, required: set[str], optional: set[str], path: str) -> None:
    """🛑 An object with exactly the expected fields."""
    require(isinstance(value, dict), "expected_object", path)
    require(required <= value.keys(), "missing_fields", path,
            missing_fields=sorted(required - value.keys()))
    require(value.keys() <= required | optional, "unexpected_fields", path,
            unexpected_fields=sorted(value.keys() - required - optional))


def string(value: Any, path: str, *, empty: bool = False) -> None:
    """🛑 A string, non-empty unless ``empty`` is allowed."""
    require(isinstance(value, str), "expected_string", path)
    require(empty or bool(value.strip()), "empty_string", path)


def normalized_id(value: str) -> str | None:
    """The readable form of an ID, or None if spelling alone cannot make it valid.

    Lowercase, accents folded, spaces and hyphens become ``_``:
    ``"Unsur_ke Tiga"`` → ``"unsur_ke_tiga"``. ``"01_oktober"`` stays invalid:
    an ID must start with a letter, and code never invents one.
    """
    text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    text = re.sub(r"[\s\-]+", "_", text.strip().lower())
    text = re.sub(r"_+", "_", text).strip("_")
    return text if READABLE_ID.fullmatch(text) else None


def readable_id(value: Any, path: str) -> str:
    """🛑 A usable ID; 🔧 normalised when only its spelling is off. Returns the ID to use."""
    string(value, path)
    if READABLE_ID.fullmatch(value):
        return value
    fixed = normalized_id(value)
    require(fixed is not None, "invalid_readable_id", path, value=value)
    repair("invalid_readable_id", path, action="id_normalized", value=value, normalized=fixed)
    return fixed


def label_from_id(identifier: str) -> str:
    """The label code writes when the model gave none: ``barang_bukti`` → ``barang bukti``."""
    return identifier.replace("_", " ")


def object_labels(value: Any, path: str = "$.objects") -> dict[str, str]:
    """🛑 A dictionary; each entry is kept, 🔧 fixed, or 🔧 dropped. Returns the clean copy.

    - an unusable ID drops the entry (``entry_dropped``); a later reference to it
      is then labelled from the ID like any other unlabelled ID;
    - an empty or non-string label becomes the ID's words (``label_from_id``);
    - two keys normalising to the same ID keep the first (``entry_dropped``).
    """
    require(isinstance(value, dict), "expected_object_dictionary", path)
    clean: dict[str, str] = {}
    for key, label in value.items():
        where = f"{path}.{key}"
        try:
            identifier = readable_id(key, where)
        except ContractError as error:
            repair_failure(error, action="entry_dropped")
            continue
        if identifier in clean:
            repair("duplicate_object_id", where, action="entry_dropped", object_id=identifier)
            continue
        try:
            string(label, where)
        except ContractError as error:
            repair_failure(error, action="label_from_id", object_id=identifier)
            label = label_from_id(identifier)
        clean[identifier] = label
    return clean


def issues(value: Any) -> list[str]:
    """The model's optional ``issues`` comments; malformed ones are 🔧 dropped."""
    result = value.get("issues", []) if isinstance(value, dict) else []
    if not isinstance(result, list):
        repair("expected_issues_array", "$.issues", action="issues_dropped")
        return []
    kept = [item for item in result if isinstance(item, str) and item.strip()]
    if len(kept) != len(result):
        repair("invalid_issue", "$.issues", action="issues_dropped",
               dropped=len(result) - len(kept))
    return kept
