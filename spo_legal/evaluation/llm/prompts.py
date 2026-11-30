"""Compile one document comparison with verdicts and reasons per element/unit."""

from __future__ import annotations

from spo_legal.evaluation.llm.schema import response_schema, verdicts
from spo_legal.checks.evaluation.pairs import validate_pairs
from spo_legal.prompts.common import CompiledPrompt, digest, json_block, load_template

RECONSTRUCTION_JUDGE_PROMPT_VERSION = "0.9"
RECONSTRUCTION_JUDGE_RESPONSE_CONTRACT = "document_element_reasons_v1"


def judge_instructions(style: str) -> tuple[str, str]:
    """Load the reconstruction prompt and select its output style."""
    verdicts(style)
    template, _ = load_template(__package__, "reconstruction_judge.md")
    text = template.replace("{style}", style)
    return text, digest(text)


def compile_reconstruction_judge(*, pairs: list[dict], style: str = "binary") -> CompiledPrompt:
    """Send the full selected reasoning/reconstruction in one ordered envelope."""
    # The LLM judge keeps judging every passage, headings included (unchanged bytes).
    pairs = [{key: value for key, value in pair.items() if key != "heading_passage_ids"}
             for pair in validate_pairs(pairs)]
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
