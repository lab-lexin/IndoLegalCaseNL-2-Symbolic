"""Compile one document comparison with verdicts and reasons per element/unit."""

from __future__ import annotations

from spo_legal.evaluation.llm.contracts import response_schema, verdicts
from spo_legal.evaluation.inputs import validate_pairs
from spo_legal.prompts.common import CompiledPrompt, digest, json_block, load_template

RECONSTRUCTION_JUDGE_PROMPT_VERSION = "0.6"
RECONSTRUCTION_JUDGE_RESPONSE_CONTRACT = "document_element_reasons_v1"


def judge_instructions(style: str) -> tuple[str, str]:
    """Fingerprint the shared rubric and selected style instructions together."""
    verdicts(style)
    common, _ = load_template(__package__, "element_rules.md")
    specific, _ = load_template(__package__, f"element_{style}.md")
    text = common.rstrip() + "\n\n" + specific.rstrip() + "\n"
    return text, digest(text)


def compile_reconstruction_judge(*, pairs: list[dict], style: str = "binary") -> CompiledPrompt:
    """Send the full selected reasoning/reconstruction in one ordered envelope."""
    pairs = validate_pairs(pairs)
    instructions, template_hash = judge_instructions(style)
    return CompiledPrompt(
        instructions=instructions,
        user_payload="# Complete selected reasoning and reconstruction\n\n" + json_block({"elements": pairs}) + "\n",
        version=RECONSTRUCTION_JUDGE_PROMPT_VERSION,
        template_sha256=template_hash,
        style="few-shot",
        response_contract=RECONSTRUCTION_JUDGE_RESPONSE_CONTRACT + "_" + style,
        response_schema=response_schema(style),
    )
