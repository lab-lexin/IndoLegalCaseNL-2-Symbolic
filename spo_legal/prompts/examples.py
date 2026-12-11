"""Load independent demonstrations and display the principle each group teaches."""

from __future__ import annotations

import json
from collections.abc import Callable

from spo_legal.checks.examples import check_example_pairs
from spo_legal.errors import InputError
from spo_legal.prompts.common import digest, json_block, read_resource


def read_example_resource(package: str, filename: str) -> object:
    """Read an example resource without silently accepting duplicate JSON fields."""
    raw = read_resource(package, filename)

    def unique_fields(items):
        result = {}
        for key, value in items:
            if key in result:
                raise InputError("duplicate_example_field")
            result[key] = value
        return result

    try:
        return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
    except InputError:
        raise
    except (UnicodeError, ValueError):
        raise InputError("invalid_example_resource") from None


def example_hashes(pairs: list[dict]) -> tuple[str, dict[str, str]]:
    """Check selected views, then fingerprint only what the call receives."""
    check_example_pairs(pairs)
    hashes = {pair["id"]: digest(json_block(pair)) for pair in pairs}
    return digest(json_block(pairs)), hashes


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
