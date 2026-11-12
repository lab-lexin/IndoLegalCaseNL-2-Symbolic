"""Compile one element's anchored reasoning comparison for a selected judge style."""

from __future__ import annotations

from spo_legal.evaluation.contracts import response_schema, verdicts
from spo_legal.evaluation.inputs import validate_pairs
from spo_legal.prompts.common import CompiledPrompt, digest, json_block, load_template

RECONSTRUCTION_JUDGE_PROMPT_VERSION = "0.4"
RECONSTRUCTION_JUDGE_RESPONSE_CONTRACT = "element_judgment_v1"


def judge_instructions(style: str) -> tuple[str, str]:
    """Fingerprint the shared rubric and selected style instructions together."""
    verdicts(style)
    common, _ = load_template(__package__, "element_rules.md")
    specific, _ = load_template(__package__, f"element_{style}.md")
    text = common.rstrip() + "\n\n" + specific.rstrip() + "\n"
    return text, digest(text)


def compile_reconstruction_judge(*, pair: dict, style: str = "binary") -> CompiledPrompt:
    """Expose only one element's exact passage/sentence inventory and its rubric."""
    validate_pairs([pair])
    instructions, template_hash = judge_instructions(style)
    return CompiledPrompt(
        instructions=instructions,
        user_payload="# Element comparison\n\n" + json_block(pair) + "\n",
        version=RECONSTRUCTION_JUDGE_PROMPT_VERSION,
        template_sha256=template_hash,
        style="few-shot",
        response_contract=RECONSTRUCTION_JUDGE_RESPONSE_CONTRACT + "_" + style,
        response_schema=response_schema(style),
    )
