"""Load independent demonstrations and display the principle each group teaches."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable

from spo_legal.errors import InputError
from spo_legal.prompts.common import digest, json_block, read_resource


def load_example_pairs(package: str, filename: str) -> tuple[list[dict], str, dict]:
    """Flatten grouped input/output pairs while retaining guidance in their hashes."""
    raw = read_resource(package, filename)

    def unique_fields(items):
        result = {}
        for key, value in items:
            if key in result:
                raise InputError("duplicate_example_field")
            result[key] = value
        return result

    try:
        groups = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
    except InputError:
        raise
    except (UnicodeError, ValueError):
        raise InputError("invalid_example_resource") from None
    if not isinstance(groups, list) or not groups:
        raise InputError("invalid_example_groups")

    pairs, hashes, principles = [], {}, set()
    for group in groups:
        if not isinstance(group, dict) or set(group) != {
            "principle", "guidance", "examples",
        }:
            raise InputError("invalid_example_group")
        for field in ("principle", "guidance"):
            if not isinstance(group[field], str) or not group[field].strip():
                raise InputError("invalid_example_guidance")
        if group["principle"] in principles:
            raise InputError("duplicate_example_principle")
        principles.add(group["principle"])
        if not isinstance(group["examples"], list) or not group["examples"]:
            raise InputError("empty_example_group")
        for example in group["examples"]:
            if not isinstance(example, dict) or set(example) != {
                "id", "input", "output",
            }:
                raise InputError("invalid_example_pair")
            identifier = example["id"]
            if not isinstance(identifier, str) or not identifier.strip():
                raise InputError("invalid_example_id")
            if identifier in hashes:
                raise InputError("duplicate_example_id")
            if not all(isinstance(example[key], dict) for key in ("input", "output")):
                raise InputError("invalid_example_pair")
            pair = {
                "principle": group["principle"],
                "guidance": group["guidance"],
                **example,
            }
            canonical = json.dumps(
                pair, ensure_ascii=False, sort_keys=True, allow_nan=False,
            )
            hashes[identifier] = digest(canonical)
            pairs.append(pair)
    return pairs, hashlib.sha256(raw).hexdigest(), hashes


def render_examples(
    pairs: list[dict],
    input_text: Callable[[dict], str] = json_block,
) -> str:
    """Keep principle, input and required response visibly separate in the prompt."""
    blocks = ["# Fictional demonstrations grouped by principle"]
    previous = None
    for pair in pairs:
        if pair["principle"] != previous:
            blocks.append(f"## {pair['principle']}\n\n{pair['guidance']}")
            previous = pair["principle"]
        blocks.append(
            f"### Example: {pair['id']}\n\n#### Input\n\n"
            + input_text(pair["input"])
            + "\n\n#### Required response\n\n"
            + json_block(pair["output"])
        )
    return "\n\n".join(blocks)
